from django.shortcuts import redirect
  
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Rangement
from django.views.generic import ListView,DetailView
from django_serverside_datatable.views import ServerSideDatatableView
from master.models import Emplacement,Stock
from reception.models import Reception
from django.db.models import Sum, Q
from master.models import MouvementStock
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from mobile.models import ReceptionMobile, ReceptionPdaMobile
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


# Create your views here.

# Rangement


class RangementView(LoginRequiredMixin,ListView,ServerSideDatatableView):
    template_name = 'components/rangement/rangement-index.html'
    model = Rangement

    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Liste de Rangement"
        context['pageview'] = "Rangement" 
        return context


class Transfer_list(ServerSideDatatableView):
    queryset = Rangement.objects.filter(statut_rangement = 'Transfer')
    columns = ['reference_article__reference_article','reference_article__designation_article','reference_article__famille_article__nom_famille','quantite_ranger','reference_article__emplacement_preferer__reference_emplacement','emplacement_precedent','reference_emplacement__reference_emplacement']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        reference = self.request.GET.get('reference')
        if reference:
            queryset = queryset.filter(reference_article__reference_article__icontains=reference)
        
        designation = self.request.GET.get('designation')
        if designation:
            queryset = queryset.filter(reference_article__designation_article__icontains=designation)
        
        famille = self.request.GET.get('famille')
        if famille:
            queryset = queryset.filter(reference_article__famille_article__nom_famille__icontains=famille)
        
        quantite_min = self.request.GET.get('quantite_min')
        if quantite_min:
            queryset = queryset.filter(quantite_ranger__gte=quantite_min)
        
        quantite_max = self.request.GET.get('quantite_max')
        if quantite_max:
            queryset = queryset.filter(quantite_ranger__lte=quantite_max)
        
        emplacement_prefere = self.request.GET.get('emplacement_prefere')
        if emplacement_prefere:
            queryset = queryset.filter(reference_article__emplacement_preferer__reference_emplacement__icontains=emplacement_prefere)
        
        emplacement_precedent = self.request.GET.get('emplacement_precedent')
        if emplacement_precedent:
            queryset = queryset.filter(emplacement_precedent__icontains=emplacement_precedent)
        
        emplacement_final = self.request.GET.get('emplacement_final')
        if emplacement_final:
            queryset = queryset.filter(reference_emplacement__reference_emplacement__icontains=emplacement_final)
        
        return queryset
    
def emplacement_upload(request):
    if request.method == 'POST':
        obj = Rangement.objects.get(id=request.POST.get('instance'))
        emp =Emplacement.objects.get(reference_emplacement=request.POST.get('ref_ar'))
        obj.reference_emplacement = emp
        print(obj.reference_emplacement)
        obj.statut_rangement = 'Rangement'
        obj.save()
        
        return redirect('rangement')

def emplacement_upload2(request):
    if request.method == 'POST':
        obj = Rangement.objects.get(id=request.POST.get('instance'))
        emp =Emplacement.objects.get(reference_emplacement=request.POST.get('ref_emp'))
        print(emp)
        reception=Reception.objects.get(id=obj.reference_reception.id)
        obj.reference_emplacement = emp
        obj.statut_rangement = 'Rangement'
        obj.save()
        
        return redirect('rangement_detail',reception.id)


    
def valider_rangement(request,id):
    obj = Rangement.objects.get(id=id)
    if obj.statut_rangement == 'Rangement' :
        if Stock.objects.filter(reference_article=obj.reference_detail_reception.reference_article, reference_emplacement= obj.reference_emplacement).exists():
            stock = Stock.objects.get(reference_article=obj.reference_detail_reception.reference_article, reference_emplacement= obj.reference_emplacement)
            stock.quantiter_dispo = stock.quantiter_dispo + obj.quantite_ranger
            stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
            # Copier le LPN si présent
            if hasattr(obj, 'lpn') and obj.lpn:
                stock.lpn = obj.lpn
            stock.save()
        else :
            stock = Stock.objects.create(observation='new rangement')
            stock.reference_article = obj.reference_detail_reception.reference_article
            stock.quantiter_dispo = obj.quantite_ranger
            stock.reference_emplacement = obj.reference_emplacement
            stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
            # Copier le LPN si présent
            if hasattr(obj, 'lpn') and obj.lpn:
                stock.lpn = obj.lpn
            stock.save()

        obj.statut_rangement = 'Ranger'
        obj.reference_stock = stock
        obj.save()
        
        # Ajouter un MouvementStock lors du rangement validé
        MouvementStock.objects.create(
            article=stock.reference_article,
            reference_article=stock.reference_article.reference_article if stock.reference_article else '',
            designation_article=stock.reference_article.designation_article if hasattr(stock.reference_article, 'designation_article') else '',
            famille_article=str(stock.reference_article.famille_article) if hasattr(stock.reference_article, 'famille_article') else '',
            rotation_type=getattr(stock.reference_article, 'rotation_type', ''),
            unite_mesure=getattr(stock.reference_article, 'unite_mesure', ''),
            tracabilite=getattr(stock.reference_article, 'tracabilite', ''),
            controle_lot_par_prevu=getattr(stock.reference_article, 'controle_lot_par_prevu', ''),
            dlc_type=getattr(stock.reference_article, 'dlc_type', ''),
            duree_vie_jours=getattr(stock.reference_article, 'duree_vie_jours', None),
            n_lot=getattr(stock, 'n_lot', '') or '',
            dlc=getattr(stock, 'dlc', None),
            type_mouvement='ENTREE',
            quantite=obj.quantite_ranger,
            emplacement_code=str(stock.reference_emplacement) if stock.reference_emplacement else '',
            reference_reception=obj.reference_reception if hasattr(obj, 'reference_reception') and obj.reference_reception else None,
            lpn=obj.lpn if hasattr(obj, 'lpn') and obj.lpn else None,
            user=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
        )
        
    return redirect('rangement')  

def valider_rangement2(request,id):
    obj = Rangement.objects.get(id=id)
    if obj.statut_rangement == 'Rangement' :    
        if Stock.objects.filter(
            reference_article=obj.reference_detail_reception.reference_article,
            reference_emplacement=obj.reference_emplacement,
            n_lot=getattr(obj.reference_detail_reception, 'n_lot', None),
            dlc=getattr(obj.reference_detail_reception, 'dlc_article', None)
        ).exists():
            stock = Stock.objects.get(
                reference_article=obj.reference_detail_reception.reference_article,
                reference_emplacement=obj.reference_emplacement,
                n_lot=getattr(obj.reference_detail_reception, 'n_lot', None),
                dlc=getattr(obj.reference_detail_reception, 'dlc_article', None)
            )
            stock.quantiter_dispo = stock.quantiter_dispo + obj.quantite_ranger
            stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
            # Copier le LPN si présent
            if hasattr(obj, 'lpn') and obj.lpn:
                stock.lpn = obj.lpn
            stock.save()
        else :
            stock = Stock.objects.create(observation='new rangement')
            stock.reference_article = obj.reference_detail_reception.reference_article
            stock.quantiter_dispo = obj.quantite_ranger
            stock.reference_emplacement = obj.reference_emplacement
            stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
            try:
                stock.n_lot = obj.reference_detail_reception.n_lot
            except Exception:
                stock.n_lot = None

            try:
                stock.dlc = obj.reference_detail_reception.dlc_article
            except Exception:
                stock.dlc = None
            # Copier le LPN si présent
            if hasattr(obj, 'lpn') and obj.lpn:
                stock.lpn = obj.lpn
            stock.save()
        

        obj.reference_stock = stock
        obj.statut_rangement = 'Ranger'
        obj.save()
            # Ajouter un MouvementStock lors du rangement validé


        # On ne crée le mouvement que si le stock vient d'être créé ou modifié (toujours ici)
        MouvementStock.objects.create(
            article=stock.reference_article,
            reference_article=stock.reference_article.reference_article if stock.reference_article else '',
            designation_article=stock.reference_article.designation_article if hasattr(stock.reference_article, 'designation_article') else '',
            famille_article=str(stock.reference_article.famille_article) if hasattr(stock.reference_article, 'famille_article') else '',
            rotation_type=getattr(stock.reference_article, 'rotation_type', ''),
            unite_mesure=getattr(stock.reference_article, 'unite_mesure', ''),
            tracabilite=getattr(stock.reference_article, 'tracabilite', ''),
            controle_lot_par_prevu=getattr(stock.reference_article, 'controle_lot_par_prevu', ''),
            dlc_type=getattr(stock.reference_article, 'dlc_type', ''),
            duree_vie_jours=getattr(stock.reference_article, 'duree_vie_jours', None),
            n_lot=getattr(stock, 'n_lot', '') or '',
            dlc=getattr(stock, 'dlc', None),
            type_mouvement='ENTREE',
            quantite=obj.quantite_ranger,
            emplacement_code=str(stock.reference_emplacement) if stock.reference_emplacement else '',
            reference_reception=obj.reference_reception if hasattr(obj, 'reference_reception') and obj.reference_reception else None,
            lpn=obj.lpn if hasattr(obj, 'lpn') and obj.lpn else None,
            user=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
        )
        # Synchroniser la tâche PDA éventuelle et tenter une clôture si tout est rangé
        _sync_pda_task_and_maybe_close(obj)
        
    return redirect('rangement_detail',obj.reference_reception.id)     

def valider_rangement_reception(request,id):
    rang = Rangement.objects.get(id=id)
    objs = Rangement.objects.filter(reference_reception=rang.reference_reception) 
    for obj in objs :
        if obj.statut_rangement == 'Rangement' :
            if Stock.objects.filter(reference_article=obj.reference_detail_reception.reference_article, reference_emplacement= obj.reference_emplacement).exists():
                stock = Stock.objects.get(reference_article=obj.reference_detail_reception.reference_article, reference_emplacement= obj.reference_emplacement)
                stock.quantiter_dispo = stock.quantiter_dispo + obj.quantite_ranger
                stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
                # Copier le LPN si présent
                if hasattr(obj, 'lpn') and obj.lpn:
                    stock.lpn = obj.lpn
                stock.save()
            else :
                stock = Stock.objects.create(observation='new rangement')
                stock.reference_article = obj.reference_detail_reception.reference_article
                stock.quantiter_dispo = obj.quantite_ranger
                stock.reference_emplacement = obj.reference_emplacement
                stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
                # Copier le LPN si présent
                if hasattr(obj, 'lpn') and obj.lpn:
                    stock.lpn = obj.lpn
                stock.save()
            obj.reference_stock = stock
            obj.statut_rangement = 'Ranger'
            obj.save()

            # Ajouter un MouvementStock pour chaque rangement validé
            MouvementStock.objects.create(
                article=stock.reference_article,
                reference_article=stock.reference_article.reference_article if stock.reference_article else '',
                designation_article=stock.reference_article.designation_article if hasattr(stock.reference_article, 'designation_article') else '',
                famille_article=str(stock.reference_article.famille_article) if hasattr(stock.reference_article, 'famille_article') else '',
                rotation_type=getattr(stock.reference_article, 'rotation_type', ''),
                unite_mesure=getattr(stock.reference_article, 'unite_mesure', ''),
                tracabilite=getattr(stock.reference_article, 'tracabilite', ''),
                controle_lot_par_prevu=getattr(stock.reference_article, 'controle_lot_par_prevu', ''),
                dlc_type=getattr(stock.reference_article, 'dlc_type', ''),
                duree_vie_jours=getattr(stock.reference_article, 'duree_vie_jours', None),
                n_lot=getattr(stock, 'n_lot', '') or '',
                dlc=getattr(stock, 'dlc', None),
                type_mouvement='ENTREE',
                quantite=obj.quantite_ranger,
                emplacement_code=str(stock.reference_emplacement) if stock.reference_emplacement else '',
                reference_reception=obj.reference_reception if hasattr(obj, 'reference_reception') and obj.reference_reception else None,
                lpn=obj.lpn if hasattr(obj, 'lpn') and obj.lpn else None,
                user=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
            )
        
    # Synchroniser la tâche PDA éventuelle et tenter une clôture si tout est rangé
    _sync_pda_task_and_maybe_close(rang)
    return redirect('rangement') 

def valider_rangement_reception2(request,id):
    objs = Rangement.objects.filter(reference_reception=id) 
    for obj in objs :
        
        if obj.statut_rangement == 'Rangement' :
            if Stock.objects.filter(
                reference_article=obj.reference_detail_reception.reference_article,
                reference_emplacement=obj.reference_emplacement,
                n_lot=getattr(obj.reference_detail_reception, 'n_lot', None),
                dlc=getattr(obj.reference_detail_reception, 'dlc_article', None)
            ).exists():
                stock = Stock.objects.get(
                    reference_article=obj.reference_detail_reception.reference_article,
                    reference_emplacement=obj.reference_emplacement,
                    n_lot=getattr(obj.reference_detail_reception, 'n_lot', None),
                    dlc=getattr(obj.reference_detail_reception, 'dlc_article', None)
                )
                stock.quantiter_dispo = stock.quantiter_dispo + obj.quantite_ranger
                stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
                # Copier le LPN si présent
                if hasattr(obj, 'lpn') and obj.lpn:
                    stock.lpn = obj.lpn
                stock.save()
            else :
                stock = Stock.objects.create(observation='new rangement')
                stock.reference_article = obj.reference_detail_reception.reference_article
                stock.quantiter_dispo = obj.quantite_ranger
                stock.reference_emplacement = obj.reference_emplacement
                stock.observation = 'rangement de : '+ str(obj.quantite_ranger) + '(reception : '+ str(obj.reference_reception) + ' , rangement Id : ' + str(obj.id) +')'
                try:
                    stock.n_lot = obj.reference_detail_reception.n_lot
                except Exception:
                    stock.n_lot = None
                try:
                    stock.dlc = obj.reference_detail_reception.dlc_article
                except Exception:
                    stock.dlc = None
                # Copier le LPN si présent
                if hasattr(obj, 'lpn') and obj.lpn:
                    stock.lpn = obj.lpn
                stock.save()
            obj.reference_stock = stock
            obj.statut_rangement = 'Ranger'
            obj.save()
            
            # Ajouter un MouvementStock pour chaque rangement validé
            MouvementStock.objects.create(
                article=stock.reference_article,
                reference_article=stock.reference_article.reference_article if stock.reference_article else '',
                designation_article=stock.reference_article.designation_article if hasattr(stock.reference_article, 'designation_article') else '',
                famille_article=str(stock.reference_article.famille_article) if hasattr(stock.reference_article, 'famille_article') else '',
                rotation_type=getattr(stock.reference_article, 'rotation_type', ''),
                unite_mesure=getattr(stock.reference_article, 'unite_mesure', ''),
                tracabilite=getattr(stock.reference_article, 'tracabilite', ''),
                controle_lot_par_prevu=getattr(stock.reference_article, 'controle_lot_par_prevu', ''),
                dlc_type=getattr(stock.reference_article, 'dlc_type', ''),
                duree_vie_jours=getattr(stock.reference_article, 'duree_vie_jours', None),
                n_lot=getattr(stock, 'n_lot', '') or '',
                dlc=getattr(stock, 'dlc', None),
                type_mouvement='ENTREE',
                quantite=obj.quantite_ranger,
                emplacement_code=str(stock.reference_emplacement) if stock.reference_emplacement else '',
                reference_reception=obj.reference_reception if hasattr(obj, 'reference_reception') and obj.reference_reception else None,
                lpn=obj.lpn if hasattr(obj, 'lpn') and obj.lpn else None,
                user=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
            )
            
            _sync_pda_task_and_maybe_close(obj)
        
    return redirect('rangement_detail',id) 

class RangementDetail(LoginRequiredMixin,DetailView):
    template_name = 'components/rangement/reception-rangement.html'
    model = Reception

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rangement_list = Rangement.objects.filter(reference_reception__id=self.kwargs['pk'])
        context["title"] = "Reception rangement Detail"
        context['rangement_list'] = rangement_list
        context['instance'] = self.kwargs['pk']
        context['pageview'] = "Reception"

        emplacements_actifs = Emplacement.objects.filter(statut_emplacement='ACTIVER')
        emplacements_vides = emplacements_actifs.annotate(
            total_stock=Sum('stock__quantiter_dispo')
        ).filter(Q(total_stock__isnull=True) | Q(total_stock=0))

        if rangement_list.exists():
            article = rangement_list.first().reference_detail_reception.reference_article
            tracabilite = getattr(article, 'tracabilite', None)
            nlot = None
            if tracabilite in ['LOT', 'LOT_DLC']:
                nlot = rangement_list.first().reference_detail_reception.n_lot

            # Emplacements avec le même article ET le même n° lot
            # Vérifier la tracabilité de l'article aussi
            if tracabilite in ['LOT', 'LOT_DLC'] and nlot:
                emplacements_article_nlot = emplacements_actifs.filter(
                    stock__reference_article=article,
                    stock__n_lot=nlot
                ).distinct()
                # Emplacements avec le même article mais n° lot différent
                emplacements_article_nlot_diff = emplacements_actifs.filter(
                    stock__reference_article=article
                ).exclude(
                    stock__n_lot=nlot
                ).distinct()
                print(emplacements_article_nlot_diff)
            else:
                # Si l'article n'est pas traçable par lot, on ne filtre que par article
                emplacements_article = emplacements_actifs.filter(
                    stock__reference_article=article
                ).distinct()
                emplacements_article_nlot_diff = Emplacement.objects.none()
                emplacements_article_nlot = Emplacement.objects.none()
                emplacements_article_nlot_diff = Emplacement.objects.none()

            # Emplacements vides (déjà calculés)
            # Emplacements non vides (tous sauf vides)
            emplacements_non_vides = emplacements_actifs.exclude(
                id__in=emplacements_vides.values_list('id', flat=True)
            ).exclude(
                id__in=emplacements_article_nlot.values_list('id', flat=True)
            ).exclude(
                id__in=emplacements_article_nlot_diff.values_list('id', flat=True)
            )
        else:
            emplacements_article_nlot = Emplacement.objects.none()
            emplacements_article_nlot_diff = Emplacement.objects.none()
            emplacements_non_vides = Emplacement.objects.none()

        context['emplacements_article_nlot'] = emplacements_article_nlot
        context['emplacements_article_nlot_diff'] = emplacements_article_nlot_diff
        context['emplacements_vides'] = emplacements_vides
        context['emplacements_non_vides'] = emplacements_non_vides
        context['emplacements_article'] = emplacements_article if 'emplacements_article' in locals() else Emplacement.objects.none()

        # Fix: Import Parametrage if not already imported, or handle missing import
        
        from master.models import Parametrage
        context['multiple_lots_autorises'] = Parametrage.get_solo().multiple_lots_autorises
        print(context['multiple_lots_autorises'])
        

        nbr_rangement = Rangement.objects.filter(
            reference_reception=self.kwargs['pk'],
            statut_rangement='Rangement'
        ).count()
        nbr_aranger = Rangement.objects.filter(reference_reception = self.kwargs['pk'],statut_rangement='A Ranger').count()
        context['nbr_rangement'] = nbr_rangement
        context['nbr_aranger'] = nbr_aranger
        # Ajouter la liste des utilisateurs PDA (profil MOBILE) pour la sélection
        try:
            pda_users = User.objects.filter(profile__user_type='MOBILE', is_active=True)
        except Exception:
            pda_users = User.objects.none()
        context['pda_users'] = pda_users
        # Statut PDA global pour la réception + compteurs/percent
        try:
            rec_mobile = ReceptionMobile.objects.filter(reference_reception=context['object'].reference_reception).first()
        except Exception:
            rec_mobile = None
        context['reception_mobile'] = rec_mobile
        pda_counts = { 'Creer': 0, 'En attente': 0, 'En cours': 0, 'RANGER': 0, 'total': 0 }
        if rec_mobile:
            from mobile.models import ReceptionPdaMobile as RP
            qs = RP.objects.filter(reception=rec_mobile)
            for line in qs:
                status = line.statut_rangement_pda or 'Creer'
                if status not in pda_counts:
                    status = 'Creer'
                pda_counts[status] += 1
                pda_counts['total'] += 1
        context['pda_counts'] = pda_counts
        context['pda_counts_en_attente'] = pda_counts.get('En attente', 0)
        context['pda_counts_en_cours'] = pda_counts.get('En cours', 0)
        total = pda_counts.get('total', 0) or 0
        done = pda_counts.get('RANGER', 0) or 0
        context['pda_percent_done'] = int((done * 100) / total) if total > 0 else 0
        return context


def _sync_pda_task_and_maybe_close(rangement_obj: Rangement):
    """Met à jour la tâche PDA correspondante en 'RANGER' si existante, et clôture la réception mobile si tout est rangé."""
    try:
        reception = rangement_obj.reference_reception
        if not reception:
            return
        rec_mobile = ReceptionMobile.objects.filter(reference_reception=reception.reference_reception).first()
        if not rec_mobile:
            return
        # Marquer la tâche PDA
        tache = ReceptionPdaMobile.objects.filter(
            reception=rec_mobile,
            reference_article=rangement_obj.reference_article,
            reference_emplacement=rangement_obj.reference_emplacement,
        ).first()
        if tache and tache.statut_rangement_pda != 'RANGER':
            tache.statut_rangement_pda = 'RANGER'
            tache.date_statut_ranger = timezone.now()
            tache.save(update_fields=['statut_rangement_pda', 'date_statut_ranger'])
        # Clôture si toutes les tâches sont 'RANGER'
        remaining = ReceptionPdaMobile.objects.filter(reception=rec_mobile).exclude(statut_rangement_pda='RANGER').exists()
        if not remaining:
            rec_mobile.statut_reception_pda = 'Cloturer'
            rec_mobile.date_statut_cloturer = timezone.now()
            rec_mobile.save(update_fields=['statut_reception_pda', 'date_statut_cloturer'])
    except Exception as e:
        logger.error(f"Erreur de synchronisation PDA pour rangement {rangement_obj.id}: {e}", exc_info=True)
        # Ne pas bloquer le flux en cas d'erreur de sync
        return

def rangement_masse(request):
    if request.method == 'POST':
        print(request.POST.get('instance'))
        print(request.POST.get('ref_ar'))
        obj = Rangement.objects.filter(reference_reception=request.POST.get('instance'),statut_rangement='A Ranger')
        print(obj)
        #obj = Rangement.objects.get(id=request.POST.get('instance'))
        emp =Emplacement.objects.get(reference_emplacement=request.POST.get('ref_ar'))
        for i in obj:
            i.reference_emplacement = emp
            i.statut_rangement = 'Rangement'
            i.save()
            # Synchroniser avec PDA si applicable
            # Le signal Django créera automatiquement la tâche PDA si nécessaire lors de la création
            # Ici on met à jour les tâches PDA existantes si la réception mobile existe
            try:
                reception = i.reference_reception
                if reception:
                    rec_mobile = ReceptionMobile.objects.filter(reference_reception=reception.reference_reception).first()
                    if rec_mobile:
                        # Mettre à jour la tâche PDA correspondante si elle existe
                        tache = ReceptionPdaMobile.objects.filter(
                            reception=rec_mobile,
                            reference_article=i.reference_article,
                            reference_emplacement=emp
                        ).first()
                        if tache and tache.statut_rangement_pda in ['Creer', 'En attente']:
                            tache.statut_rangement_pda = 'En cours'
                            tache.date_statut_en_cours = timezone.now()
                            tache.reference_emplacement = emp
                            tache.save(update_fields=['statut_rangement_pda', 'date_statut_en_cours', 'reference_emplacement'])
            except Exception as e:
                logger.error(f"Erreur de synchronisation PDA lors du rangement en masse pour rangement {i.id}: {e}", exc_info=True)
                # Ne pas bloquer le flux en cas d'erreur de sync

        
        return redirect('rangement_detail',request.POST.get('instance'))

def rangement_masse_preferer(request,id):
    obj = Rangement.objects.filter(reference_reception=id,statut_rangement='A Ranger')
    for i in obj:
        if i.reference_emplacement is not None :
            i.statut_rangement = 'Rangement'
            i.save()

        
    return redirect('rangement_detail',id)


@require_POST
def lancer_rangement_pda(request, id):
    """Crée les tâches PDA à partir d'une réception et les assigne à un utilisateur PDA."""
    reception = get_object_or_404(Reception, id=id)
    pda_user_id = request.POST.get('pda_user_id')
    user = get_object_or_404(User, id=pda_user_id) if pda_user_id else None

    # Synchroniser/Créer l'entête ReceptionMobile
    rec_mobile, created = ReceptionMobile.objects.get_or_create(
        reference_reception=reception.reference_reception,
        defaults={
            'reference_reception_2': reception.reference_reception_2 or '',
            'compte_reception': str(getattr(reception.compte_reception, 'id', '') or ''),
            'nom_fournisseur': str(getattr(reception.nom_fournisseur, 'nom_fournisseur', '') or ''),
        }
    )
    # Mettre l'entête en "En attente" au lancement depuis le web (l'opérateur PDA devra la lancer ensuite)
    if rec_mobile.statut_reception_pda in (None,):
        rec_mobile.statut_reception_pda = 'En attente'
        rec_mobile.date_statut_en_attente = timezone.now()
        rec_mobile.save(update_fields=['statut_reception_pda', 'date_statut_en_attente'])
    elif rec_mobile.statut_reception_pda == 'En attente' and not rec_mobile.date_statut_en_attente:
        rec_mobile.date_statut_en_attente = timezone.now()
        rec_mobile.save(update_fields=['date_statut_en_attente'])

    # Créer les lignes ReceptionPdaMobile depuis les rangements à traiter
    rangements = Rangement.objects.filter(reference_reception=reception, statut_rangement__in=['A Ranger', 'Rangement'])
    for rg in rangements:
        # Créer toutes les lignes sans éviter les doublons (sans remplir reference_emplacement)
        # Récupérer le LPN depuis le Rangement (copier s'il existe et n'est pas vide)
        lpn_value = rg.lpn if rg.lpn else None
        rpm = ReceptionPdaMobile.objects.create(
            reception=rec_mobile,
            reference_article=rg.reference_article,
            reference_emplacement=None,  # Ne pas remplir au lancement
            quantite_ranger=rg.quantite_ranger or 0,
            lpn=lpn_value,  # Copier le LPN si présent
        )
        # Statut initial des tâches en "En attente" (sera passé à "En cours" lors de l'affectation)
        if rpm.statut_rangement_pda in (None, 'Creer'):
            rpm.statut_rangement_pda = 'En attente'
            rpm.date_statut_en_attente = timezone.now()
            rpm.save(update_fields=['statut_rangement_pda', 'date_statut_en_attente'])
        # suggestion par défaut: uniquement l'emplacement existant du rangement (pas l'emplacement préféré)
        if not rpm.suggeree_reference_emplacement and rg.reference_emplacement:
            rpm.suggeree_reference_emplacement = rg.reference_emplacement
            rpm.save(update_fields=['suggeree_reference_emplacement'])
        if user:
            rpm.user_pda = user
            # si un utilisateur est affecté, on peut rester en "En attente" jusqu'au début effectif
            rpm.save(update_fields=['user_pda'])

    return redirect('rangement_detail', reception.id)