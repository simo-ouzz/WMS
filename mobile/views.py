from django.shortcuts import get_object_or_404
from .serializers import (
    CommandesMobileSerializer, DetailCommandeSerializer, ReceptionPdaMobileSerializer,
    ReceptionMobileSerializer, TransfertMobileSerializer,
    ReceptionMobileReceptionSerializer, ReceptionPdaMobileReceptionSerializer,
    ReceptionTransactionMobileSerializer
)
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .permissions import MobileUserPermission
from .models import (
    CommandeMobile, Detail_commandeMobile, ReceptionMobile, ReceptionPdaMobile,
    TransfertMobile, RecolteSerieMobile, Detail_recolteSerieMobile,
    ReceptionMobileReception, ReceptionPdaMobileReception, ReceptionTransactionMobile
)
from django.utils import timezone
from master.models import Article,Emplacement
from master.models import Parametrage
from django.contrib.auth.models import User
from django.db import transaction
from rangement.models import Rangement
from django.db.models import Sum, Q
from reception.models import Reception, ListProduct
from commande.models import Preparation
from master.models import Stock, MouvementStock, NumeroSerie
from commande.models import ListCommande, Commande
from .utils import transition_statut, StatutMappingError
from mobile.services.transfert_service import TransfertService
from etat_stock.views import _creer_mouvement_transfert
from uuid import uuid4
import logging
import time

logger = logging.getLogger(__name__)


def _check_reception_lancee(reception: ReceptionMobile):
    """
    Vérifie si une réception est lancée (statut "En cours").
    Retourne (True, None) si lancée, (False, Response) si non lancée.
    """
    if not reception:
        return False, Response(
            {"error": "Réception introuvable"}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    if reception.statut_reception_pda not in ['En cours']:
        return False, Response(
            {
                "error": "La réception doit être lancée avant de commencer le rangement",
                "statut_actuel": reception.statut_reception_pda,
                "reception_id": reception.id
            },
            status=status.HTTP_403_FORBIDDEN
        )
    
    return True, None


def sync_preparation_with_retry(detail_commande, qte, max_retries=3):
    """
    Synchronise Detail_commandeMobile avec Preparation avec mécanisme de retry.
    
    Args:
        detail_commande: Instance de Detail_commandeMobile
        qte: Quantité préparée
        max_retries: Nombre maximum de tentatives (défaut: 3)
    
    Returns:
        tuple: (success: bool, preparation: Preparation or None, error: str or None)
    """
    preparation = None
    last_error = None
    
    for attempt in range(max_retries):
        try:
            # Utiliser la référence directe si disponible
            preparation = detail_commande.preparation
            
            # Si pas de référence directe, chercher par critères (rétrocompatibilité)
            if not preparation:
                ref_commande = detail_commande.commande.reference_commande
                ref_article = detail_commande.reference_article
                ref_emplacement = detail_commande.reference_emplacement
                
                logger.warning(
                    f"[SYNC RETRY {attempt + 1}/{max_retries}] "
                    f"Detail_commandeMobile {detail_commande.id} n'a pas de référence Preparation directe, "
                    f"recherche par critères..."
                )
                preparation = Preparation.objects.filter(
                    reference_commande__n_commande=ref_commande,
                    reference_detail_commande__reference_article=ref_article,
                    reference_emplacement=ref_emplacement
                ).first()
                
                # Si trouvé, lier la préparation pour les prochaines fois
                if preparation:
                    detail_commande.preparation = preparation
                    detail_commande.save(update_fields=['preparation'])
                    logger.info(
                        f"[SYNC RETRY {attempt + 1}/{max_retries}] "
                        f"Preparation {preparation.id} liée à Detail_commandeMobile {detail_commande.id}"
                    )
            
            if preparation:
                # Validation de cohérence : quantite_preparer ≤ quantite_prevue
                if preparation.quantite_prevue is not None and qte > preparation.quantite_prevue:
                    error_msg = (
                        f"Validation de cohérence échouée : "
                        f"quantite_preparer ({qte}) > quantite_prevue ({preparation.quantite_prevue})"
                    )
                    logger.warning(
                        f"[SYNC RETRY {attempt + 1}/{max_retries}] {error_msg} "
                        f"pour Preparation {preparation.id}"
                    )
                    return False, None, error_msg
                
                # Mettre à jour Preparation (synchronisation uniquement)
                # NOTE: Le stock, ListCommande et MouvementStock sont maintenant gérés
                # directement dans PreparerDetailCommandeAPIView (comme validation manuelle web)
                preparation.quantite_preparer = qte
                preparation.ecart = qte - preparation.quantite_prevue
                preparation.statut_preparation = 'PREPARER'
                preparation.date_statut_preparer = timezone.now()
                # Utiliser update_fields car statut_preparation est editable=False
                preparation.save(update_fields=['quantite_preparer', 'ecart', 'statut_preparation', 'date_statut_preparer'])
                logger.info(
                    f"[SYNC RETRY {attempt + 1}/{max_retries}] "
                    f"Preparation {preparation.id} synchronisée avec Detail_commandeMobile {detail_commande.id}"
                )
                return True, preparation, None
            else:
                # Preparation non trouvée - continuer les tentatives si possible
                error_msg = f"Preparation non trouvée pour Detail_commandeMobile {detail_commande.id}"
                logger.warning(f"[SYNC RETRY {attempt + 1}/{max_retries}] {error_msg}")
                last_error = error_msg
                # Si ce n'est pas la dernière tentative, continuer
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # 1s, 2s, 4s
                    logger.info(f"[SYNC RETRY] Attente de {wait_time}s avant nouvelle tentative...")
                    time.sleep(wait_time)
                    continue
                else:
                    # Dernière tentative échouée
                    return False, None, error_msg
                
        except Exception as e:
            last_error = str(e)
            logger.error(
                f"[SYNC RETRY {attempt + 1}/{max_retries}] "
                f"Erreur lors de la synchronisation avec Preparation : {last_error}"
            )
            import traceback
            logger.error(traceback.format_exc())
            
            # Si ce n'est pas la dernière tentative, attendre avant de réessayer (backoff exponentiel)
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 1s, 2s, 4s
                logger.info(f"[SYNC RETRY] Attente de {wait_time}s avant nouvelle tentative...")
                time.sleep(wait_time)
            else:
                logger.error(
                    f"[SYNC RETRY] Échec après {max_retries} tentatives. "
                    f"Dernière erreur: {last_error}"
                )
    
    return False, None, last_error or "Erreur inconnue lors de la synchronisation"


def _compute_suggestions(article: Article, n_lot=None):
    emplacements_actifs = Emplacement.objects.filter(statut_emplacement='ACTIVER')
    multiple_lots = Parametrage.get_solo().multiple_lots_autorises if hasattr(Parametrage, 'get_solo') else False
    emplacements_article_nlot = Emplacement.objects.none()
    emplacements_article_nlot_diff = Emplacement.objects.none()
    emplacements_article = Emplacement.objects.none()

    tracabilite = getattr(article, 'tracabilite', None)
    if tracabilite in ['LOT', 'LOT_DLC'] and n_lot:
        emplacements_article_nlot = emplacements_actifs.filter(
            stock__reference_article=article,
            stock__n_lot=n_lot
        ).distinct()
        if multiple_lots:
            emplacements_article_nlot_diff = emplacements_actifs.filter(
                stock__reference_article=article
            ).exclude(
                stock__n_lot=n_lot
            ).distinct()
    else:
        emplacements_article = emplacements_actifs.filter(
            stock__reference_article=article
        ).distinct()

    emplacements_vides = emplacements_actifs.annotate(
        total_stock=Sum('stock__quantiter_dispo')
    ).filter(Q(total_stock__isnull=True) | Q(total_stock=0))

    # Ordre des candidats
    candidates = []
    for qs in [emplacements_article_nlot, emplacements_article or emplacements_article_nlot_diff, emplacements_vides]:
        for emp in qs:
            ref = emp.reference_emplacement
            if ref not in candidates:
                candidates.append(ref)
    # Emplacement préféré en tête si présent
    if getattr(article, 'emplacement_preferer', None):
        pref = article.emplacement_preferer.reference_emplacement
        if pref in candidates:
            candidates.remove(pref)
        candidates.insert(0, pref)
    return candidates


class ReceptionsListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request):
        receptions = ReceptionMobile.objects.exclude(statut_reception_pda="Cloturer")
        
        if not receptions.exists():
            return Response({"message": "Aucune réception disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = ReceptionMobileSerializer(receptions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class LancerReceptionAPIView(APIView):
    """
    Endpoint pour lancer une réception (changer le statut à "En cours").
    L'opérateur doit lancer la réception avant de pouvoir commencer le rangement.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        reception = ReceptionMobile.objects.filter(id=id).first()
        if not reception:
            return Response(
                {"error": "Réception introuvable"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que la réception peut être lancée
        if reception.statut_reception_pda == "Cloturer":
            return Response(
                {"error": "Impossible de lancer une réception déjà clôturée"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if reception.statut_reception_pda == "En cours":
            return Response(
                {"message": "La réception est déjà lancée", "statut": "En cours"},
                status=status.HTTP_200_OK
            )
        
        # Lancer la réception : En attente → En cours
        if reception.statut_reception_pda == "En attente" and not reception.date_statut_en_attente:
            reception.date_statut_en_attente = timezone.now()
        reception.statut_reception_pda = "En cours"
        reception.date_statut_en_cours = timezone.now()
        
        reception.save()
        
        serializer = ReceptionMobileSerializer(reception)
        return Response(
            {
                "message": "Réception lancée avec succès",
                "reception": serializer.data
            },
            status=status.HTTP_200_OK
        )
    

class GetReceptionByIdAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request,id):
        reception = ReceptionMobile.objects.filter(id=id).exclude(statut_reception_pda="Cloturer").first()
        
        if not reception:
            return Response({"message": "Aucune réception disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = ReceptionMobileSerializer(reception)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ReceptionPdaListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request,id):
        # Vérifier que la réception existe
        reception = ReceptionMobile.objects.filter(id=id).first()
        if not reception:
            return Response({"error": "Réception introuvable"}, status=status.HTTP_404_NOT_FOUND)
        
        # Lister les tâches sans vérifier si la réception est lancée (permet de voir les tâches avant lancement)
        receptions = ReceptionPdaMobile.objects.filter(reception=id)
        if not receptions.exists():
            return Response({"message": "Aucune réceptionPda disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = ReceptionPdaMobileSerializer(receptions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class RangementTasksAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, id):
        rec = ReceptionMobile.objects.filter(id=id).first()
        if not rec:
            return Response({"message": "Réception mobile introuvable."}, status=status.HTTP_404_NOT_FOUND)
        
        # Lister les tâches sans vérifier si la réception est lancée (permet de voir les tâches avant lancement)
        tasks = ReceptionPdaMobile.objects.filter(reception=rec)
        # enrichir suggestions
        enriched = []
        for t in tasks:
            article = t.reference_article
            nlot = None
            try:
                # tenter d'associer au détail réception via Stock si besoin
                nlot = getattr(article, 'n_lot', None)
            except Exception:
                nlot = None
            suggestions = _compute_suggestions(article, nlot)
            t.suggeree_reference_emplacement = Emplacement.objects.filter(reference_emplacement=suggestions[0]).first() if suggestions else None
            t.save(update_fields=['suggeree_reference_emplacement'])
            data = ReceptionPdaMobileSerializer(t).data
            data['suggestions'] = suggestions
            enriched.append(data)
        return Response(enriched, status=status.HTTP_200_OK)


class RangementSuggestionsAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        ref = request.query_params.get('reference_article')
        nlot = request.query_params.get('n_lot')
        if not ref:
            return Response({"error": "reference_article requis"}, status=status.HTTP_400_BAD_REQUEST)
        article = Article.objects.filter(reference_article=ref).first()
        if not article:
            return Response({"error": "Article introuvable"}, status=status.HTTP_404_NOT_FOUND)
        suggestions = _compute_suggestions(article, nlot)
        return Response({"suggestions": suggestions}, status=status.HTTP_200_OK)


class RangementAffecterAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        tache_id = request.data.get('tache_id')
        ref_emp = request.data.get('reference_emplacement')
        if not tache_id or not ref_emp:
            return Response({"error": "tache_id et reference_emplacement requis"}, status=status.HTTP_400_BAD_REQUEST)
        tache = ReceptionPdaMobile.objects.filter(id=tache_id).first()
        if not tache:
            return Response({"error": "Tâche introuvable"}, status=status.HTTP_404_NOT_FOUND)
        
        # Vérifier que la réception est lancée
        if tache.reception:
            is_lancee, error_response = _check_reception_lancee(tache.reception)
            if not is_lancee:
                return error_response
        
        emp = Emplacement.objects.filter(reference_emplacement=ref_emp).first()
        if not emp:
            return Response({"error": "Emplacement introuvable"}, status=status.HTTP_404_NOT_FOUND)
        # Vérifier que l'emplacement n'est pas bloqué
        if emp.statut_emplacement == 'BLOQUER':
            return Response({"error": "Emplacement bloqué"}, status=status.HTTP_400_BAD_REQUEST)
        # lier côté PDA et côté WMS (Rangement) si possible
        tache.reference_emplacement = emp
        # Si le statut est "Creer" ou "En attente", passer à "En cours"
        if (tache.statut_rangement_pda or 'Creer') in ['Creer', 'En attente']:
            tache.statut_rangement_pda = 'En cours'
            tache.date_statut_en_cours = timezone.now()
        tache.save()

        # MAJ ou création du Rangement côté WMS
        try:
            ran_query = Rangement.objects.filter(
                reference_reception=tache.reception.reference_reception,  # Peut nécessiter .id ou .reference_reception selon modèle
                reference_article=tache.reference_article,
                reference_emplacement=emp)
            # Si LOT... ajouter .filter(reference_detail_reception__n_lot=...)?
            if ran_query.exists():
                rangement = ran_query.first()
                rangement.statut_rangement = 'Ranger'
                rangement.source_rangement = 'pda'
                rangement.user_pda = request.user
                rangement.date_rangement_pda = timezone.now()
                # Synchroniser le LPN si présent dans la tâche PDA
                if tache.lpn:
                    rangement.lpn = tache.lpn
                rangement.save(update_fields=[
                    'statut_rangement',
                    'source_rangement',
                    'user_pda',
                    'date_rangement_pda',
                    'lpn'
                ] if tache.lpn else [
                    'statut_rangement',
                    'source_rangement',
                    'user_pda',
                    'date_rangement_pda'
                ])
            else:
                Rangement.objects.create(
                    reference_reception=tache.reception.reference_reception,
                    reference_article=tache.reference_article,
                    reference_emplacement=emp,
                    quantite_ranger=tache.quantite_ranger,
                    statut_rangement='Ranger',
                    source_rangement='pda',
                    user_pda=request.user,
                    date_rangement_pda=timezone.now(),
                    lpn=tache.lpn if tache.lpn else None
                )
        except Exception as e:
            logger.error(f"Erreur de synchronisation WMS pour tâche PDA {tache_id}: {e}", exc_info=True)
            pass
        return Response({"message": "Emplacement affecté"}, status=status.HTTP_200_OK)


class RangementSetLpnAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        tache_id = request.data.get('tache_id')
        lpn = request.data.get('lpn')
        if not tache_id or not lpn:
            return Response({"error": "tache_id et lpn requis"}, status=status.HTTP_400_BAD_REQUEST)
        tache = ReceptionPdaMobile.objects.filter(id=tache_id).first()
        if not tache:
            return Response({"error": "Tâche introuvable"}, status=status.HTTP_404_NOT_FOUND)
        
        # Vérifier que la réception est lancée
        if tache.reception:
            is_lancee, error_response = _check_reception_lancee(tache.reception)
            if not is_lancee:
                return error_response
        tache.lpn = lpn
        # Si le statut est "Creer" ou "En attente", passer à "En cours"
        if (tache.statut_rangement_pda or 'Creer') in ['Creer', 'En attente']:
            tache.statut_rangement_pda = 'En cours'
            tache.date_statut_en_cours = timezone.now()
        tache.save()
        
        # Synchroniser le LPN vers Rangement si existe
        try:
            rangement = Rangement.objects.filter(
                reference_reception=tache.reception.reference_reception,
                reference_article=tache.reference_article,
                reference_emplacement=tache.reference_emplacement
            ).first()
            if rangement:
                rangement.lpn = lpn
                rangement.save(update_fields=['lpn'])
        except Exception as e:
            logger.error(f"Erreur de synchronisation LPN vers Rangement pour tâche PDA {tache_id}: {e}", exc_info=True)
            # Ne pas bloquer le flux en cas d'erreur de sync
        
        return Response({"message": "LPN affecté"}, status=status.HTTP_200_OK)


class RangementAffecterMasseAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        reception_id = request.data.get('reception_id')
        ref_emp = request.data.get('reference_emplacement')
        lpn = request.data.get('lpn')
        tache_ids = request.data.get('tache_ids')  # liste optionnelle

        if not reception_id or not ref_emp:
            return Response({"error": "reception_id et reference_emplacement requis"}, status=status.HTTP_400_BAD_REQUEST)

        rec = ReceptionMobile.objects.filter(id=reception_id).first()
        if not rec:
            return Response({"error": "Réception mobile introuvable"}, status=status.HTTP_404_NOT_FOUND)
        
        # Vérifier que la réception est lancée
        is_lancee, error_response = _check_reception_lancee(rec)
        if not is_lancee:
            return error_response
        
        emp = Emplacement.objects.filter(reference_emplacement=ref_emp).first()
        if not emp:
            return Response({"error": "Emplacement introuvable"}, status=status.HTTP_404_NOT_FOUND)
        # Vérifier que l'emplacement n'est pas bloqué
        if emp.statut_emplacement == 'BLOQUER':
            return Response({"error": "Emplacement bloqué"}, status=status.HTTP_400_BAD_REQUEST)

        qs = ReceptionPdaMobile.objects.filter(reception=rec)
        if lpn:
            qs = qs.filter(lpn=lpn)
        if tache_ids:
            try:
                ids = list(map(int, tache_ids)) if isinstance(tache_ids, list) else list(map(int, str(tache_ids).split(',')))
                qs = qs.filter(id__in=ids)
            except Exception:
                return Response({"error": "tache_ids invalide"}, status=status.HTTP_400_BAD_REQUEST)

        updated = 0
        for tache in qs:
            tache.reference_emplacement = emp
            # Si le statut est "Creer" ou "En attente", passer à "En cours"
            if (tache.statut_rangement_pda or 'Creer') in ['Creer', 'En attente']:
                tache.statut_rangement_pda = 'En cours'
                tache.date_statut_en_cours = timezone.now()
            tache.save()
            updated += 1

            # MAJ/Création côté WMS
            try:
                ran_query = Rangement.objects.filter(
                    reference_reception=tache.reception.reference_reception,
                    reference_article=tache.reference_article,
                    reference_emplacement=emp
                )
                if ran_query.exists():
                    rangement = ran_query.first()
                    rangement.statut_rangement = 'Ranger'
                    rangement.source_rangement = 'pda'
                    rangement.user_pda = request.user
                    rangement.date_rangement_pda = timezone.now()
                    # Synchroniser le LPN si présent dans la tâche PDA
                    if tache.lpn:
                        rangement.lpn = tache.lpn
                    rangement.save(update_fields=['statut_rangement', 'source_rangement', 'user_pda', 'date_rangement_pda', 'lpn'] if tache.lpn else ['statut_rangement', 'source_rangement', 'user_pda', 'date_rangement_pda'])
                else:
                    Rangement.objects.create(
                        reference_reception=tache.reception.reference_reception,
                        reference_article=tache.reference_article,
                        reference_emplacement=emp,
                        quantite_ranger=tache.quantite_ranger,
                        statut_rangement='Ranger',
                        source_rangement='pda',
                        user_pda=request.user,
                        date_rangement_pda=timezone.now(),
                        lpn=tache.lpn if tache.lpn else None
                    )
            except Exception as e:
                logger.error(f"Erreur de synchronisation WMS lors de l'affectation en masse pour tâche PDA {tache.id}: {e}", exc_info=True)
                # ne pas bloquer l'opération de masse
                pass

        return Response({"message": "Affectation en masse effectuée", "count": updated}, status=status.HTTP_200_OK)

class CommandesListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        commandes = CommandeMobile.objects.exclude(statut_commande="Cloturer")
        if not commandes.exists():
            return Response({"message": "Aucune commande disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = CommandesMobileSerializer(commandes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class GetCommandeByIdAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request,id):
        commande = CommandeMobile.objects.filter(id=id).exclude(statut_commande="Cloturer").first()
        
        if not commande:
            return Response({"message": "Aucune commande disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = CommandesMobileSerializer(commande)
        return Response(serializer.data, status=status.HTTP_200_OK)

class LancerCommandeAPIView(APIView):
    """
    Endpoint pour lancer une commande (changer le statut à "En cours").
    L'opérateur doit lancer la commande avant de pouvoir commencer la préparation.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        commande = CommandeMobile.objects.filter(id=id).first()
        if not commande:
            return Response(
                {"error": "Commande introuvable"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que la commande peut être lancée
        if commande.statut_commande == "Cloturer":
            return Response(
                {"error": "Impossible de lancer une commande déjà clôturée"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if commande.statut_commande == "En cours":
            return Response(
                {"message": "La commande est déjà lancée", "statut": "En cours"},
                status=status.HTTP_200_OK
            )
        
        # Lancer la commande : En attente → En cours
        if commande.statut_commande == "En attente" and not commande.date_statut_en_attente:
            commande.date_statut_en_attente = timezone.now()
        
        # Utiliser transition_statut pour gérer la transition de manière cohérente
        try:
            transition_statut(
                commande,
                'En cours',
                date_field='date_statut_en_cours',
                validate=True,
                sync_related=False,
                user=request.user
            )
        except StatutMappingError as e:
            return Response(
                {
                    "error": "Transition de statut invalide",
                    "message": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = CommandesMobileSerializer(commande)
        return Response(
            {
                "message": "Commande lancée avec succès",
                "commande": serializer.data
            },
            status=status.HTTP_200_OK
        )

class DetailCommandesListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request,id):
        commandes = Detail_commandeMobile.objects.filter(commande=id)
        if not commandes.exists():
            return Response({"message": "Aucune detail commande disponible."}, status=status.HTTP_204_NO_CONTENT)
        serializer = DetailCommandeSerializer(commandes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ClotureToReceptionPdaAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        reception_pda_id = id
        user_id = request.user.id
        if not reception_pda_id or not user_id:
            return Response({"error": "reception_pda_id or user_id are required"}, status=status.HTTP_400_BAD_REQUEST)
        reception_pda = get_object_or_404(ReceptionPdaMobile, id=reception_pda_id)
        
        # Vérifier que la réception est lancée
        if reception_pda.reception:
            is_lancee, error_response = _check_reception_lancee(reception_pda.reception)
            if not is_lancee:
                return error_response
        
        user = get_object_or_404(User, id=user_id)
        reception_pda.user_pda = user
        reception_pda.statut_rangement_pda = 'RANGER'
        reception_pda.date_statut_ranger = timezone.now()
        reception_pda.save()
        reception = reception_pda.reception
        if reception:
            # Vérifier que toutes les lignes PDA sont rangées
            all_pda_ranger = not ReceptionPdaMobile.objects.filter(reception=reception).exclude(statut_rangement_pda='RANGER').exists()
            
            # Vérifier que tous les détails de réception sont validés
            reception_web = Reception.objects.filter(reference_reception=reception.reference_reception).first()
            all_details_validated = True
            unvalidated_count = 0
            if reception_web:
                # Vérifier qu'il n'y a pas de détails en statut 'Creer' (non validés)
                unvalidated_count = ListProduct.objects.filter(
                    reference_reception_index=reception_web.id,
                    statut_product='Creer'
                ).count()
                all_details_validated = (unvalidated_count == 0)
            
            # Clôturer seulement si toutes les lignes PDA sont rangées ET tous les détails sont validés
            if all_pda_ranger and all_details_validated:
                reception.statut_reception_pda = 'Cloturer'
                reception.date_statut_cloturer = timezone.now()
                reception.save()
                return Response({"message": "succès"}, status=status.HTTP_200_OK)
            elif not all_details_validated:
                # Retourner un message d'erreur si tous les détails ne sont pas validés
                return Response(
                    {
                        "error": "La réception n'est pas totalement réceptionnée",
                        "message": f"Il reste {unvalidated_count} détail(s) de réception non validé(s).",
                        "unvalidated_count": unvalidated_count
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            else:
                # Si toutes les lignes PDA ne sont pas rangées, on sauvegarde quand même la ligne courante
                reception.save()
                return Response({"message": "succès"}, status=status.HTTP_200_OK)
        return Response({"message": "succès"}, status=status.HTTP_200_OK)


class DemarrerTachePreparationAPIView(APIView):
    """
    API DÉPRÉCIÉE - SUPPRIMÉE
    
    Cette API n'est plus utilisée. Le workflow direct est maintenant obligatoire :
    Validation directe depuis "En attente" vers "Preparer" sans étape intermédiaire.
    
    Utiliser directement : POST /mobile/preparation/valider/{id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        """
        Cette API est désactivée. Utiliser directement la validation.
        """
        return Response(
            {
                "error": "Cette API est désactivée",
                "message": "Le statut 'En cours' a été supprimé. Utilisez directement POST /mobile/preparation/valider/{id}/ pour valider depuis 'En attente' vers 'Preparer'."
            },
            status=status.HTTP_410_GONE  # 410 Gone = ressource supprimée
        )


class PreparerDetailCommandeAPIView(APIView):
    """
    API pour valider/préparer une tâche de préparation (passer à 'Preparer').
    Cette méthode synchronise Detail_commandeMobile avec Preparation et met le statut à 'Preparer'.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, id):
        """
        Valide/prépare une tâche de préparation.
        
        Args:
            id: ID du Detail_commandeMobile
            quantite_preparer: Quantité préparée (dans request.data)
        """
        detail_commande = get_object_or_404(Detail_commandeMobile, id=id)
        user = get_object_or_404(User, id=request.user.id)
        
        # Récupérer quantite_preparer depuis request.data
        qte = request.data.get('quantite_preparer') if isinstance(request.data, dict) else request.data
        if qte is None:
            return Response({"error": "quantite_preparer is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            qte = int(qte)
            if qte <= 0:
                return Response({"error": "quantite_preparer must be greater than 0"}, status=status.HTTP_400_BAD_REQUEST)
        except (ValueError, TypeError):
            return Response({"error": "quantite_preparer must be a valid integer"}, status=status.HTTP_400_BAD_REQUEST)
        
        # Validation de cohérence : quantite_preparer ≤ quantite_prevue
        quantite_prevue = detail_commande.quantite_a_preparer
        if quantite_prevue is not None and qte > quantite_prevue:
            return Response(
                {
                    "error": "Validation de cohérence échouée",
                    "message": f"La quantité préparée ({qte}) ne peut pas dépasser la quantité à préparer ({quantite_prevue})",
                    "quantite_preparer": qte,
                    "quantite_a_preparer": quantite_prevue
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que la commande est lancée
        if detail_commande.commande.statut_commande not in ('En attente', 'En cours'):
            return Response({"error": "La commande doit être en statut 'En attente' ou 'En cours'"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 1. Synchroniser avec Preparation AVANT de mettre à jour Detail_commandeMobile
        # (pour permettre le rollback en cas d'échec)
        sync_success, preparation, sync_error = sync_preparation_with_retry(detail_commande, qte, max_retries=3)
        
        if not sync_success:
            # Si la synchronisation échoue après tous les retry, on rollback la transaction
            # en levant une exception (déclenche le rollback automatique)
            error_message = (
                f"Échec de la synchronisation avec Preparation après 3 tentatives. "
                f"Erreur: {sync_error}. "
                f"Veuillez réessayer ou contacter le support technique."
            )
            logger.error(
                f"[PREPARER TACHE] Échec synchronisation pour Detail_commandeMobile {detail_commande.id}: {error_message}"
            )
            # Lever une exception pour déclencher le rollback automatique de @transaction.atomic
            from rest_framework.exceptions import APIException
            raise APIException(
                detail={
                    "error": "Erreur de synchronisation",
                    "message": error_message,
                    "detail_commande_id": detail_commande.id
                }
            )
        
        # 2. Mettre à jour Detail_commandeMobile (seulement si synchronisation réussie)
        # Vérifier que la tâche est en 'En attente' avant de la valider (workflow direct)
        if detail_commande.statut_detail_commande != 'En attente':
            return Response(
                {
                    "error": "La tâche ne peut pas être validée",
                    "message": f"Le statut actuel est '{detail_commande.statut_detail_commande}'. Seules les tâches en 'En attente' peuvent être validées (workflow direct : 'En attente' → 'Preparer')."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mettre à jour la quantité et l'utilisateur
        detail_commande.quantite_preparer = qte
        detail_commande.user_pda = user
        detail_commande.save(update_fields=['quantite_preparer', 'user_pda'])
        
        # Utiliser la fonction transition_statut pour gérer la transition de manière cohérente
        # Note: La synchronisation avec Preparation a déjà été faite via sync_preparation_with_retry
        # mais transition_statut va aussi synchroniser automatiquement
        try:
            transition_statut(
                detail_commande,
                'Preparer',
                date_field='date_statut_preparer',
                validate=True,
                sync_related=True,  # Synchronise Preparation ET CommandeMobile automatiquement
                user=user
            )
        except StatutMappingError as e:
            # Si la transition échoue, on rollback (déjà dans une transaction)
            logger.error(
                f"[PREPARER TACHE] Erreur transition statut pour Detail_commandeMobile {detail_commande.id}: {e}"
            )
            from rest_framework.exceptions import APIException
            raise APIException(
                detail={
                    "error": "Erreur de transition de statut",
                    "message": str(e),
                    "detail_commande_id": detail_commande.id
                }
            )
        
        # 3. Mettre à jour le stock et créer le mouvement de stock (comme validation manuelle web)
        if preparation and preparation.reference_stock:
            try:
                # Mettre à jour le stock avec verrou pour éviter les race conditions
                stock = Stock.objects.select_for_update().get(id=preparation.reference_stock.id)
                
                # Libérer la quantité réservée et déduire la quantité préparée
                stock.quantite_reserver = stock.quantite_reserver - preparation.quantite_prevue
                stock.quantiter_dispo = stock.quantiter_dispo + preparation.quantite_prevue - preparation.quantite_preparer
                stock.observation = (
                    f'Preparation de : {preparation.quantite_prevue} '
                    f'(commande : {detail_commande.commande.reference_commande}, ID preparation : {preparation.id})'
                )
                stock.save()
                
                # Créer un mouvement de stock
                if preparation.reference_detail_commande:
                    # Récupérer la commande depuis detail_commande
                    commande_ref = None
                    if hasattr(detail_commande, 'commande') and detail_commande.commande:
                        # Chercher la commande dans la base de données
                        from commande.models import Commande
                        try:
                            commande_ref = Commande.objects.filter(n_commande=detail_commande.commande.reference_commande).first()
                        except Exception:
                            commande_ref = None
                    
                    article = preparation.reference_detail_commande.reference_article
                    # Récupérer le LPN depuis le stock source si disponible
                    lpn_value = None
                    if preparation.reference_stock and hasattr(preparation.reference_stock, 'lpn'):
                        lpn_value = preparation.reference_stock.lpn
                    MouvementStock.objects.create(
                        article=article,
                        reference_article=article.reference_article if article else '',
                        designation_article=article.designation_article if hasattr(article, 'designation_article') else '',
                        famille_article=str(article.famille_article) if hasattr(article, 'famille_article') else '',
                        rotation_type=getattr(article, 'rotation_type', ''),
                        unite_mesure=getattr(article, 'unite_mesure', ''),
                        tracabilite=getattr(article, 'tracabilite', ''),
                        controle_lot_par_prevu=getattr(article, 'controle_lot_par_prevu', ''),
                        dlc_type=getattr(article, 'dlc_type', ''),
                        duree_vie_jours=getattr(article, 'duree_vie_jours', None),
                        n_lot=preparation.reference_detail_commande.nlot or '',
                        dlc=preparation.reference_detail_commande.dlc if preparation.reference_detail_commande.dlc else None,
                        type_mouvement='SORTIE',
                        quantite=preparation.quantite_preparer,
                        emplacement_code=str(preparation.reference_emplacement) if preparation.reference_emplacement else '',
                        reference_commande=commande_ref,
                        lpn=lpn_value,
                        user=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
                    )
                    
                    logger.info(
                        f"[PREPARER TACHE] Stock mis à jour et mouvement créé pour préparation {preparation.id}"
                    )
            except Stock.DoesNotExist:
                logger.error(
                    f"[PREPARER TACHE] Stock introuvable pour préparation {preparation.id} "
                    f"(stock_id: {preparation.reference_stock.id})"
                )
                from rest_framework.exceptions import APIException
                raise APIException(
                    detail={
                        "error": "Erreur de mise à jour du stock",
                        "message": f"Stock introuvable pour la préparation {preparation.id}"
                    }
                )
            except Exception as e:
                logger.error(
                    f"[PREPARER TACHE] Erreur lors de la mise à jour du stock pour préparation {preparation.id}: {str(e)}",
                    exc_info=True
                )
                from rest_framework.exceptions import APIException
                raise APIException(
                    detail={
                        "error": "Erreur de mise à jour du stock",
                        "message": f"Erreur lors de la mise à jour du stock: {str(e)}"
                    }
                )
        
        # 4. Mettre à jour ListCommande (détails de commande) - comme validation manuelle web
        if preparation and preparation.reference_detail_commande:
            try:
                list_commande = preparation.reference_detail_commande
                
                # Mettre à jour la quantité préparée (additionner avec la valeur existante)
                list_commande.quantite_preparer = (list_commande.quantite_preparer or 0) + preparation.quantite_preparer
                
                # Recalculer l'écart
                if list_commande.quantite_prevue is not None:
                    list_commande.ecart = list_commande.quantite_preparer - list_commande.quantite_prevue
                else:
                    list_commande.ecart = list_commande.quantite_preparer
                
                list_commande.statut_article = 'Preparer'
                list_commande.save()
                
                logger.info(
                    f"[PREPARER TACHE] ListCommande {list_commande.id} mis à jour: "
                    f"quantité préparée = {list_commande.quantite_preparer}, écart = {list_commande.ecart}"
                )
            except Exception as e:
                logger.error(
                    f"[PREPARER TACHE] Erreur lors de la mise à jour de ListCommande pour préparation {preparation.id}: {str(e)}",
                    exc_info=True
                )
                # Ne pas bloquer la validation si ListCommande échoue (moins critique que le stock)
        
        logger.info(
            f"[PREPARER TACHE] Detail_commandeMobile {detail_commande.id} et Preparation {preparation.id} "
            f"synchronisés avec succès. Quantité: {qte}. Stock et ListCommande mis à jour."
        )
        
        return Response({"message": "succès"}, status=status.HTTP_200_OK)


class TransfertListAPIView(APIView):
    """
    API améliorée pour lister les transferts en cours avec filtres, tri et pagination.
    Conforme SAP WM pour gestion des tâches en cours.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request):
        """
        Liste les transferts en cours avec filtres optionnels.
        
        GET /transfert/List/?type=article&user_id=123&tri=date&page=1&limit=20
        
        Query Parameters:
        - type: 'article' ou 'lpn' (optionnel)
        - user_id: Filtrer par utilisateur (optionnel, par défaut = utilisateur connecté)
        - tri: 'date' (défaut), 'emplacement', 'article'
        - page: Numéro de page (optionnel, défaut=1)
        - limit: Nombre d'éléments par page (optionnel, défaut=20)
        """
        # Filtre par statut
        queryset = TransfertMobile.objects.filter(statut_transfert='En cours')
        
        # Filtre par utilisateur (par défaut = utilisateur connecté)
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        else:
            # Par défaut, seulement les transferts de l'utilisateur connecté
            queryset = queryset.filter(user=request.user)
        
        # Filtre par type (article vs LPN)
        transfert_type = request.query_params.get('type')
        if transfert_type == 'article':
            queryset = queryset.filter(is_lpn_transfert=False)
        elif transfert_type == 'lpn':
            queryset = queryset.filter(is_lpn_transfert=True)
        
        # Tri
        tri = request.query_params.get('tri', 'date')
        if tri == 'date':
            queryset = queryset.order_by('-date_debut_transfert')
        elif tri == 'emplacement':
            queryset = queryset.order_by('ancien_reference_emplacement__reference_emplacement')
        elif tri == 'article':
            queryset = queryset.order_by('reference_article__reference_article')
        
        # Pagination
        page = int(request.query_params.get('page', 1))
        limit = int(request.query_params.get('limit', 20))
        start = (page - 1) * limit
        end = start + limit
        
        total = queryset.count()
        transferts = queryset.select_related(
            'reference_article',
            'ancien_reference_emplacement',
            'ancien_stock_id',
            'user'
        )[start:end]
        
        results = []
        for t in transferts:
            result = {
                "id": t.id,
                "type": "lpn" if t.is_lpn_transfert else "article",
                "emplacement_source": t.ancien_reference_emplacement.reference_emplacement if t.ancien_reference_emplacement else None,
                "quantite": t.quantite_transferer,
                "date_creation": t.date_debut_transfert.isoformat() if t.date_debut_transfert else None,
                "statut": t.statut_transfert,
                "utilisateur": t.user.username if t.user else None,
            }
            
            if t.is_lpn_transfert:
                result["lpn"] = t.lpn
                # Compter les articles du LPN
                if t.ancien_reference_emplacement:
                    stocks_lpn = Stock.objects.filter(
                        lpn=t.lpn,
                        reference_emplacement=t.ancien_reference_emplacement,
                        quantiter_dispo__gt=0
                    )
                    result["nombre_articles"] = stocks_lpn.count()
                else:
                    result["nombre_articles"] = 0
                result["article"] = None
            else:
                result["article"] = {
                    "reference": t.reference_article.reference_article if t.reference_article else None,
                    "designation": t.reference_article.designation_article if t.reference_article else None,
                }
                result["lpn"] = None
                result["nombre_articles"] = None
            
            # Quantité réservée pour transfert
            if t.ancien_stock_id:
                result["quantite_reservee_transfert"] = t.ancien_stock_id.quantite_reserver_transfert or 0
            else:
                # Pour LPN, calculer la quantité réservée totale pour transferts
                if t.is_lpn_transfert and t.ancien_reference_emplacement:
                    stocks_lpn = Stock.objects.filter(
                        lpn=t.lpn,
                        reference_emplacement=t.ancien_reference_emplacement,
                        quantiter_dispo__gt=0
                    )
                    result["quantite_reservee_transfert"] = sum(s.quantite_reserver_transfert or 0 for s in stocks_lpn)
                else:
                    result["quantite_reservee_transfert"] = 0
            
            results.append(result)
        
        if total == 0:
            return Response(
                {"message": "Aucun transfert en cours disponible."},
                status=status.HTTP_204_NO_CONTENT,
            )
        
        return Response({
            "count": total,
            "results": results,
            "page": page,
            "total_pages": (total + limit - 1) // limit if limit > 0 else 1
        }, status=status.HTTP_200_OK)
    


class AddTransfertView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, *args, **kwargs):
        print("add")
        print(request.data)
        cod_barre = request.data.get('cod_barre')
        reference_emplacement = request.data.get('reference_emplacement')
        qte = request.data.get('qte')

        if not cod_barre or not reference_emplacement:
            return Response({"error": "cod_barre et reference_emplacement sont requis"}, status=status.HTTP_400_BAD_REQUEST)
        article = Article.objects.filter(cod_bar1=cod_barre).first()
        if not article:
            return Response({"error": "Article non trouvé"}, status=status.HTTP_404_NOT_FOUND)
        emplacement = Emplacement.objects.filter(reference_emplacement=reference_emplacement).first()
        if not emplacement:
            return Response({"error": "emplacement non trouvé"}, status=status.HTTP_404_NOT_FOUND)
        transfert = TransfertMobile.objects.filter(reference_article=article, statut_transfert='En cours').first()
        if transfert:
            return Response({"error": "Transfer existe Déja"}, status=status.HTTP_404_NOT_FOUND)
        self.creer_transfert(article, emplacement,qte)
        return Response({"message": "Transfert créé avec succès"}, status=status.HTTP_201_CREATED)
    def creer_transfert(self, article, emplacement, qte):
        # Trouver le stock source à partir de l'article et de l'emplacement
        stock_source = Stock.objects.filter(
            reference_article=article,
            reference_emplacement=emplacement
        ).first()
        
        TransfertMobile.objects.create(
            reference_article=article,
            quantite_transferer=qte,
            ancien_reference_emplacement=emplacement,
            ancien_stock_id=stock_source,
            date_debut_transfert=timezone.now(),
            statut_transfert='En cours',
        )
    

        
class TransfertView(APIView):
    """
    Vue pour gérer les transferts d'articles entre emplacements.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Traite une demande de transfert d'article.
        """
        print("\n=== Début du traitement de transfert ===")
        print(f"Données reçues: {request.data}")
        
        try:
            # Validation des données d'entrée
            cod_barre = request.data.get('cod_barre')
            reference_emplacement = request.data.get('reference_emplacement')
            
            print(f"Code-barres reçu: {cod_barre}")
            print(f"Référence emplacement reçue: {reference_emplacement}")
            
            if not all([cod_barre, reference_emplacement]):
                print("❌ Erreur: Données manquantes")
                return Response(
                    {"error": "Le code-barres et la référence d'emplacement sont requis"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Récupération de l'article
            article = self._get_article(cod_barre)
            if not article:
                print(f"❌ Article non trouvé pour le code-barres: {cod_barre}")
                return Response(
                    {"error": f"Article non trouvé avec le code-barres: {cod_barre}"},
                    status=status.HTTP_404_NOT_FOUND
                )
            print(f"✅ Article trouvé: {article}")
                
            # Récupération de l'emplacement
            emplacement = self._get_emplacement(reference_emplacement)
            if not emplacement:
                print(f"❌ Emplacement non trouvé pour la référence: {reference_emplacement}")
                return Response(
                    {"error": f"Emplacement non trouvé avec la référence: {reference_emplacement}"},
                    status=status.HTTP_404_NOT_FOUND
                )
            print(f"✅ Emplacement trouvé: {emplacement}")
            
            # Recherche d'un transfert en cours
            transfert = self._get_transfert_en_cours(article, emplacement)
            print(f"Recherche de transfert en cours: {'Trouvé' if transfert else 'Non trouvé'}")
            
            if transfert:
                print("➡️ Clôture du transfert en cours...")
                self._cloturer_transfert(transfert, emplacement)
                serializer = TransfertMobileSerializer(transfert)
                print("✅ Transfert clôturé avec succès")
                return Response({
                    "message": "Transfert terminé avec succès",
                    "transfert": serializer.data
                }, status=status.HTTP_200_OK)
            
            print("ℹ️ Aucun transfert en cours trouvé")
            return Response({
                "message": "Aucun transfert en cours trouvé"
            }, status=status.HTTP_404_NOT_FOUND)
            
        except Exception as e:
            print(f"❌ Erreur inattendue: {str(e)}")
            return Response({
                "error": f"Une erreur est survenue: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        finally:
            print("=== Fin du traitement de transfert ===\n")
    
    def _get_article(self, cod_barre):
        """Récupère un article par son code-barres."""
        print(f"🔍 Recherche de l'article avec le code-barres: {cod_barre}")
        article = Article.objects.filter(cod_bar1=cod_barre).first()
        print(f"Résultat recherche article: {'Trouvé' if article else 'Non trouvé'}")
        return article
    
    def _get_emplacement(self, reference):
        """Récupère un emplacement par sa référence."""
        print(f"🔍 Recherche de l'emplacement avec la référence: {reference}")
        emplacement = Emplacement.objects.filter(reference_emplacement=reference).first()
        print(f"Résultat recherche emplacement: {'Trouvé' if emplacement else 'Non trouvé'}")
        return emplacement
    
    def _get_transfert_en_cours(self, article, emplacement):
        """Récupère un transfert en cours pour un article et un emplacement."""
        print(f"🔍 Recherche d'un transfert en cours pour l'article {article} à l'emplacement {emplacement}")
        transfert = TransfertMobile.objects.filter(
            reference_article=article,
            ancien_reference_emplacement=emplacement,
            statut_transfert='En cours'
        ).first()
        print(f"Résultat recherche transfert: {'Trouvé' if transfert else 'Non trouvé'}")
        return transfert
    
    def _cloturer_transfert(self, transfert, emplacement):
        """Clôture un transfert en mettant à jour ses informations et les stocks."""
        print(f"📝 Mise à jour du transfert {transfert.id} vers l'emplacement {emplacement}")
        now = timezone.now()
        
        print("Anciennes valeurs:")
        print(f"- Statut: {transfert.statut_transfert}")
        print(f"- Emplacement: {transfert.nouveau_reference_emplacement}")
        
        # Mettre à jour le transfert
        transfert.nouveau_reference_emplacement = emplacement
        transfert.date_fin_transfert = now
        transfert.statut_transfert = 'Transférer'
        transfert.date_statut_cloturer = now
        transfert.save()
        
        # Mettre à jour les stocks et créer le mouvement
        # Si ancien_stock_id n'est pas défini, le trouver depuis l'emplacement source
        if not transfert.ancien_stock_id and transfert.ancien_reference_emplacement and transfert.reference_article:
            stock_source = Stock.objects.filter(
                reference_article=transfert.reference_article,
                reference_emplacement=transfert.ancien_reference_emplacement
            ).first()
            if stock_source:
                transfert.ancien_stock_id = stock_source
                transfert.save()
        
        if transfert.ancien_stock_id and transfert.reference_article:
            # Diminuer le stock source
            stock_source = transfert.ancien_stock_id
            stock_source.quantiter_dispo = stock_source.quantiter_dispo - transfert.quantite_transferer
            stock_source.observation = f'Transfer OUT de : {transfert.quantite_transferer} TO stock ID: {transfert.nouveaux_stock_id.id if transfert.nouveaux_stock_id else "new"}'
            stock_source.save()
            
            # Récupérer ou créer le stock destination
            dest_filters = {
                'reference_article': transfert.reference_article,
                'reference_emplacement': emplacement,
                'n_lot': getattr(stock_source, 'n_lot', None),
                'dlc': getattr(stock_source, 'dlc', None),
            }
            
            if Stock.objects.filter(**dest_filters).exists():
                stock_dest = Stock.objects.get(**dest_filters)
                stock_dest.quantiter_dispo = stock_dest.quantiter_dispo + transfert.quantite_transferer
            else:
                stock_dest = Stock.objects.create(
                    reference_article=transfert.reference_article,
                    quantiter_dispo=transfert.quantite_transferer,
                    quantite_reserver=0,
                    reference_emplacement=emplacement,
                    n_lot=getattr(stock_source, 'n_lot', None),
                    dlc=getattr(stock_source, 'dlc', None),
                    observation=f'Transfer IN de : {transfert.quantite_transferer} BY stock ID: {stock_source.id}'
                )
            
            # Mettre à jour la référence du stock destination dans le transfert
            transfert.nouveaux_stock_id = stock_dest
            transfert.save()
            
            # Créer le mouvement TRANSFERT
            from uuid import uuid4
            transfer_ref = str(uuid4())
            # Récupérer le LPN depuis le stock source ou destination
            lpn_value = None
            if hasattr(stock_source, 'lpn') and stock_source.lpn:
                lpn_value = stock_source.lpn
            elif hasattr(stock_dest, 'lpn') and stock_dest.lpn:
                lpn_value = stock_dest.lpn
            MouvementStock.objects.create(
                article=stock_dest.reference_article,
                reference_article=stock_dest.reference_article.reference_article if stock_dest.reference_article else '',
                designation_article=stock_dest.reference_article.designation_article if hasattr(stock_dest.reference_article, 'designation_article') else '',
                famille_article=str(stock_dest.reference_article.famille_article) if hasattr(stock_dest.reference_article, 'famille_article') else '',
                rotation_type=getattr(stock_dest.reference_article, 'rotation_type', ''),
                unite_mesure=getattr(stock_dest.reference_article, 'unite_mesure', ''),
                tracabilite=getattr(stock_dest.reference_article, 'tracabilite', ''),
                controle_lot_par_prevu=getattr(stock_dest.reference_article, 'controle_lot_par_prevu', ''),
                dlc_type=getattr(stock_dest.reference_article, 'dlc_type', ''),
                duree_vie_jours=getattr(stock_dest.reference_article, 'duree_vie_jours', None),
                n_lot=getattr(stock_dest, 'n_lot', '') or '',
                dlc=getattr(stock_dest, 'dlc', None),
                type_mouvement='TRANSFERT',
                quantite=transfert.quantite_transferer,
                emplacement_code=str(stock_dest.reference_emplacement) if stock_dest.reference_emplacement else '',
                emplacement_source=str(stock_source.reference_emplacement) if stock_source.reference_emplacement else '',
                reference_transfert=transfer_ref,
                lpn=lpn_value,
                user=self.request.user if hasattr(self, 'request') and hasattr(self.request, 'user') and self.request.user.is_authenticated else None,
            )
        
        print("Nouvelles valeurs:")
        print(f"- Statut: {transfert.statut_transfert}")
        print(f"- Emplacement: {transfert.nouveau_reference_emplacement}")
        print(f"- Date de fin: {transfert.date_fin_transfert}")


        


class AnnulerTransfertAPIView(APIView):
    """
    API pour annuler un transfert en cours par code-barres (ancienne méthode).
    DÉPRÉCIÉE : Utiliser AnnulerTransfertMobileAPIView avec transfert_id.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, codebarre):
        article = Article.objects.filter(cod_bar1=codebarre).first()
        if not article:
            return Response(
                {"error": "Article non trouvé"}, status=status.HTTP_404_NOT_FOUND
            )
        transfert = TransfertMobile.objects.filter(
            reference_article=article, statut_transfert="En cours"
        ).first()
        if not transfert:
            return Response(
                {"error": "Aucun transfert en cours trouvé pour cet article"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Utiliser la nouvelle méthode d'annulation
        annuler_view = AnnulerTransfertMobileAPIView()
        return annuler_view._annuler_transfert_internal(transfert, request.user)


class AnnulerTransfertMobileAPIView(APIView):
    """
    API pour annuler un transfert en cours (article ou LPN).
    Conforme SAP WM : libère les quantités réservées et supprime les mouvements temporaires.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, transfert_id):
        """
        Annule un transfert en cours.
        
        POST /transfert/annuler-mobile/{transfert_id}/
        
        Returns:
        {
            "message": "Transfert annulé avec succès",
            "transfert_id": 123,
            "quantite_liberee": 50,
            "mouvements_supprimes": 1
        }
        """
        # Récupérer le transfert
        transfert = TransfertMobile.objects.filter(
            id=transfert_id,
            statut_transfert='En cours'
        ).first()
        
        if not transfert:
            return Response(
                {"error": f"Transfert {transfert_id} non trouvé ou déjà finalisé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que l'utilisateur peut annuler ce transfert (optionnel : seulement le créateur)
        if transfert.user and transfert.user != request.user:
            return Response(
                {"error": "Vous ne pouvez annuler que vos propres transferts"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return self._annuler_transfert_internal(transfert, request.user)
    
    def _annuler_transfert_internal(self, transfert, user):
        """
        Méthode interne pour annuler un transfert.
        Peut être appelée depuis d'autres vues.
        """
        quantite_liberee = 0
        
        try:
            if transfert.is_lpn_transfert:
                # ✅ Annulation transfert LPN
                lpn = transfert.lpn
                emp_source = transfert.ancien_reference_emplacement
                
                if emp_source:
                    # Récupérer tous les stocks du LPN
                    stocks_lpn = Stock.objects.filter(
                        lpn=lpn,
                        reference_emplacement=emp_source,
                        quantiter_dispo__gt=0
                    )
                    
                    # Libérer les quantités réservées pour transfert
                    for stock in stocks_lpn:
                        quantite_liberee += stock.quantite_reserver_transfert or 0
                        stock.quantite_reserver_transfert = 0
                        stock.observation = f'Transfert LPN {lpn} annulé (Transfert ID: {transfert.id})'
                        stock.save()
            else:
                # ✅ Annulation transfert article
                stock_source = transfert.ancien_stock_id
                if stock_source:
                    quantite_liberee = stock_source.quantite_reserver_transfert or 0
                    stock_source.quantite_reserver_transfert = 0
                    stock_source.observation = f'Transfert annulé (Transfert ID: {transfert.id})'
                    stock_source.save()
            
            # ✅ Supprimer les MouvementStock créés à l'étape 2A
            transfer_ref = transfert.observation.split('Ref: ')[-1] if 'Ref: ' in transfert.observation else None
            mouvements_count = 0
            if transfer_ref:
                mouvements = MouvementStock.objects.filter(reference_transfert=transfer_ref)
                mouvements_count = mouvements.count()
                mouvements.delete()
            
            # ✅ Mettre à jour le statut du transfert
            # On utilise 'Creer' pour indiquer que le transfert a été annulé
            # (ou on pourrait ajouter un statut 'Annule' dans le modèle)
            transfert.statut_transfert = 'Creer'
            transfert.observation = f'Transfert annulé le {timezone.now().isoformat()} par {user.username}'
            transfert.save()
            
            return Response({
                "message": "Transfert annulé avec succès",
                "transfert_id": transfert.id,
                "quantite_liberee": quantite_liberee,
                "mouvements_supprimes": mouvements_count,
                "type": "lpn" if transfert.is_lpn_transfert else "article"
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {"error": f"Erreur lors de l'annulation: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ============================================================================
# NOUVELLES APIs POUR TRANSFERTS MOBILES (Workflow en 2 étapes conforme SAP WM)
# ============================================================================

class TransfertArticleMobileAPIView(APIView):
    """
    API pour transfert par article en 2 étapes selon votre proposition.
    Workflow conforme SAP WM avec statut intermédiaire "En transfert".
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        """
        ÉTAPE 1 : Consultation article après scan code-barres.
        Retourne l'article et la liste des emplacements où il existe.
        
        GET /transfert/article/?cod_barre=1234567890123
        """
        cod_barre = request.query_params.get('cod_barre')
        
        if not cod_barre:
            return Response(
                {"error": "cod_barre requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer article
        article = Article.objects.filter(cod_bar1=cod_barre).first()
        if not article:
            return Response(
                {"error": f"Article non trouvé: {cod_barre}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Récupérer tous les stocks disponibles pour cet article
        stocks = Stock.objects.filter(
            reference_article=article,
            quantiter_dispo__gt=0
        ).select_related('reference_emplacement')
        
        if not stocks.exists():
            return Response(
                {"error": f"Aucun stock disponible pour {article.reference_article}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        emplacements = []
        for stock in stocks:
            # Compter si plusieurs stocks au même emplacement
            stocks_meme_emp = stocks.filter(
                reference_emplacement=stock.reference_emplacement
            )
            has_multiple_stocks = stocks_meme_emp.count() > 1
            
            emplacements.append({
                "stock_id": stock.id,  # ✅ Important pour sélection précise
                "reference_emplacement": stock.reference_emplacement.reference_emplacement,
                "quantite_disponible": stock.quantiter_dispo,
                "quantite_reservee_commandes": stock.quantite_reserver,
                "quantite_reservee_transferts": stock.quantite_reserver_transfert or 0,
                "quantite_disponible_pour_transfert": stock.quantite_disponible_pour_transfert,  # ✅ Disponibilité pour transfert
                "quantite_totale": stock.quantite_totale,  # ✅ Total stock
                "lpn": stock.lpn or None,
                "n_lot": stock.n_lot or None,
                "dlc": stock.dlc.strftime('%Y-%m-%d') if stock.dlc else None,
                "has_multiple_stocks": has_multiple_stocks,  # ✅ Indicateur si plusieurs lots
                "message": "Plusieurs lots disponibles à cet emplacement. Utilisez stock_id pour sélection précise." if has_multiple_stocks else None
            })
        
        return Response({
            "article": {
                "reference": article.reference_article,
                "designation": article.designation_article,
                "cod_barre": cod_barre,
                "famille": article.famille_article.code_famille if article.famille_article else None
            },
            "emplacements": emplacements,
            "message": "Sélectionnez l'emplacement source. Si plusieurs lots au même emplacement, précisez le stock_id lors de la création du transfert."
        }, status=status.HTTP_200_OK)
    
    @transaction.atomic
    def post(self, request):
        """
        ÉTAPE 2A : Création du transfert (scan emplacement source + déclaration quantité)
        OU
        ÉTAPE 2B : Finalisation du transfert (scan emplacement destination)
        """
        action = request.data.get('action')
        
        if action == 'creer':
            return self._creer_transfert(request)
        elif action == 'finaliser':
            return self._finaliser_transfert(request)
        else:
            return Response(
                {"error": "action doit être 'creer' ou 'finaliser'"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def _creer_transfert(self, request):
        """
        ÉTAPE 2A : Crée un transfert avec statut "En cours" (équivalent SAP WM LTAP).
        La quantité est réservée (quantite_reserver) et un MouvementStock est créé
        avec un statut intermédiaire via TransfertMobile.
        """
        cod_barre = request.data.get('cod_barre')
        emplacement_source = request.data.get('emplacement_source')
        
        if not all([cod_barre, emplacement_source]):
            return Response(
                {"error": "cod_barre et emplacement_source requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer article
        article = Article.objects.filter(cod_bar1=cod_barre).first()
        if not article:
            return Response(
                {"error": f"Article non trouvé: {cod_barre}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Récupérer emplacement source
        emp_source = Emplacement.objects.filter(
            reference_emplacement=emplacement_source
        ).first()
        if not emp_source:
            return Response(
                {"error": f"Emplacement non trouvé: {emplacement_source}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ✅ Verrouiller le stock pour éviter race conditions (SAP WM)
        stock_id = request.data.get('stock_id')  # Permettre sélection précise si plusieurs stocks
        
        if stock_id:
            stock_source = Stock.objects.select_for_update().filter(
                id=stock_id,
                reference_article=article,
                reference_emplacement=emp_source,
                quantiter_dispo__gt=0
            ).first()
        else:
            stock_source = Stock.objects.select_for_update().filter(
                reference_article=article,
                reference_emplacement=emp_source,
                quantiter_dispo__gt=0
            ).first()
        
        if not stock_source:
            return Response(
                {"error": f"Aucun stock disponible pour {article.reference_article} à {emplacement_source}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ✅ Vérifier que l'emplacement source n'est pas bloqué
        if emp_source.statut_emplacement == 'BLOQUER':
            return Response(
                {
                    "error": {
                        "code": "EMPLACEMENT_BLOQUE",
                        "message": "Emplacement source bloqué",
                        "details": {
                            "emplacement": emplacement_source,
                            "statut": "BLOQUER"
                        },
                        "suggestion": "Choisir un autre emplacement source"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Calculer quantité disponible pour transfert (disponible - réservé commandes)
        quantite_disponible_pour_transfert = stock_source.quantite_disponible_pour_transfert
        
        # Quantité à transférer
        quantite = request.data.get('quantite', quantite_disponible_pour_transfert)
        
        if quantite <= 0:
            return Response(
                {
                    "error": {
                        "code": "QUANTITE_INVALIDE",
                        "message": "La quantité doit être supérieure à 0",
                        "details": {
                            "quantite_demandee": quantite
                        }
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if quantite > quantite_disponible_pour_transfert:
            return Response(
                {
                    "error": {
                        "code": "STOCK_INSUFFISANT",
                        "message": "Quantité disponible insuffisante pour transfert",
                        "details": {
                            "quantite_demandee": quantite,
                            "quantite_disponible_totale": stock_source.quantiter_dispo,
                            "quantite_reservee_commandes": stock_source.quantite_reserver,
                            "quantite_reservee_transferts": stock_source.quantite_reserver_transfert or 0,
                            "quantite_disponible_pour_transfert": quantite_disponible_pour_transfert
                        },
                        "suggestion": f"Quantité maximale transférable : {quantite_disponible_pour_transfert}"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Vérifier qu'il n'y a pas déjà un transfert en cours pour ce stock
        transfert_existant = TransfertMobile.objects.filter(
            ancien_stock_id=stock_source,
            statut_transfert='En cours'
        ).first()
        
        if transfert_existant:
            return Response(
                {
                    "error": {
                        "code": "TRANSFERT_EN_COURS",
                        "message": "Un transfert est déjà en cours pour ce stock",
                        "details": {
                            "transfert_id": transfert_existant.id,
                            "date_creation": transfert_existant.date_debut_transfert.isoformat() if transfert_existant.date_debut_transfert else None,
                            "utilisateur": transfert_existant.user.username if transfert_existant.user else None
                        },
                        "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        generer_nouveau_lpn = request.data.get('generer_nouveau_lpn', False)
        
        # ✅ Créer TransfertMobile avec statut "En cours" (équivalent SAP WM LTAP)
        transfert = TransfertMobile.objects.create(
            reference_article=article,
            ancien_reference_emplacement=emp_source,
            ancien_stock_id=stock_source,
            quantite_transferer=quantite,
            statut_transfert='En cours',
            date_debut_transfert=timezone.now(),
            date_statut_en_cours=timezone.now(),
            generer_nouveau_lpn=generer_nouveau_lpn,
            user=request.user,  # ✅ Traçabilité utilisateur
        )
        
        # ✅ Réserver la quantité pour transfert (quantite_reserver_transfert)
        stock_source.quantite_reserver_transfert = (stock_source.quantite_reserver_transfert or 0) + quantite
        stock_source.observation = f'Transfert en cours - Quantité réservée: {quantite} (Transfert ID: {transfert.id})'
        stock_source.save()
        
        # ✅ Créer MouvementStock avec statut "EN TRANSFERT" (création manuelle car stock_dest n'existe pas encore)
        transfer_ref = str(uuid4())
        article_obj = stock_source.reference_article
        
        mouvement = MouvementStock.objects.create(
            article=article_obj,
            reference_article=article_obj.reference_article if article_obj else '',
            designation_article=article_obj.designation_article if hasattr(article_obj, 'designation_article') else '',
            famille_article=str(article_obj.famille_article) if hasattr(article_obj, 'famille_article') else '',
            rotation_type=getattr(article_obj, 'rotation_type', '') if article_obj else '',
            unite_mesure=getattr(article_obj, 'unite_mesure', '') if article_obj else '',
            tracabilite=getattr(article_obj, 'tracabilite', '') if article_obj else '',
            controle_lot_par_prevu=getattr(article_obj, 'controle_lot_par_prevu', '') if article_obj else '',
            dlc_type=getattr(article_obj, 'dlc_type', '') if article_obj else '',
            duree_vie_jours=getattr(article_obj, 'duree_vie_jours', None) if article_obj else None,
            n_lot=getattr(stock_source, 'n_lot', '') or '',
            dlc=getattr(stock_source, 'dlc', None),
            type_mouvement='TRANSFERT',
            quantite=quantite,
            emplacement_code='',  # Sera mis à jour à la finalisation
            emplacement_source=str(emp_source.reference_emplacement) if emp_source else '',
            reference_transfert=transfer_ref,
            lpn=None,  # Sera déterminé à la finalisation
            user=request.user,
            transfert_mobile=transfert,  # ✅ NOUVEAU : Lien direct
        )
        
        # Stocker la référence du mouvement dans le transfert
        transfert.observation = f'Mouvement créé: {mouvement.id}, Ref: {transfer_ref}'
        transfert.save()
        
        # Calculer timeout (2 heures)
        from datetime import timedelta
        timeout = transfert.date_debut_transfert + timedelta(hours=2)
        
        return Response({
            "message": "Transfert créé avec succès",
            "transfert": {
                "id": transfert.id,
                "article": article.reference_article,
                "emplacement_source": emplacement_source,
                "quantite": quantite,
                "quantite_reservee": quantite,
                "statut": "En cours",
                "reference_transfert": transfer_ref,
                "date_creation": transfert.date_debut_transfert.isoformat(),
                "timeout": timeout.isoformat(),
                "instructions": [
                    "1. Déplacez-vous vers l'emplacement destination",
                    "2. Scannez le code-barres de l'emplacement destination",
                    "3. Confirmez le transfert",
                    "⚠️ Le transfert expirera dans 2 heures si non finalisé"
                ]
            }
        }, status=status.HTTP_201_CREATED)
    
    def _finaliser_transfert(self, request):
        """
        ÉTAPE 2B : Finalise le transfert (scan emplacement destination).
        Exécute le transfert réel et met à jour le MouvementStock.
        """
        transfert_id = request.data.get('transfert_id')
        emplacement_dest = request.data.get('emplacement_dest')
        
        if not all([transfert_id, emplacement_dest]):
            return Response(
                {"error": "transfert_id et emplacement_dest requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer le transfert
        transfert = TransfertMobile.objects.filter(
            id=transfert_id,
            statut_transfert='En cours'
        ).first()
        
        if not transfert:
            return Response(
                {"error": f"Transfert {transfert_id} non trouvé ou déjà finalisé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Récupérer emplacement destination
        emp_dest = Emplacement.objects.filter(
            reference_emplacement=emplacement_dest
        ).first()
        if not emp_dest:
            return Response(
                {"error": f"Emplacement destination non trouvé: {emplacement_dest}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que source != destination
        if transfert.ancien_reference_emplacement.id == emp_dest.id:
            return Response(
                {"error": "L'emplacement source et destination doivent être différents"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Verrouiller le stock source pour éviter race conditions
        stock_source = Stock.objects.select_for_update().filter(
            id=transfert.ancien_stock_id.id
        ).first()
        
        if not stock_source:
            return Response(
                {
                    "error": {
                        "code": "STOCK_INTROUVABLE",
                        "message": "Stock source non trouvé pour ce transfert",
                        "details": {
                            "transfert_id": transfert_id
                        }
                    }
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ✅ Vérifier cohérence complète (quantité disponible pour transfert)
        quantite_disponible_pour_transfert = stock_source.quantite_disponible_pour_transfert
        
        if quantite_disponible_pour_transfert < transfert.quantite_transferer:
            return Response(
                {
                    "error": {
                        "code": "QUANTITE_DEVENUE_INSUFFISANTE",
                        "message": "Quantité devenue insuffisante pour transfert",
                        "details": {
                            "quantite_reservee_transfert": transfert.quantite_transferer,
                            "quantite_disponible_actuelle": quantite_disponible_pour_transfert,
                            "quantite_disponible_totale": stock_source.quantiter_dispo,
                            "quantite_reservee_commandes": stock_source.quantite_reserver,
                            "quantite_reservee_transferts": stock_source.quantite_reserver_transfert or 0
                        },
                        "suggestion": "Le stock a été modifié. Annulez et recréez le transfert."
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Validation emplacement destination complète
        if emp_dest.statut_emplacement == 'BLOQUER':
            return Response(
                {
                    "error": {
                        "code": "EMPLACEMENT_DEST_BLOQUE",
                        "message": "Emplacement destination bloqué",
                        "details": {
                            "emplacement": emplacement_dest,
                            "statut": "BLOQUER"
                        },
                        "suggestion": "Choisir un autre emplacement destination"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Validation zone complète (pour article)
        from master.validators import TransfertValidator
        validation = TransfertValidator.valider_transfert_article(
            stock_source, emp_dest, transfert.quantite_transferer
        )
        if not validation['valide']:
            return Response(
                {
                    "error": {
                        "code": "VALIDATION_ECHOUEE",
                        "message": "Validation échouée",
                        "details": {
                            "message_validation": validation['message'],
                            "emplacement_source": transfert.ancien_reference_emplacement.reference_emplacement,
                            "emplacement_dest": emplacement_dest
                        },
                        "suggestion": "Vérifiez les règles de zone et le statut des emplacements"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        generer_nouveau_lpn = getattr(transfert, 'generer_nouveau_lpn', False)
        
        try:
            # ✅ Utiliser le service centralisé pour exécuter le transfert
            result = TransfertService.transferer_article(
                stock_source=stock_source,
                emplacement_dest=emp_dest,
                quantite=transfert.quantite_transferer,
                user=request.user,
                generer_nouveau_lpn=generer_nouveau_lpn,
                transfert_mobile=transfert  # ✅ NOUVEAU : Passer le transfert
            )
            
            # ✅ Libérer la quantité réservée pour transfert
            stock_source.quantite_reserver_transfert = (stock_source.quantite_reserver_transfert or 0) - transfert.quantite_transferer
            if stock_source.quantite_reserver_transfert < 0:
                stock_source.quantite_reserver_transfert = 0
            stock_source.save()
            
            # ✅ Mettre à jour le TransfertMobile
            transfert.nouveau_reference_emplacement = emp_dest
            transfert.nouveaux_stock_id = result['stock_dest']
            transfert.statut_transfert = 'Transférer'
            transfert.date_fin_transfert = timezone.now()
            transfert.date_statut_cloturer = timezone.now()
            transfert.save()
            
            # ✅ Mettre à jour le MouvementStock existant (créé à l'étape 2A)
            transfer_ref = transfert.observation.split('Ref: ')[-1] if 'Ref: ' in transfert.observation else None
            if transfer_ref:
                mouvement = MouvementStock.objects.filter(reference_transfert=transfer_ref).first()
                if mouvement:
                    # Mettre à jour avec les informations finales
                    mouvement.emplacement_code = str(emp_dest.reference_emplacement)
                    mouvement.lpn = result.get('lpn')
                    mouvement.save()
            
            return Response({
                "message": "Transfert terminé avec succès",
                "transfert": {
                    "id": transfert.id,
                    "article": transfert.reference_article.reference_article if transfert.reference_article else '',
                    "quantite": transfert.quantite_transferer,
                    "emplacement_source": transfert.ancien_reference_emplacement.reference_emplacement,
                    "emplacement_dest": emplacement_dest,
                    "statut": "Transférer",
                    "lpn": result.get('lpn'),
                    "reference_transfert": result.get('reference_transfert')
                }
            }, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": f"Erreur lors du transfert: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TransfertLpnMobileAPIView(APIView):
    """
    API pour transfert par LPN complet selon votre proposition.
    Workflow en 2 étapes (même que transfert article) mais SANS validation zone.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        """
        ÉTAPE 1 : Consultation LPN après scan.
        Retourne le LPN et la liste des emplacements où il existe.
        
        GET /transfert/lpn/?lpn=000123456789012345
        """
        lpn = request.query_params.get('lpn')
        
        if not lpn:
            return Response(
                {"error": "lpn requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer tous les stocks du LPN (tous emplacements)
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0
        ).select_related('reference_article', 'reference_emplacement')
        
        if not stocks_lpn.exists():
            return Response(
                {"error": f"LPN {lpn} non trouvé ou vide"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Grouper par emplacement
        emplacements_dict = {}
        for stock in stocks_lpn:
            emp_ref = stock.reference_emplacement.reference_emplacement
            if emp_ref not in emplacements_dict:
                emplacements_dict[emp_ref] = {
                    "reference_emplacement": emp_ref,
                    "articles": [],
                    "quantite_totale": 0
                }
            
            emplacements_dict[emp_ref]["articles"].append({
                "reference_article": stock.reference_article.reference_article if stock.reference_article else '',
                "designation": stock.reference_article.designation_article if stock.reference_article else '',
                "quantite": stock.quantiter_dispo,
                "n_lot": stock.n_lot or '',
                "dlc": stock.dlc.strftime('%Y-%m-%d') if stock.dlc else None,
            })
            emplacements_dict[emp_ref]["quantite_totale"] += stock.quantiter_dispo
        
        emplacements = []
        for emp_data in emplacements_dict.values():
            emp_data["nombre_articles"] = len(emp_data["articles"])
            emplacements.append(emp_data)
        
        return Response({
            "lpn": lpn,
            "emplacements": emplacements
        }, status=status.HTTP_200_OK)
    
    @transaction.atomic
    def post(self, request):
        """
        ÉTAPE 2A : Création du transfert LPN (scan emplacement source)
        OU
        ÉTAPE 2B : Finalisation du transfert LPN (scan emplacement destination)
        """
        action = request.data.get('action')
        
        if action == 'creer':
            return self._creer_transfert_lpn(request)
        elif action == 'finaliser':
            return self._finaliser_transfert_lpn(request)
        else:
            return Response(
                {"error": "action doit être 'creer' ou 'finaliser'"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def _creer_transfert_lpn(self, request):
        """
        ÉTAPE 2A : Crée un transfert LPN avec statut "En cours".
        Réserve les quantités pour tous les stocks du LPN.
        PAS DE VALIDATION ZONE ❌
        """
        lpn = request.data.get('lpn')
        emplacement_source = request.data.get('emplacement_source')
        
        if not all([lpn, emplacement_source]):
            return Response(
                {"error": "lpn et emplacement_source requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer emplacement source
        emp_source = Emplacement.objects.filter(
            reference_emplacement=emplacement_source
        ).first()
        if not emp_source:
            return Response(
                {"error": f"Emplacement non trouvé: {emplacement_source}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ✅ Vérifier que l'emplacement source n'est pas bloqué
        if emp_source.statut_emplacement == 'BLOQUER':
            return Response(
                {
                    "error": {
                        "code": "EMPLACEMENT_BLOQUE",
                        "message": "Emplacement source bloqué",
                        "details": {
                            "emplacement": emplacement_source,
                            "statut": "BLOQUER"
                        },
                        "suggestion": "Choisir un autre emplacement source"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Verrouiller les stocks LPN pour éviter race conditions
        stocks_lpn = Stock.objects.select_for_update().filter(
            lpn=lpn,
            quantiter_dispo__gt=0,
            reference_emplacement=emp_source
        )
        
        if not stocks_lpn.exists():
            return Response(
                {
                    "error": {
                        "code": "LPN_INTROUVABLE",
                        "message": f"LPN {lpn} non trouvé ou vide à l'emplacement {emplacement_source}",
                        "details": {
                            "lpn": lpn,
                            "emplacement": emplacement_source
                        }
                    }
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ✅ Vérifier disponibilité pour transfert pour tous les stocks du LPN
        stocks_insuffisants = []
        for stock in stocks_lpn:
            quantite_disponible_pour_transfert = stock.quantite_disponible_pour_transfert
            if quantite_disponible_pour_transfert <= 0:
                stocks_insuffisants.append({
                    "article": stock.reference_article.reference_article if stock.reference_article else None,
                    "quantite_disponible_pour_transfert": quantite_disponible_pour_transfert,
                    "quantite_disponible_totale": stock.quantiter_dispo,
                    "quantite_reservee_commandes": stock.quantite_reserver,
                    "quantite_reservee_transferts": stock.quantite_reserver_transfert or 0
                })
        
        if stocks_insuffisants:
            return Response(
                {
                    "error": {
                        "code": "STOCKS_LPN_INSUFFISANTS",
                        "message": "Certains stocks du LPN ont une disponibilité insuffisante",
                        "details": {
                            "lpn": lpn,
                            "stocks_insuffisants": stocks_insuffisants
                        },
                        "suggestion": "Attendre la libération des quantités réservées ou annuler les autres transferts"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Vérifier qu'il n'y a pas déjà un transfert en cours pour ce LPN
        transfert_existant = TransfertMobile.objects.filter(
            lpn=lpn,
            ancien_reference_emplacement=emp_source,
            statut_transfert='En cours',
            is_lpn_transfert=True
        ).first()
        
        if transfert_existant:
            return Response(
                {
                    "error": {
                        "code": "TRANSFERT_LPN_EN_COURS",
                        "message": "Un transfert est déjà en cours pour ce LPN",
                        "details": {
                            "transfert_id": transfert_existant.id,
                            "date_creation": transfert_existant.date_debut_transfert.isoformat() if transfert_existant.date_debut_transfert else None,
                            "utilisateur": transfert_existant.user.username if transfert_existant.user else None
                        },
                        "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Créer TransfertMobile avec statut "En cours"
        # Calculer quantité totale disponible pour transfert
        quantite_totale = sum(s.quantite_disponible_pour_transfert for s in stocks_lpn)
        transfert = TransfertMobile.objects.create(
            ancien_reference_emplacement=emp_source,
            quantite_transferer=quantite_totale,
            statut_transfert='En cours',
            date_debut_transfert=timezone.now(),
            date_statut_en_cours=timezone.now(),
            is_lpn_transfert=True,
            lpn=lpn,
            user=request.user,  # ✅ Traçabilité utilisateur
        )
        
        # ✅ Réserver les quantités pour tous les stocks du LPN
        transfer_ref = str(uuid4())
        mouvements_crees = []
        
        for stock in stocks_lpn:
            # ✅ Réserver la quantité disponible pour transfert
            quantite_a_reserver = stock.quantite_disponible_pour_transfert
            stock.quantite_reserver_transfert = (stock.quantite_reserver_transfert or 0) + quantite_a_reserver
            stock.observation = f'Transfert LPN en cours - Quantité réservée: {quantite_a_reserver} (Transfert ID: {transfert.id})'
            stock.save()
            
            # Créer MouvementStock pour chaque stock
            article_obj = stock.reference_article
            mouvement = MouvementStock.objects.create(
                article=article_obj,
                reference_article=article_obj.reference_article if article_obj else '',
                designation_article=article_obj.designation_article if hasattr(article_obj, 'designation_article') else '',
                famille_article=str(article_obj.famille_article) if hasattr(article_obj, 'famille_article') else '',
                rotation_type=getattr(article_obj, 'rotation_type', '') if article_obj else '',
                unite_mesure=getattr(article_obj, 'unite_mesure', '') if article_obj else '',
                tracabilite=getattr(article_obj, 'tracabilite', '') if article_obj else '',
                controle_lot_par_prevu=getattr(article_obj, 'controle_lot_par_prevu', '') if article_obj else '',
                dlc_type=getattr(article_obj, 'dlc_type', '') if article_obj else '',
                duree_vie_jours=getattr(article_obj, 'duree_vie_jours', None) if article_obj else None,
                n_lot=getattr(stock, 'n_lot', '') or '',
                dlc=getattr(stock, 'dlc', None),
                type_mouvement='TRANSFERT',
                quantite=stock.quantiter_dispo,
                emplacement_code='',  # Sera mis à jour à la finalisation
                emplacement_source=str(emp_source.reference_emplacement) if emp_source else '',
                reference_transfert=transfer_ref,
                lpn=lpn,
                user=request.user,
                transfert_mobile=transfert,  # ✅ NOUVEAU : Lien direct
            )
            mouvements_crees.append(mouvement.id)
        
        transfert.observation = f'Mouvements créés: {", ".join(map(str, mouvements_crees))}, Ref: {transfer_ref}'
        transfert.save()
        
        articles_info = []
        for stock in stocks_lpn:
            articles_info.append({
                "reference_article": stock.reference_article.reference_article if stock.reference_article else '',
                "quantite": stock.quantiter_dispo
            })
        
        return Response({
            "message": "Transfert LPN créé. Scannez l'emplacement destination pour finaliser.",
            "transfert": {
                "id": transfert.id,
                "lpn": lpn,
                "emplacement_source": emplacement_source,
                "nombre_articles": len(articles_info),
                "articles": articles_info,
                "statut": "En cours",
                "reference_transfert": transfer_ref
            }
        }, status=status.HTTP_201_CREATED)
    
    def _finaliser_transfert_lpn(self, request):
        """
        ÉTAPE 2B : Finalise le transfert LPN (scan emplacement destination).
        Exécute le transfert réel pour tous les stocks du LPN.
        PAS DE VALIDATION ZONE ❌
        """
        transfert_id = request.data.get('transfert_id')
        emplacement_dest = request.data.get('emplacement_dest')
        
        if not all([transfert_id, emplacement_dest]):
            return Response(
                {"error": "transfert_id et emplacement_dest requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer le transfert
        transfert = TransfertMobile.objects.filter(
            id=transfert_id,
            statut_transfert='En cours',
            is_lpn_transfert=True
        ).first()
        
        if not transfert:
            return Response(
                {"error": f"Transfert LPN {transfert_id} non trouvé ou déjà finalisé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Récupérer emplacement destination
        emp_dest = Emplacement.objects.filter(
            reference_emplacement=emplacement_dest
        ).first()
        if not emp_dest:
            return Response(
                {"error": f"Emplacement destination non trouvé: {emplacement_dest}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que source != destination
        if transfert.ancien_reference_emplacement.id == emp_dest.id:
            return Response(
                {"error": "L'emplacement source et destination doivent être différents"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        lpn = transfert.lpn
        emp_source = transfert.ancien_reference_emplacement
        
        # Récupérer stocks LPN à l'emplacement source
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0,
            reference_emplacement=emp_source
        )
        
        if not stocks_lpn.exists():
            return Response(
                {"error": f"LPN {lpn} non trouvé ou vide à l'emplacement {emp_source.reference_emplacement}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            # ✅ Utiliser le service centralisé pour exécuter le transfert
            result = TransfertService.transferer_lpn_complet(
                lpn=lpn,
                emplacement_dest=emp_dest,
                emplacement_source=emp_source,
                user=request.user,
                transfert_mobile=transfert  # ✅ NOUVEAU : Passer le transfert
            )
            
            # ✅ Libérer les quantités réservées pour transfert
            for stock in stocks_lpn:
                quantite_a_liberer = stock.quantiter_dispo
                stock.quantite_reserver_transfert = (stock.quantite_reserver_transfert or 0) - quantite_a_liberer
                if stock.quantite_reserver_transfert < 0:
                    stock.quantite_reserver_transfert = 0
                stock.save()
            
            # ✅ Mettre à jour le TransfertMobile
            transfert.nouveau_reference_emplacement = emp_dest
            transfert.statut_transfert = 'Transférer'
            transfert.date_fin_transfert = timezone.now()
            transfert.date_statut_cloturer = timezone.now()
            transfert.save()
            
            # ✅ Mettre à jour les MouvementsStock existants (créés à l'étape 2A)
            transfer_ref = transfert.observation.split('Ref: ')[-1] if 'Ref: ' in transfert.observation else None
            if transfer_ref:
                mouvements = MouvementStock.objects.filter(reference_transfert=transfer_ref)
                for mouvement in mouvements:
                    mouvement.emplacement_code = str(emp_dest.reference_emplacement)
                    mouvement.save()
            
            return Response({
                "message": "Transfert LPN terminé avec succès",
                "transfert": {
                    "id": transfert.id,
                    "lpn": lpn,
                    "emplacement_source": emp_source.reference_emplacement,
                    "emplacement_dest": emplacement_dest,
                    "nombre_articles": result['nombre_articles'],
                    "articles_transferes": result['articles_transferes'],
                    "statut": "Transférer",
                    "reference_transfert": result['reference_transfert']
                }
            }, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": f"Erreur lors du transfert: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==================== APIs RÉCOLTE NUMÉROS DE SÉRIE ====================

class CommandesRecolteSerieAPIView(APIView):
    """
    API pour lister les récoltes série avec tâches en attente
    TOTALEMENT SÉPARÉ de CommandeMobile (préparation)
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        """
        Liste les récoltes série avec tâches en attente ou en cours
        """
        # Récupérer les récoltes série avec tâches en attente ou en cours
        recoltes_serie = RecolteSerieMobile.objects.filter(
            statut_recolte__in=['En attente', 'En cours']
        ).distinct().prefetch_related('details_recolte')
        
        recoltes_data = []
        
        for recolte in recoltes_serie:
            # Compter les tâches en attente
            tasks_en_attente = Detail_recolteSerieMobile.objects.filter(
                recolte_serie=recolte,
                statut_recolte='En attente'
            ).count()
            
            # Compter les tâches en cours (en cours de récolte)
            tasks_en_cours = Detail_recolteSerieMobile.objects.filter(
                recolte_serie=recolte,
                statut_recolte='En attente',
                quantite_recoltee__gt=0
            ).count()
            
            tasks_recoltees = Detail_recolteSerieMobile.objects.filter(
                recolte_serie=recolte,
                statut_recolte='Recolter'
            ).count()
            
            total_tasks = Detail_recolteSerieMobile.objects.filter(
                recolte_serie=recolte
            ).count()
            
            if tasks_en_attente > 0 or recolte.statut_recolte == 'En cours':
                recoltes_data.append({
                    'recolte_id': recolte.id,
                    'reference_commande': recolte.reference_commande,
                    'client': recolte.client,
                    'statut_recolte': recolte.statut_recolte,
                    'tasks_en_attente': tasks_en_attente,
                    'tasks_en_cours': tasks_en_cours,
                    'tasks_recoltees': tasks_recoltees,
                    'total_tasks': total_tasks,
                    'pourcentage_completion': round((tasks_recoltees / total_tasks * 100) if total_tasks > 0 else 0, 2)
                })
        
        return Response({
            'recoltes': recoltes_data,
            'total': len(recoltes_data)
        }, status=status.HTTP_200_OK)


class TachesRecolteSerieAPIView(APIView):
    """
    API pour lister les tâches de récolte série pour une récolte
    TOTALEMENT SÉPARÉ de CommandeMobile (préparation)
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, recolte_id):
        """
        Liste les tâches de récolte série pour une récolte série mobile
        """
        # Récupérer la récolte série
        recolte_serie = get_object_or_404(RecolteSerieMobile, id=recolte_id)
        
        # Récupérer les tâches de récolte
        taches = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie
        ).select_related('reference_article', 'list_commande').order_by('id')
        
        taches_data = []
        
        for tache in taches:
            taches_data.append({
                'tache_id': tache.id,
                'article_id': tache.reference_article.id,
                'reference_article': tache.reference_article.reference_article,
                'designation_article': tache.reference_article.designation_article,
                'quantite_a_recolter': tache.quantite_a_recolter,
                'quantite_recoltee': tache.quantite_recoltee or 0,
                'reste_a_recolter': tache.quantite_a_recolter - (tache.quantite_recoltee or 0),
                'statut_recolte': tache.statut_recolte,
                'n_lot': tache.n_lot,
                'a_n_lot': tache.n_lot is not None and tache.n_lot != '',
                'est_complete': tache.statut_recolte == 'Recolter'
            })
        
        return Response({
            'recolte_id': recolte_serie.id,
            'reference_commande': recolte_serie.reference_commande,
            'statut_recolte': recolte_serie.statut_recolte,
            'taches': taches_data,
            'total_taches': len(taches_data),
            'taches_recoltees': sum(1 for t in taches_data if t['est_complete']),
            'recolte_terminee': all(t['est_complete'] for t in taches_data)
        }, status=status.HTTP_200_OK)


class ScannerNumeroSerieAPIView(APIView):
    """
    API pour scanner un numéro de série pour une tâche de récolte
    Change le statut de RecolteSerieMobile de "En attente" à "En cours" après le premier scan
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, tache_id):
        """
        Scanner un numéro de série pour une tâche de récolte
        """
        tache = get_object_or_404(Detail_recolteSerieMobile, id=tache_id)
        user = request.user
        
        if tache.statut_recolte != 'En attente':
            return Response(
                {"error": "Cette tâche n'est plus en attente"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        numero_serie = request.data.get('numero_serie')
        if not numero_serie:
            return Response(
                {"error": "numero_serie est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        numero_serie = numero_serie.strip().upper()
        article = tache.reference_article
        commande_ref = tache.recolte_serie.reference_commande
        
        # Gestion des lots
        n_lot_commande = tache.n_lot
        n_lot_scanne = request.data.get('n_lot', '').strip() if request.data.get('n_lot') else None
        
        if n_lot_commande:
            if not n_lot_scanne:
                return Response(
                    {"error": "Numéro de lot requis", "n_lot_attendu": n_lot_commande},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if n_lot_scanne.upper() != n_lot_commande.upper():
                return Response(
                    {"error": "Numéro de lot incorrect", "n_lot_attendu": n_lot_commande},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Récupérer la commande pour vérifier l'unicité
        commande_obj = Commande.objects.get(n_commande=commande_ref)
        
        # Vérifier unicité sur la commande
        serie_existante = NumeroSerie.objects.filter(
            numero_serie=numero_serie,
            commande_preparee=commande_obj
        ).first()
        
        if serie_existante:
            return Response(
                {"error": "Numéro de série déjà scanné pour cette commande"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier quantité maximale
        if tache.quantite_recoltee >= tache.quantite_a_recolter:
            return Response(
                {"error": "Quantité maximale atteinte"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Créer le numéro de série
        serie = NumeroSerie.objects.create(
            numero_serie=numero_serie,
            reference_article=article,
            commande_preparee=commande_obj,
            list_commande=tache.list_commande,
            detail_recolte_serie_mobile=tache,
            n_lot=n_lot_commande,
            user_creation=user
        )
        
        # Mettre à jour la tâche
        tache.quantite_recoltee = (tache.quantite_recoltee or 0) + 1
        tache.save(update_fields=['quantite_recoltee'])
        
        # ✅ CHANGEMENT STATUT : Passer RecolteSerieMobile de "En attente" à "En cours" après premier scan
        recolte_serie = tache.recolte_serie
        if recolte_serie.statut_recolte == 'En attente':
            recolte_serie.statut_recolte = 'En cours'
            recolte_serie.date_statut_en_cours = timezone.now()
            recolte_serie.save(update_fields=['statut_recolte', 'date_statut_en_cours'])
        
        reste_a_recolter = tache.quantite_a_recolter - tache.quantite_recoltee
        est_complete = reste_a_recolter == 0
        
        return Response({
            "message": "Numéro de série scanné avec succès",
            "numero_serie": numero_serie,
            "quantite_recoltee": tache.quantite_recoltee,
            "quantite_a_recolter": tache.quantite_a_recolter,
            "reste_a_recolter": reste_a_recolter,
            "est_complete": est_complete,
            "compte_rebours": f"{tache.quantite_recoltee}/{tache.quantite_a_recolter}",
            "statut_recolte": recolte_serie.statut_recolte
        }, status=status.HTTP_200_OK)


class ValiderRecolteTacheAPIView(APIView):
    """
    API pour valider la récolte d'une tâche
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, tache_id):
        """
        Valide la récolte d'une tâche (vérifie que tous les séries sont collectés)
        """
        tache = get_object_or_404(Detail_recolteSerieMobile, id=tache_id)
        
        if tache.statut_recolte != 'En attente':
            return Response(
                {"error": "Cette tâche n'est plus en attente"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tache.quantite_recoltee < tache.quantite_a_recolter:
            return Response(
                {
                    "error": "Récolte incomplète",
                    "message": f"Il manque {tache.quantite_a_recolter - tache.quantite_recoltee} numéro(s) de série. "
                               f"Progression : {tache.quantite_recoltee}/{tache.quantite_a_recolter}",
                    "quantite_recoltee": tache.quantite_recoltee,
                    "quantite_a_recolter": tache.quantite_a_recolter,
                    "reste_a_recolter": tache.quantite_a_recolter - tache.quantite_recoltee
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mettre à jour le statut
        tache.statut_recolte = 'Recolter'
        tache.date_statut_recolter = timezone.now()
        tache.save(update_fields=['statut_recolte', 'date_statut_recolter'])
        
        # Synchroniser le statut de RecolteSerieMobile si toutes les tâches sont terminées
        recolte_serie = tache.recolte_serie
        all_tasks_done = not Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            statut_recolte='En attente'
        ).exists()
        
        if all_tasks_done:
            recolte_serie.statut_recolte = 'Cloturer'
            recolte_serie.date_statut_cloturer = timezone.now()
            recolte_serie.save(update_fields=['statut_recolte', 'date_statut_cloturer'])
        
        return Response({
            "message": "Récolte de la tâche validée avec succès",
            "tache_id": tache.id,
            "article": tache.reference_article.reference_article,
            "quantite_recoltee": tache.quantite_recoltee,
            "quantite_a_recolter": tache.quantite_a_recolter
        }, status=status.HTTP_200_OK)


class ListeSeriesTacheAPIView(APIView):
    """
    API pour lister les numéros de série récoltés pour une tâche
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, tache_id):
        """
        Liste les numéros de série récoltés pour une tâche de récolte
        """
        tache = get_object_or_404(Detail_recolteSerieMobile, id=tache_id)
        
        series = NumeroSerie.objects.filter(
            detail_recolte_serie_mobile=tache
        ).order_by('date_creation')
        
        series_data = [{
            "numero_serie": s.numero_serie,
            "n_lot": s.n_lot,
            "date_recolte": s.date_creation.isoformat() if s.date_creation else None,
            "user_recolte": s.user_creation.username if s.user_creation else None
        } for s in series]
        
        return Response({
            "tache_id": tache.id,
            "article_id": tache.reference_article.id,
            "reference_article": tache.reference_article.reference_article,
            "quantite_a_recolter": tache.quantite_a_recolter or 0,
            "series_recoltes": len(series_data),
            "series": series_data
        }, status=status.HTTP_200_OK)


class SupprimerNumeroSerieAPIView(APIView):
    """
    API pour supprimer un numéro de série récolté (correction erreur)
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def delete(self, request, tache_id, numero_serie):
        """
        Supprime un numéro de série récolté pour une tâche
        """
        tache = get_object_or_404(Detail_recolteSerieMobile, id=tache_id)
        
        if tache.statut_recolte != 'En attente':
            return Response(
                {"error": "Impossible de supprimer un numéro de série d'une tâche déjà validée"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer et supprimer le numéro de série
        serie = get_object_or_404(
            NumeroSerie,
            detail_recolte_serie_mobile=tache,
            numero_serie=numero_serie.upper()
        )
        
        serie.delete()
        
        # Mettre à jour la quantité récoltée
        tache.quantite_recoltee = max(0, (tache.quantite_recoltee or 0) - 1)
        tache.save(update_fields=['quantite_recoltee'])
        
        return Response({
            "message": "Numéro de série supprimé avec succès",
            "numero_serie": numero_serie,
            "quantite_recoltee": tache.quantite_recoltee,
            "quantite_a_recolter": tache.quantite_a_recolter
        }, status=status.HTTP_200_OK)


# ==================== APIs RÉCEPTION MOBILE (SÉPARÉES DU RANGEMENT) ====================

class ReceptionsMobileReceptionListAPIView(APIView):
    """
    Endpoint 1 : Lister les réceptions disponibles pour réception mobile
    GET /mobile/reception-mobile/receptions/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request):
        receptions = ReceptionMobileReception.objects.filter(
            statut_reception_mobile='En cours'
        ).exclude(statut_reception_mobile='Cloturer')
        
        if not receptions.exists():
            return Response(
                {"message": "Aucune réception disponible."},
                status=status.HTTP_204_NO_CONTENT
            )
        
        serializer = ReceptionMobileReceptionSerializer(receptions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class LancerReceptionMobileAPIView(APIView):
    """
    Endpoint 2 : Lancer une réception sur PDA
    POST /mobile/reception-mobile/lancer/{id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        reception = ReceptionMobileReception.objects.filter(id=id).first()
        if not reception:
            return Response(
                {"error": "Réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if reception.statut_reception_mobile == "Cloturer":
            return Response(
                {"error": "Impossible de lancer une réception déjà clôturée"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if reception.statut_reception_mobile == "En cours":
            return Response(
                {"message": "La réception est déjà lancée", "statut": "En cours"},
                status=status.HTTP_200_OK
            )
        
        if reception.statut_reception_mobile == "En attente" and not reception.date_statut_en_attente:
            reception.date_statut_en_attente = timezone.now()
        reception.statut_reception_mobile = "En cours"
        reception.date_statut_en_cours = timezone.now()
        reception.save()
        
        serializer = ReceptionMobileReceptionSerializer(reception)
        return Response(
            {
                "message": "Réception lancée avec succès",
                "reception": serializer.data
            },
            status=status.HTTP_200_OK
        )


class ArticlesReceptionMobileListAPIView(APIView):
    """
    Endpoint 3 : Lister les articles à réceptionner pour une réception
    GET /mobile/reception-mobile/articles/{reception_id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, reception_id):
        reception = ReceptionMobileReception.objects.filter(id=reception_id).first()
        if not reception:
            return Response(
                {"error": "Réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if reception.statut_reception_mobile not in ['En cours']:
            return Response(
                {
                    "error": "La réception doit être lancée avant de consulter les articles",
                    "statut_actuel": reception.statut_reception_mobile
                },
                status=status.HTTP_403_FORBIDDEN
            )
        
        lignes = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=reception
        ).select_related('reference_article')
        
        serializer = ReceptionPdaMobileReceptionSerializer(lignes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


def sync_list_product_from_mobile_reception(ligne):
    """
    Synchronise ListProduct avec ReceptionPdaMobileReception.
    Met à jour quantite_recue et ecart_product dans ListProduct.
    """
    if ligne.list_product:
        list_product = ligne.list_product
        list_product.quantite_recue = ligne.quantite_recue
        if list_product.quantite_prevue is not None:
            list_product.ecart_product = ligne.quantite_recue - list_product.quantite_prevue
        else:
            list_product.ecart_product = ligne.quantite_recue
        list_product.save(update_fields=['quantite_recue', 'ecart_product'])
        logger.info(
            f"[SYNC] ListProduct {list_product.id} synchronisé avec ReceptionPdaMobileReception {ligne.id}: "
            f"quantite_recue={ligne.quantite_recue}, ecart_product={list_product.ecart_product}"
        )


class EnregistrerTransactionReceptionMobileAPIView(APIView):
    """
    Endpoint 4 : Enregistrer une transaction de réception
    POST /mobile/reception-mobile/enregistrer/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request):
        reception_id = request.data.get('reception_id')
        reference_article = request.data.get('reference_article')
        quantite = request.data.get('quantite')
        statut_qualite = request.data.get('statut_qualite')
        n_lot = request.data.get('n_lot')
        observation = request.data.get('observation')
        
        # Vérifications initiales
        if not reception_id or not reference_article or not quantite or not statut_qualite:
            return Response(
                {"error": "Paramètres invalides. reception_id, reference_article, quantite et statut_qualite sont requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if quantite <= 0:
            return Response(
                {"error": "La quantité doit être supérieure à 0"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if statut_qualite not in ['Conforme', 'Non Conforme']:
            return Response(
                {"error": "Statut qualité invalide. Doit être 'Conforme' ou 'Non Conforme'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que la réception existe et est en cours
        reception = ReceptionMobileReception.objects.filter(id=reception_id).first()
        if not reception:
            return Response(
                {"error": "Réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if reception.statut_reception_mobile != 'En cours':
            return Response(
                {"error": "La réception doit être en cours pour enregistrer des transactions"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Rechercher l'article
        article = Article.objects.filter(reference_article=reference_article).first()
        if not article:
            article = Article.objects.filter(cod_bar1=reference_article).first()
        
        if not article:
            return Response(
                {"error": "Article introuvable dans le catalogue"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Rechercher ou créer la ligne ReceptionPdaMobileReception
        ligne = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=reception,
            reference_article=article
        ).first()
        
        if not ligne:
            # Article non prévu - créer nouvelle ligne
            n_lot_requis = article.tracabilite in ['LOT', 'LOT_DLC'] if hasattr(article, 'tracabilite') else False
            
            ligne = ReceptionPdaMobileReception.objects.create(
                reception_mobile=reception,
                reference_article=article,
                statut_article='Ajoute',
                quantite_prevue=0,
                n_lot_requis=n_lot_requis
            )
        
        # Validation n_lot
        if ligne.n_lot_requis:
            if not n_lot:
                return Response(
                    {"error": "Numéro de lot requis pour cet article"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        elif ligne.list_product and ligne.list_product.n_lot:
            if not n_lot:
                return Response(
                    {"error": "Numéro de lot requis pour cet article"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if n_lot != ligne.list_product.n_lot:
                return Response(
                    {
                        "error": "Numéro de lot invalide. Attendu: {n_lot_attendu}, Reçu: {n_lot_recu}".format(
                            n_lot_attendu=ligne.list_product.n_lot,
                            n_lot_recu=n_lot
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            ligne.n_lot_verifie = True
        
        # Créer la transaction
        transaction_obj = ReceptionTransactionMobile.objects.create(
            reception_pda_mobile_reception=ligne,
            reference_article=article,
            quantite=quantite,
            statut_qualite=statut_qualite,
            statut_article=ligne.statut_article,
            n_lot=n_lot,
            user_pda=request.user,
            observation=observation
        )
        
        # Recalculer les quantités
        transactions = ReceptionTransactionMobile.objects.filter(
            reception_pda_mobile_reception=ligne
        )
        ligne.quantite_recue = sum(t.quantite for t in transactions)
        ligne.quantite_conforme = sum(
            t.quantite for t in transactions if t.statut_qualite == 'Conforme'
        )
        ligne.quantite_non_conforme = sum(
            t.quantite for t in transactions if t.statut_qualite == 'Non Conforme'
        )
        
        # Mettre à jour le statut de la ligne
        if ligne.statut_reception_mobile == 'En attente':
            ligne.statut_reception_mobile = 'En cours'
            ligne.date_statut_en_cours = timezone.now()
        
        ligne.save()
        
        # Synchroniser avec ListProduct (mise à jour quantite_recue et ecart_product)
        sync_list_product_from_mobile_reception(ligne)
        
        # Retourner la réponse
        transaction_serializer = ReceptionTransactionMobileSerializer(transaction_obj)
        ligne_serializer = ReceptionPdaMobileReceptionSerializer(ligne)
        
        return Response(
            {
                "message": "Transaction enregistrée avec succès",
                "transaction": transaction_serializer.data,
                "ligne_mise_a_jour": ligne_serializer.data
            },
            status=status.HTTP_200_OK
        )


class TransactionsReceptionMobileListAPIView(APIView):
    """
    Endpoint 5 : Obtenir l'historique des transactions pour une ligne
    GET /mobile/reception-mobile/transactions/{ligne_id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, ligne_id):
        ligne = ReceptionPdaMobileReception.objects.filter(id=ligne_id).first()
        if not ligne:
            return Response(
                {"error": "Ligne de réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        transactions = ReceptionTransactionMobile.objects.filter(
            reception_pda_mobile_reception=ligne
        ).order_by('-date_transaction')
        
        serializer = ReceptionTransactionMobileSerializer(transactions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CloturerLigneReceptionMobileAPIView(APIView):
    """
    Endpoint 6 : Clôturer une ligne de réception
    POST /mobile/reception-mobile/cloturer_ligne/{ligne_id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, ligne_id):
        ligne = ReceptionPdaMobileReception.objects.filter(id=ligne_id).first()
        if not ligne:
            return Response(
                {"error": "Ligne de réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        ligne.statut_reception_mobile = 'Receptionner'
        ligne.date_statut_receptionner = timezone.now()
        ligne.save()
        
        # Synchroniser avec ListProduct (mise à jour quantite_recue et ecart_product)
        sync_list_product_from_mobile_reception(ligne)
        
        # Vérifier si toutes les lignes sont réceptionnées
        reception = ligne.reception_mobile
        lignes_restantes = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=reception,
            statut_reception_mobile__in=['En attente', 'En cours']
        ).exists()
        
        if not lignes_restantes:
            reception.statut_reception_mobile = 'Cloturer'
            reception.date_statut_cloturer = timezone.now()
            reception.save()
        
        serializer = ReceptionPdaMobileReceptionSerializer(ligne)
        return Response(
            {
                "message": "Ligne clôturée avec succès",
                "ligne": serializer.data
            },
            status=status.HTTP_200_OK
        )


class CloturerReceptionMobileAPIView(APIView):
    """
    Endpoint 7 : Clôturer une réception complète
    POST /mobile/reception-mobile/cloturer/{reception_id}/
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, reception_id):
        reception = ReceptionMobileReception.objects.filter(id=reception_id).first()
        if not reception:
            return Response(
                {"error": "Réception introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if reception.statut_reception_mobile == 'Cloturer':
            return Response(
                {"message": "La réception est déjà clôturée"},
                status=status.HTTP_200_OK
            )
        
        reception.statut_reception_mobile = 'Cloturer'
        reception.date_statut_cloturer = timezone.now()
        reception.save()
        
        serializer = ReceptionMobileReceptionSerializer(reception)
        return Response(
            {
                "message": "Réception clôturée avec succès",
                "reception": serializer.data
            },
            status=status.HTTP_200_OK
        )


class StockConsultationAPIView(APIView):
    """
    API Consultation Stock Mobile - Inspiré SAP EWM
    Permet de consulter le stock réel et exploitable après scan (Article, LPN, Lot)
    
    POST /mobile/stock/consultation/
    {
        "scan_value": "T0156-0522",  // Code article, LPN ou n° lot
        "scan_type": "AUTO"           // AUTO, ARTICLE, LPN, LOT
    }
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        """
        Consultation stock après scan
        """
        scan_value = request.data.get('scan_value')
        scan_type = request.data.get('scan_type', 'AUTO')
        
        if not scan_value:
            return Response(
                {"error": "scan_value est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from .services.stock_consultation_service import (
                StockConsultationService,
                StockConsultationError,
                ArticleNonTrouve,
                LPNNonTrouve,
                LotNonTrouve
            )
            
            result = StockConsultationService.consulter_stock(
                scan_value=scan_value,
                scan_type=scan_type,
                user=request.user
            )
            
            return Response(result, status=status.HTTP_200_OK)
        
        except ArticleNonTrouve as e:
            return Response(
                {"error": "ARTICLE_NON_TROUVE", "message": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        
        except LPNNonTrouve as e:
            return Response(
                {"error": "LPN_NON_TROUVE", "message": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        
        except LotNonTrouve as e:
            return Response(
                {"error": "LOT_NON_TROUVE", "message": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        
        except StockConsultationError as e:
            return Response(
                {"error": "ERREUR_CONSULTATION", "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        except Exception as e:
            logger.error(f"Erreur consultation stock: {str(e)}", exc_info=True)
            return Response(
                {"error": "ERREUR_INTERNE", "message": "Une erreur inattendue s'est produite"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )