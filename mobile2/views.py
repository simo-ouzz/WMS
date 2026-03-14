from django.shortcuts import get_object_or_404
from rest_framework import generics
from .serializers import CommandesMobileSerializer, DetailCommandeSerializer, ReceptionPdaMobileSerializer,ReceptionMobileSerializer, TransfertMobileSerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from .permissions import MobileUserPermission
from .models import  CommandeMobile, Detail_commandeMobile, ReceptionMobile, ReceptionPdaMobile, TransfertMobile
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from master.models import Article,Emplacement
from master.models import Parametrage, Stock
from django.contrib.auth.models import User
from django.db import transaction
from rangement.models import Rangement
from django.db.models import Sum, Q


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
        emp = Emplacement.objects.filter(reference_emplacement=ref_emp).first()
        if not emp:
            return Response({"error": "Emplacement introuvable"}, status=status.HTTP_404_NOT_FOUND)
        # lier côté PDA et côté WMS (Rangement) si possible
        tache.reference_emplacement = emp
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
                rangement.save(update_fields=[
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
                    date_rangement_pda=timezone.now()
                )
        except Exception as e:
            pass
        return Response({"message": "Emplacement affecté"}, status=status.HTTP_200_OK)


class RangementSetSsccAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        tache_id = request.data.get('tache_id')
        sscc = request.data.get('sscc')
        if not tache_id or not sscc:
            return Response({"error": "tache_id et sscc requis"}, status=status.HTTP_400_BAD_REQUEST)
        tache = ReceptionPdaMobile.objects.filter(id=tache_id).first()
        if not tache:
            return Response({"error": "Tâche introuvable"}, status=status.HTTP_404_NOT_FOUND)
        tache.sscc = sscc
        # si pas encore en attente, le passer en attente pour mass ops
        if (tache.statut_rangement_pda or 'Creer') == 'Creer':
            tache.statut_rangement_pda = 'En attente'
            tache.date_statut_en_attente = timezone.now()
        tache.save()
        return Response({"message": "SSCC affecté"}, status=status.HTTP_200_OK)


class RangementAffecterMasseAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        reception_id = request.data.get('reception_id')
        ref_emp = request.data.get('reference_emplacement')
        sscc = request.data.get('sscc')
        tache_ids = request.data.get('tache_ids')  # liste optionnelle

        if not reception_id or not ref_emp:
            return Response({"error": "reception_id et reference_emplacement requis"}, status=status.HTTP_400_BAD_REQUEST)

        rec = ReceptionMobile.objects.filter(id=reception_id).first()
        if not rec:
            return Response({"error": "Réception mobile introuvable"}, status=status.HTTP_404_NOT_FOUND)
        emp = Emplacement.objects.filter(reference_emplacement=ref_emp).first()
        if not emp:
            return Response({"error": "Emplacement introuvable"}, status=status.HTTP_404_NOT_FOUND)

        qs = ReceptionPdaMobile.objects.filter(reception=rec)
        if sscc:
            qs = qs.filter(sscc=sscc)
        if tache_ids:
            try:
                ids = list(map(int, tache_ids)) if isinstance(tache_ids, list) else list(map(int, str(tache_ids).split(',')))
                qs = qs.filter(id__in=ids)
            except Exception:
                return Response({"error": "tache_ids invalide"}, status=status.HTTP_400_BAD_REQUEST)

        updated = 0
        for tache in qs:
            tache.reference_emplacement = emp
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
                    rangement.save(update_fields=['statut_rangement', 'source_rangement', 'user_pda', 'date_rangement_pda'])
                else:
                    Rangement.objects.create(
                        reference_reception=tache.reception.reference_reception,
                        reference_article=tache.reference_article,
                        reference_emplacement=emp,
                        quantite_ranger=tache.quantite_ranger,
                        statut_rangement='Ranger',
                        source_rangement='pda',
                        user_pda=request.user,
                        date_rangement_pda=timezone.now()
                    )
            except Exception:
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
        user = get_object_or_404(User, id=user_id)
        reception_pda.user_pda = user
        reception_pda.statut_rangement_pda = 'RANGER'
        reception_pda.date_statut_ranger = timezone.now()
        reception_pda.save()
        reception = reception_pda.reception
        if reception:
            if reception.statut_reception_pda == 'Creer':
                reception.statut_reception_pda = 'En cours'
                reception.date_statut_en_cours = timezone.now()
            all_pda_ranger = not ReceptionPdaMobile.objects.filter(reception=reception).exclude(statut_rangement_pda='RANGER').exists()
            
            if all_pda_ranger:
                reception.statut_reception_pda = 'Cloturer'
                reception.date_statut_cloturer = timezone.now()
            reception.save()
        return Response({"message": "succès"}, status=status.HTTP_200_OK)


class ClotureToDetailCommandeAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request, id):
        cmmd_pda_id = id
        print(request.data)
        qte = request.data
        user_id = request.user.id
        if not cmmd_pda_id or not user_id:
            return Response({"error": "reception_pda_id or user_id are required"}, status=status.HTTP_400_BAD_REQUEST)
        detail_commande = get_object_or_404(Detail_commandeMobile, id=cmmd_pda_id)
        user = get_object_or_404(User, id=user_id)
        detail_commande.user_pda = user
        detail_commande.statut_detail_commande = 'Cloturer'
        detail_commande.quantite_preparer=qte
        detail_commande.date_statut_cloturer = timezone.now()
        detail_commande.save()
        commande = detail_commande.commande
        if commande:
            if commande.statut_commande == 'Creer':
                commande.statut_commande = 'En cours'
                commande.date_statut_en_cours = timezone.now()
            all_pda_preparer = not Detail_commandeMobile.objects.filter(commande=commande).exclude(statut_detail_commande='Cloturer').exists()
            if all_pda_preparer:
                commande.statut_commande = 'Cloturer'
                commande.date_statut_cloturer = timezone.now()
            commande.save()
        return Response({"message": "succès"}, status=status.HTTP_200_OK)


class TransfertListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]

    def get(self, request):
        transfert = TransfertMobile.objects.filter(statut_transfert="En cours")
        print(transfert)
        if not transfert.exists():
            return Response(
                {"message": "Aucune transfert disponible."},
                status=status.HTTP_204_NO_CONTENT,
            )
        serializer = TransfertMobileSerializer(transfert, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    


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
    def creer_transfert(self, article, emplacement,qte):
        TransfertMobile.objects.create(
            reference_article=article,
            quantite_transferer= qte,
            ancien_reference_emplacement=emplacement,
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
        """Clôture un transfert en mettant à jour ses informations."""
        print(f"📝 Mise à jour du transfert {transfert.id} vers l'emplacement {emplacement}")
        now = timezone.now()
        
        print("Anciennes valeurs:")
        print(f"- Statut: {transfert.statut_transfert}")
        print(f"- Emplacement: {transfert.nouveau_reference_emplacement}")
        
        transfert.nouveau_reference_emplacement = emplacement
        transfert.date_fin_transfert = now
        transfert.statut_transfert = 'Transférer'
        transfert.date_statut_cloturer = now
        transfert.save()
        
        print("Nouvelles valeurs:")
        print(f"- Statut: {transfert.statut_transfert}")
        print(f"- Emplacement: {transfert.nouveau_reference_emplacement}")
        print(f"- Date de fin: {transfert.date_fin_transfert}")


        


class AnnulerTransfertAPIView(APIView):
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

        transfert.statut_transfert = "Annuler"
        transfert.date_statut_annuler = timezone.now()
        transfert.save()

        return Response(
            {"message": "Transfert annulé avec succès"}, status=status.HTTP_200_OK
        )
