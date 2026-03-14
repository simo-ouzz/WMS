from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, View
from django_serverside_datatable.views import ServerSideDatatableView
from master.models import MouvementStock
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.utils import timezone
from datetime import datetime, timedelta

# Create your views here.

class MouvementView(LoginRequiredMixin, ListView):
    template_name = 'components/mouvement/mouvement.html'
    model = MouvementStock
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Historique des Mouvements"
        context['pageview'] = "Mouvement" 
        return context


class MouvementList(ServerSideDatatableView):
    queryset = MouvementStock.objects.all().order_by('-date')
    columns = [
        'id',  # ID du mouvement en premier
        'reference_article',
        'designation_article',
        'famille_article',
        'article__cod_bar1',  # CAB (Code à barres)
        'article__famille_article__compte__name_compte',  # COMPTE
        'quantite',
        'categorie_mouvement',
        'type_mouvement',
        'n_lot',
        'dlc',
        'emplacement_code',
        'emplacement_source',
        'lpn',
        'reference_reception__reference_reception',
        'reference_commande__n_commande',
        'reference_reception__statut_reception',  # Statut réception
        'reference_commande__statut_commande',    # Statut commande
        'date',
        'user__username',
        # ✅ NOUVEAUX CHAMPS POUR TRANSFERT MOBILE
        'transfert_mobile__id',  # Colonne 20
        'transfert_mobile__statut_transfert',  # Colonne 21
        'transfert_mobile__is_lpn_transfert',  # Colonne 22
    ]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        id_filter = self.request.GET.get('id')
        if id_filter:
            queryset = queryset.filter(id=id_filter)
        
        reference = self.request.GET.get('reference')
        if reference:
            queryset = queryset.filter(reference_article__icontains=reference)
        
        designation = self.request.GET.get('designation')
        if designation:
            queryset = queryset.filter(designation_article__icontains=designation)
        
        famille = self.request.GET.get('famille')
        if famille:
            queryset = queryset.filter(famille_article__icontains=famille)
        
        cab = self.request.GET.get('cab')
        if cab:
            queryset = queryset.filter(article__cod_bar1__icontains=cab)
        
        compte = self.request.GET.get('compte')
        if compte:
            queryset = queryset.filter(article__famille_article__compte__name_compte__icontains=compte)
        
        quantite_min = self.request.GET.get('quantite_min')
        if quantite_min:
            queryset = queryset.filter(quantite__gte=quantite_min)
        
        quantite_max = self.request.GET.get('quantite_max')
        if quantite_max:
            queryset = queryset.filter(quantite__lte=quantite_max)
        
        categorie = self.request.GET.get('categorie')
        if categorie:
            queryset = queryset.filter(categorie_mouvement__icontains=categorie)
        
        type_mouvement = self.request.GET.get('type_mouvement')
        if type_mouvement:
            queryset = queryset.filter(type_mouvement__icontains=type_mouvement)
        
        n_lot = self.request.GET.get('n_lot')
        if n_lot:
            queryset = queryset.filter(n_lot__icontains=n_lot)
        
        dlc_debut = self.request.GET.get('dlc_debut')
        if dlc_debut:
            queryset = queryset.filter(dlc__gte=dlc_debut)
        
        dlc_fin = self.request.GET.get('dlc_fin')
        if dlc_fin:
            queryset = queryset.filter(dlc__lte=dlc_fin)
        
        emplacement = self.request.GET.get('emplacement')
        if emplacement:
            queryset = queryset.filter(emplacement_code__icontains=emplacement)
        
        emplacement_source = self.request.GET.get('emplacement_source')
        if emplacement_source:
            queryset = queryset.filter(emplacement_source__icontains=emplacement_source)
        
        lpn = self.request.GET.get('lpn')
        if lpn:
            queryset = queryset.filter(lpn__icontains=lpn)
        
        reception = self.request.GET.get('reception')
        if reception:
            queryset = queryset.filter(reference_reception__reference_reception__icontains=reception)
        
        commande = self.request.GET.get('commande')
        if commande:
            queryset = queryset.filter(reference_commande__n_commande__icontains=commande)
        
        date_debut = self.request.GET.get('date_debut')
        if date_debut:
            queryset = queryset.filter(date__gte=date_debut)
        
        date_fin = self.request.GET.get('date_fin')
        if date_fin:
            queryset = queryset.filter(date__lte=date_fin)
        
        operateur = self.request.GET.get('operateur')
        if operateur:
            queryset = queryset.filter(user__username__icontains=operateur)
        
        return queryset


class MouvementKPIDataView(LoginRequiredMixin, View):
    """Vue pour récupérer les données KPI des mouvements de stock"""
    
    def get(self, request, *args, **kwargs):
        try:
            # Calculer les KPI globaux
            total_mouvements = MouvementStock.objects.count()
            
            # Répartition par type de mouvement
            entrees = MouvementStock.objects.filter(type_mouvement='ENTREE').count()
            sorties = MouvementStock.objects.filter(type_mouvement='SORTIE').count()
            transferts = MouvementStock.objects.filter(type_mouvement='TRANSFERT').count()
            
            # Répartition par catégorie
            mouvements_externes = MouvementStock.objects.filter(categorie_mouvement='EXTERNE').count()
            mouvements_internes = MouvementStock.objects.filter(categorie_mouvement='INTERNE').count()
            
            # Transferts mobiles
            transferts_mobiles = MouvementStock.objects.filter(transfert_mobile__isnull=False).count()
            
            # Quantités totales
            quantite_totale = MouvementStock.objects.aggregate(
                total=Sum('quantite')
            )['total'] or 0
            
            quantite_entrees = MouvementStock.objects.filter(type_mouvement='ENTREE').aggregate(
                total=Sum('quantite')
            )['total'] or 0
            
            quantite_sorties = MouvementStock.objects.filter(type_mouvement='SORTIE').aggregate(
                total=Sum('quantite')
            )['total'] or 0
            
            quantite_transferts = MouvementStock.objects.filter(type_mouvement='TRANSFERT').aggregate(
                total=Sum('quantite')
            )['total'] or 0
            
            # Mouvements aujourd'hui
            aujourdhui = timezone.now().date()
            mouvements_aujourdhui = MouvementStock.objects.filter(
                date__date=aujourdhui
            ).count()
            
            # Mouvements cette semaine
            debut_semaine = aujourdhui - timedelta(days=aujourdhui.weekday())
            mouvements_semaine = MouvementStock.objects.filter(
                date__date__gte=debut_semaine
            ).count()
            
            # Mouvements ce mois
            mouvements_mois = MouvementStock.objects.filter(
                date__year=aujourdhui.year,
                date__month=aujourdhui.month
            ).count()
            
            data = {
                'status': 'success',
                'total_mouvements': total_mouvements,
                'entrees': entrees,
                'sorties': sorties,
                'transferts': transferts,
                'mouvements_externes': mouvements_externes,
                'mouvements_internes': mouvements_internes,
                'transferts_mobiles': transferts_mobiles,
                'quantite_totale': quantite_totale,
                'quantite_entrees': quantite_entrees,
                'quantite_sorties': quantite_sorties,
                'quantite_transferts': quantite_transferts,
                'mouvements_aujourdhui': mouvements_aujourdhui,
                'mouvements_semaine': mouvements_semaine,
                'mouvements_mois': mouvements_mois,
            }
            
            return JsonResponse(data)
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

