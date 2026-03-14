 
from django.contrib.auth.mixins import LoginRequiredMixin
from master.models import Stock, MouvementStock, Emplacement, LpnPool
# ✅ Rangement supprimé : un transfert interne ne crée pas de Rangement (règle SAP WM)
from .forms import TrasfereArticleForm, TransfereLpnForm
from django.views.generic import ListView,FormView
from django.urls import reverse
from django_serverside_datatable.views import ServerSideDatatableView
from django.db.models import F, Q, OuterRef, Subquery, Case, When, Value, CharField, Sum, Count
from uuid import uuid4
from master.utils_lpn import generate_unique_lpn_metier
from master.validators import TransfertValidator
from django.views import View
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta

# Create your views here.

# Etat_stock

def _determiner_lpn_transfert(stock_source, is_partial, generer_nouveau_lpn):
    """
    Détermine le LPN pour le transfert selon les règles SAP WM.
    
    Règles SAP WM :
    1. Si transfert complet avec LPN → Conserver le LPN
    2. Si transfert partiel avec LPN et génération demandée → Nouveau LPN
    3. Si transfert partiel sans génération → NULL (vrac)
    4. Si stock sans LPN → NULL (vrac)
    
    Args:
        stock_source: Stock source à transférer
        is_partial: True si transfert partiel
        generer_nouveau_lpn: True si génération de nouveau LPN demandée
    
    Returns:
        str ou None: LPN à utiliser pour le stock destination
    """
    # Règle 4 : Stock sans LPN → Transfert en vrac
    if not stock_source.lpn:
        return None
    
    # Règle 2 : Transfert partiel avec génération → Nouveau LPN
    if is_partial and generer_nouveau_lpn:
        return generate_unique_lpn_metier(type_operation="TRANSFERT")
    
    # Règle 3 : Transfert partiel sans génération → Vrac
    if is_partial:
        return None
    
    # Règle 1 : Transfert complet → Conserver le LPN
    return stock_source.lpn


def _creer_filtre_destination(reference_article, emplacement_dest, n_lot, dlc, lpn):
    """
    Crée un filtre standardisé pour trouver/créer un stock destination selon les règles SAP WM.
    
    Le filtre inclut TOUS les critères de traçabilité :
    - Article
    - Emplacement
    - Numéro de lot
    - DLC
    - LPN (obligatoire selon SAP WM pour séparer les stocks)
    
    Args:
        reference_article: Article à transférer
        emplacement_dest: Emplacement destination
        n_lot: Numéro de lot (peut être None)
        dlc: Date limite de consommation (peut être None)
        lpn: LPN (peut être None pour stock en vrac)
    
    Returns:
        dict: Filtre pour Stock.objects.filter()
    """
    return {
        'reference_article': reference_article,
        'reference_emplacement': emplacement_dest,
        'n_lot': n_lot,
        'dlc': dlc,
        'lpn': lpn,  # ✅ Obligatoire selon SAP WM pour séparer les stocks
    }


def _creer_mouvement_transfert(stock_dest, stock_source, quantite, emplacement_dest, emplacement_source, lpn, reference_transfert, user, transfert_mobile=None):
    """
    Crée un mouvement de transfert de manière standardisée selon les règles SAP WM.
    
    Factorise la création de MouvementStock pour éviter la duplication de code.
    
    Args:
        stock_dest: Stock destination (peut être nouveau ou existant)
        stock_source: Stock source
        quantite: Quantité transférée
        emplacement_dest: Emplacement destination
        emplacement_source: Emplacement source
        lpn: LPN du transfert (peut être None)
        reference_transfert: Référence unique du transfert
        user: Utilisateur effectuant le transfert
        transfert_mobile: TransfertMobile (optionnel) - Lien vers le transfert mobile
    
    Returns:
        MouvementStock: L'objet mouvement créé
    """
    article = stock_dest.reference_article
    
    return MouvementStock.objects.create(
        article=article,
        reference_article=article.reference_article if article else '',
        designation_article=article.designation_article if hasattr(article, 'designation_article') else '',
        famille_article=str(article.famille_article) if hasattr(article, 'famille_article') else '',
        rotation_type=getattr(article, 'rotation_type', '') if article else '',
        unite_mesure=getattr(article, 'unite_mesure', '') if article else '',
        tracabilite=getattr(article, 'tracabilite', '') if article else '',
        controle_lot_par_prevu=getattr(article, 'controle_lot_par_prevu', '') if article else '',
        dlc_type=getattr(article, 'dlc_type', '') if article else '',
        duree_vie_jours=getattr(article, 'duree_vie_jours', None) if article else None,
        n_lot=getattr(stock_dest, 'n_lot', '') or '',
        dlc=getattr(stock_dest, 'dlc', None),
        type_mouvement='TRANSFERT',
        quantite=quantite,
        emplacement_code=str(emplacement_dest.reference_emplacement) if emplacement_dest else '',
        emplacement_source=str(emplacement_source.reference_emplacement) if emplacement_source else '',
        reference_transfert=reference_transfert,
        lpn=lpn,
        user=user,
        transfert_mobile=transfert_mobile,  # ✅ NOUVEAU : Lien direct
    )


class EtatStockView(LoginRequiredMixin,ListView):
    template_name = 'components/etat_stock/etat-stock-index.html'
    model = Stock
    
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        context["title"] = "Etat de Stock"
        context['pageview'] = "Stock" 
        return context

class TransfereArticle(LoginRequiredMixin,FormView):
    template_name = 'components/etat_stock/transfere_article.html'
    form_class = TrasfereArticleForm
    queryset = Stock.objects.all()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        article = Stock.objects.get(id=self.kwargs['pk'])
        
        # Pass the transfere instance to the form
        kwargs['transfere'] = article
        
        return kwargs
    
    def form_valid(self, form):
        
        transfere = Stock.objects.get(id=self.kwargs['pk'])
        is_partial = False
        try:
            is_partial = form.instance.quantiter_dispo < transfere.quantiter_dispo
        except Exception:
            is_partial = False
        generer_nouveau_lpn = form.cleaned_data.get('generer_nouveau_lpn', False)
        
        # Déterminer le LPN selon les règles SAP WM
        lpn_dest = _determiner_lpn_transfert(transfere, is_partial, generer_nouveau_lpn)
        
        # ✅ Transaction atomique pour garantir l'intégrité des données (règle SAP WM)
        with transaction.atomic():
            # Modifier la quantité du stock source
            transfere.quantiter_dispo = transfere.quantiter_dispo - form.instance.quantiter_dispo

            # ✅ Filtre destination standardisé selon les règles SAP WM (inclut LPN)
            dest_filters = _creer_filtre_destination(
                reference_article=transfere.reference_article,
                emplacement_dest=form.instance.reference_emplacement,
                n_lot=getattr(transfere, 'n_lot', None),
                dlc=getattr(transfere, 'dlc', None),
                lpn=lpn_dest,
            )

            if Stock.objects.filter(**dest_filters).exists():
                # Cas 1 : Stock destination existe déjà
                emp = Stock.objects.get(**dest_filters)
                # ✅ LPN déjà déterminé selon les règles SAP WM
                emp.lpn = lpn_dest
                emp.quantiter_dispo = emp.quantiter_dispo + form.instance.quantiter_dispo
                emp.observation = 'Transfer IN de : '+ str(form.instance.quantiter_dispo) + 'By stock ID:'+ str(transfere.id) 
                emp.save()
                transfere.observation = 'Transfer OUT de : '+ str(form.instance.quantiter_dispo) + 'TO stock ID:'+ str(emp.id) 
                transfere.save()

                # ✅ Mouvement TRANSFERT créé via fonction helper (évite duplication)
                transfer_ref = str(uuid4())
                _creer_mouvement_transfert(
                    stock_dest=emp,
                    stock_source=transfere,
                    quantite=form.instance.quantiter_dispo,
                    emplacement_dest=form.instance.reference_emplacement,
                    emplacement_source=transfere.reference_emplacement,
                    lpn=lpn_dest,
                    reference_transfert=transfer_ref,
                    user=self.request.user,
                )
            else:    
                # Cas 2 : Créer un nouveau stock destination
                new = Stock.objects.create(observation='new rangement')
                
                new.reference_article = transfere.reference_article 
                new.quantiter_dispo = form.instance.quantiter_dispo
                new.quantite_reserver = 0
                new.reference_emplacement = form.instance.reference_emplacement
                new.observation = 'Transfer IN de : '+ str(form.instance.quantiter_dispo) + 'By stock ID:'+ str(transfere.id)
                # ✅ LPN déjà déterminé selon les règles SAP WM
                new.lpn = lpn_dest
                # Copier la tracabilité
                try:
                    new.n_lot = transfere.n_lot
                except Exception:
                    new.n_lot = None
                try:
                    new.dlc = transfere.dlc
                except Exception:
                    new.dlc = None
                
                new.save()
                transfere.observation = 'Transfer OUT de : '+ str(form.instance.quantiter_dispo) + 'TO stock ID:'+ str(new.id) 
                transfere.save()

                # ✅ Mouvement TRANSFERT créé via fonction helper (évite duplication)
                transfer_ref = str(uuid4())
                _creer_mouvement_transfert(
                    stock_dest=new,
                    stock_source=transfere,
                    quantite=form.instance.quantiter_dispo,
                    emplacement_dest=form.instance.reference_emplacement,
                    emplacement_source=transfere.reference_emplacement,
                    lpn=lpn_dest,
                    reference_transfert=transfer_ref,
                    user=self.request.user,
                )
        
        return super().form_valid(form)


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = Stock.objects.get(id=self.kwargs['pk'])
        # Récupérer les mouvements de stock pour cet article
        from master.models import MouvementStock
        mouvements = MouvementStock.objects.filter(
            article=article.reference_article
        ).order_by('-date')[:50]  # Derniers 50 mouvements
        context["title"] = "Transfer Article"
        context['pageview'] = "Etat Stock"
        context['article'] = article
        context['mouvements'] = mouvements
        return context
    
    

    def get_success_url(self):
        return reverse('etat_stock')


class TransfereLpn(LoginRequiredMixin, FormView):
    """
    Vue pour transférer un LPN complet d'un emplacement à un autre.
    Alignée avec les pratiques SAP WM pour le transfert d'unités logistiques.
    Utilise la génération de LPN existante (generate_unique_lpn_metier).
    """
    template_name = 'components/etat_stock/transfere_lpn.html'
    form_class = TransfereLpnForm
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        kwargs['stock_source'] = stock_source
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        
        # Récupérer tous les stocks du même LPN
        lpn = stock_source.lpn
        if not lpn:
            messages.error(self.request, "Ce stock n'a pas de LPN associé.")
            return context
        
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0
        ).select_related('reference_article', 'reference_emplacement')
        
        # Filtrer par emplacement source (si LPN sur plusieurs emplacements)
        emplacement_source = stock_source.reference_emplacement
        stocks_lpn = stocks_lpn.filter(reference_emplacement=emplacement_source)
        
        # Calculer la quantité totale du LPN
        quantite_totale_lpn = sum(s.quantiter_dispo for s in stocks_lpn)
        
        # Vérifier que tous les stocks du LPN sont sur le même emplacement
        emplacements_distincts = set(s.reference_emplacement_id for s in Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0))
        if len(emplacements_distincts) > 1:
            messages.warning(
                self.request,
                f"Attention : Le LPN {lpn} contient des stocks sur plusieurs emplacements. "
                f"Seuls les stocks de l'emplacement {emplacement_source.reference_emplacement} seront transférés."
            )
        
        context.update({
            'title': 'Transfert LPN',
            'pageview': 'État Stock',
            'lpn': lpn,
            'stocks_lpn': stocks_lpn,
            'quantite_totale_lpn': quantite_totale_lpn,
            'emplacement_source': emplacement_source,
            'nombre_articles': len(stocks_lpn),
        })
        return context
    
    def form_valid(self, form):
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        lpn = stock_source.lpn
        
        if not lpn:
            messages.error(self.request, "Ce stock n'a pas de LPN associé.")
            return redirect('etat_stock')
        
        emplacement_dest = form.cleaned_data['reference_emplacement']
        
        # Valider les règles de zone (utilise TransfertValidator)
        validation = TransfertValidator.valider_transfert_lpn(stock_source, emplacement_dest)
        if not validation['valide']:
            messages.error(self.request, validation['message'])
            return self.form_invalid(form)
        
        # Effectuer le transfert complet du LPN
        result = self._transferer_lpn_complet(lpn, emplacement_dest, stock_source.reference_emplacement)
        
        messages.success(
            self.request,
            f"LPN {lpn} transféré avec succès vers {emplacement_dest.reference_emplacement}. "
            f"{result['nombre_articles']} article(s) transféré(s)."
        )
        return redirect('etat_stock')
    
    def _transferer_lpn_complet(self, lpn, emplacement_dest, emplacement_source):
        """
        Transfère un LPN complet vers un nouvel emplacement.
        Tous les stocks du LPN sont déplacés avec le même LPN.
        Utilise la génération de LPN existante pour respecter le paramétrage.
        """
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0,
            reference_emplacement=emplacement_source
        )
        # ✅ Référence unique pour regrouper tous les mouvements d'un transfert LPN
        # Tous les articles du LPN partagent le même reference_transfert
        # Permet le regroupement et le reporting (Option B - SAP WM)
        transfer_ref = str(uuid4())
        articles_transferes = []
        
        with transaction.atomic():
            for stock in stocks_lpn:
                # ✅ Filtre destination standardisé selon les règles SAP WM (inclut LPN)
                dest_filters = _creer_filtre_destination(
                    reference_article=stock.reference_article,
                    emplacement_dest=emplacement_dest,
                    n_lot=stock.n_lot,
                    dlc=stock.dlc,
                    lpn=lpn,  # Conserver le même LPN pour transfert LPN complet
                )
                
                if Stock.objects.filter(**dest_filters).exists():
                    dest = Stock.objects.get(**dest_filters)
                    dest.quantiter_dispo += stock.quantiter_dispo
                else:
                    dest = Stock.objects.create(
                        reference_article=stock.reference_article,
                        quantiter_dispo=stock.quantiter_dispo,
                        quantite_reserver=0,
                        reference_emplacement=emplacement_dest,
                        n_lot=stock.n_lot,
                        dlc=stock.dlc,
                        lpn=lpn,
                        observation=f'Transfert LPN {lpn} depuis {emplacement_source.reference_emplacement}'
                    )
                
                dest.save()
                
                # ✅ Créer le mouvement via fonction helper (évite duplication)
                # Tous les mouvements d'un transfert LPN partagent le même reference_transfert
                # pour permettre le regroupement et le reporting (Option B - SAP WM)
                _creer_mouvement_transfert(
                    stock_dest=dest,
                    stock_source=stock,
                    quantite=stock.quantiter_dispo,
                    emplacement_dest=emplacement_dest,
                    emplacement_source=stock.reference_emplacement,
                    lpn=lpn,
                    reference_transfert=transfer_ref,  # ✅ Même référence pour tous les articles du LPN
                    user=self.request.user,
                )
                
                # Supprimer ou mettre à jour le stock source
                stock.quantiter_dispo = 0
                stock.observation = f'LPN {lpn} transféré vers {emplacement_dest.reference_emplacement}'
                stock.save()
                
                articles_transferes.append({
                    'article': dest.reference_article.reference_article if dest.reference_article else '',
                    'quantite': stock.quantiter_dispo
                })
        
        return {
            'nombre_articles': len(articles_transferes),
            'articles_transferes': articles_transferes,
            'reference_transfert': transfer_ref,
            'emplacement_source': emplacement_source
        }
    
    def get_success_url(self):
        return reverse('etat_stock')
    
class StockKPIDataView(LoginRequiredMixin, View):
    """Vue pour récupérer les données KPI de l'état de stock"""
    
    def get(self, request, *args, **kwargs):
        try:
            # Base queryset (même filtre que Stock_list)
            queryset = Stock.objects.filter(
                ~Q(quantiter_dispo=0) | ~Q(quantite_reserver=0)
            )
            
            # Total articles en stock (nombre de lignes de stock)
            total_articles = queryset.count()
            
            # Quantités totales
            quantite_totale_dispo = queryset.aggregate(
                total=Sum('quantiter_dispo')
            )['total'] or 0
            
            quantite_totale_reservee = queryset.aggregate(
                total=Sum('quantite_reserver')
            )['total'] or 0
            
            quantite_totale_reservee_transfert = queryset.aggregate(
                total=Sum('quantite_reserver_transfert')
            )['total'] or 0
            
            quantite_totale = quantite_totale_dispo + quantite_totale_reservee + quantite_totale_reservee_transfert
            
            # Emplacements actifs vs désactivés
            emplacements_actifs = queryset.filter(
                reference_emplacement__statut_emplacement='ACTIVER'
            ).count()
            
            emplacements_desactives = queryset.filter(
                reference_emplacement__statut_emplacement='DESACTIVER'
            ).count()
            
            # Articles avec LPN vs sans LPN
            articles_avec_lpn = queryset.filter(lpn__isnull=False).exclude(lpn='').count()
            articles_sans_lpn = queryset.filter(Q(lpn__isnull=True) | Q(lpn='')).count()
            
            # Articles proches de l'expiration (DLC dans les 30 prochains jours)
            aujourdhui = timezone.now().date()
            date_limite = aujourdhui + timedelta(days=30)
            articles_proches_expiration = queryset.filter(
                dlc__isnull=False,
                dlc__gte=aujourdhui,
                dlc__lte=date_limite
            ).count()
            
            # Articles expirés
            articles_expires = queryset.filter(
                dlc__isnull=False,
                dlc__lt=aujourdhui
            ).count()
            
            # Articles avec stock disponible uniquement
            articles_disponibles = queryset.filter(quantiter_dispo__gt=0).count()
            
            # Articles avec stock réservé uniquement
            articles_reserves = queryset.filter(quantite_reserver__gt=0).count()
            
            # Articles avec transfert en cours
            articles_transfert = queryset.filter(quantite_reserver_transfert__gt=0).count()
            
            data = {
                'status': 'success',
                'total_articles': total_articles,
                'quantite_totale_dispo': quantite_totale_dispo,
                'quantite_totale_reservee': quantite_totale_reservee,
                'quantite_totale_reservee_transfert': quantite_totale_reservee_transfert,
                'quantite_totale': quantite_totale,
                'emplacements_actifs': emplacements_actifs,
                'emplacements_desactives': emplacements_desactives,
                'articles_avec_lpn': articles_avec_lpn,
                'articles_sans_lpn': articles_sans_lpn,
                'articles_proches_expiration': articles_proches_expiration,
                'articles_expires': articles_expires,
                'articles_disponibles': articles_disponibles,
                'articles_reserves': articles_reserves,
                'articles_transfert': articles_transfert,
            }
            
            return JsonResponse(data)
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)


class Stock_list(ServerSideDatatableView):
    queryset = Stock.objects.filter(
        ~Q(quantiter_dispo=0) | ~Q(quantite_reserver=0)
    ).annotate(
        total=F('quantiter_dispo') + F('quantite_reserver'),
        transfer=F('id'),
        # Statut LPN (pool ou généré web)
        pool_statut=Subquery(
            LpnPool.objects.filter(code=OuterRef('lpn')).values('statut')[:1]
        ),
        lpn_statut=Case(
            When(lpn__isnull=True, then=Value('SANS_LPN')),
            When(pool_statut__isnull=True, then=Value('GENERE_WEB')),
            default=F('pool_statut'),
            output_field=CharField()
        )
    )
    columns = [
        'reference_article__reference_article',
        'reference_article__designation_article',
        'n_lot',
        'dlc',
        'reference_article__cod_bar1',
        'reference_article__famille_article__nom_famille',
        'reference_article__famille_article__compte__name_compte',
        'quantiter_dispo',
        'quantite_reserver',
        'quantite_reserver_transfert',  # ✅ NOUVEAU CHAMP POUR TRANSFERT MOBILE
        'reference_emplacement__reference_emplacement',
        'reference_emplacement__statut_emplacement',
        'lpn',
        'lpn_statut',
        'total',
        'transfer',
        'transfer'  # Colonne Action (utilise la même valeur que transfer pour avoir l'ID)
    ]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        reference = self.request.GET.get('reference')
        if reference:
            queryset = queryset.filter(reference_article__reference_article__icontains=reference)
        
        designation = self.request.GET.get('designation')
        if designation:
            queryset = queryset.filter(reference_article__designation_article__icontains=designation)
        
        n_lot = self.request.GET.get('n_lot')
        if n_lot:
            queryset = queryset.filter(n_lot__icontains=n_lot)
        
        dlc_debut = self.request.GET.get('dlc_debut')
        if dlc_debut:
            queryset = queryset.filter(dlc__gte=dlc_debut)
        
        dlc_fin = self.request.GET.get('dlc_fin')
        if dlc_fin:
            queryset = queryset.filter(dlc__lte=dlc_fin)
        
        code_barre = self.request.GET.get('code_barre')
        if code_barre:
            queryset = queryset.filter(reference_article__cod_bar1__icontains=code_barre)
        
        famille = self.request.GET.get('famille')
        if famille:
            queryset = queryset.filter(reference_article__famille_article__nom_famille__icontains=famille)
        
        compte = self.request.GET.get('compte')
        if compte:
            queryset = queryset.filter(reference_article__famille_article__compte__name_compte__icontains=compte)
        
        qte_dispo_min = self.request.GET.get('qte_dispo_min')
        if qte_dispo_min:
            queryset = queryset.filter(quantiter_dispo__gte=qte_dispo_min)
        
        qte_dispo_max = self.request.GET.get('qte_dispo_max')
        if qte_dispo_max:
            queryset = queryset.filter(quantiter_dispo__lte=qte_dispo_max)
        
        qte_reservee_min = self.request.GET.get('qte_reservee_min')
        if qte_reservee_min:
            queryset = queryset.filter(quantite_reserver__gte=qte_reservee_min)
        
        qte_reservee_max = self.request.GET.get('qte_reservee_max')
        if qte_reservee_max:
            queryset = queryset.filter(quantite_reserver__lte=qte_reservee_max)
        
        emplacement = self.request.GET.get('emplacement')
        if emplacement:
            queryset = queryset.filter(reference_emplacement__reference_emplacement__icontains=emplacement)
        
        statut_emplacement = self.request.GET.get('statut_emplacement')
        if statut_emplacement:
            queryset = queryset.filter(reference_emplacement__statut_emplacement=statut_emplacement)
        
        lpn = self.request.GET.get('lpn')
        if lpn:
            queryset = queryset.filter(lpn__icontains=lpn)
        
        statut_lpn = self.request.GET.get('statut_lpn')
        if statut_lpn:
            queryset = queryset.filter(lpn_statut=statut_lpn)
        
        return queryset


class GenerateLpnView(View):
    """
    Génère un LPN pour un ensemble de stocks situés sur le même emplacement.
    Permet de sélectionner/décocher des articles et de saisir des quantités partielles.
    """

    template_name = 'components/etat_stock/generer_lpn.html'

    def _get_emplacement(self, emplacement_id=None, emplacement_code=None):
        if emplacement_id:
            try:
                return Emplacement.objects.get(id=emplacement_id)
            except Emplacement.DoesNotExist:
                return None
        if emplacement_code:
            try:
                return Emplacement.objects.get(reference_emplacement=emplacement_code)
            except Emplacement.DoesNotExist:
                return None
        return None

    def get(self, request):
        emplacement_id = request.GET.get('emplacement')
        emplacement_code = request.GET.get('emplacement_code')
        article_ref = request.GET.get('article_ref', '')  # Référence article source
        emplacements = Emplacement.objects.all()
        stocks = []
        selected_emp = self._get_emplacement(emplacement_id, emplacement_code)
        if selected_emp:
            stocks = Stock.objects.filter(
                reference_emplacement=selected_emp,
                quantiter_dispo__gt=0
            ).select_related('reference_article', 'reference_emplacement')
        # KPIs emplacement
        total_qte = sum(s.quantiter_dispo for s in stocks)
        total_lignes = len(stocks)
        distinct_articles = len({s.reference_article_id for s in stocks})
        type_emplacement = getattr(selected_emp.type_location, 'name', '') if selected_emp and selected_emp.type_location else ''
        zone_label = str(selected_emp.zone) if selected_emp and selected_emp.zone else ''
        entrepot_label = str(selected_emp.magasin_emplacement) if selected_emp and selected_emp.magasin_emplacement else ''

        # Article source (fallback sur la première ligne si non passé en paramètre)
        article_ref_source = article_ref
        article_designation_source = ''
        if not article_ref_source and stocks:
            try:
                article_ref_source = stocks[0].reference_article.reference_article or ''
                article_designation_source = getattr(stocks[0].reference_article, 'designation_article', '') or ''
            except Exception:
                article_ref_source = ''
                article_designation_source = ''
        elif stocks and not article_designation_source:
            try:
                article_designation_source = getattr(stocks[0].reference_article, 'designation_article', '') or ''
            except Exception:
                article_designation_source = ''
        return render(request, self.template_name, {
            'emplacements': emplacements,
            'selected_emplacement': selected_emp.id if selected_emp else '',
            'selected_emplacement_code': selected_emp.reference_emplacement if selected_emp else '',
            'selected_type_emplacement': type_emplacement,
            'selected_zone': zone_label,
            'selected_entrepot': entrepot_label,
            'total_qte': total_qte,
            'total_lignes': total_lignes,
            'total_articles': distinct_articles,
            'article_ref_source': article_ref_source,  # Référence article source
            'article_designation_source': article_designation_source,
            'stocks': stocks,
        })

    def post(self, request):
        emplacement_id = request.POST.get('emplacement')
        emplacement_code = request.POST.get('emplacement_code')
        emplacement = self._get_emplacement(emplacement_id, emplacement_code)
        if not emplacement:
            messages.error(request, "Veuillez sélectionner un emplacement.")
            return redirect('generer_lpn')

        selected_ids = request.POST.getlist('stock_ids')
        if not selected_ids:
            messages.error(request, "Veuillez sélectionner au moins un article.")
            return redirect(f"{reverse('generer_lpn')}?emplacement={emplacement.id}")

        # Générer un nouveau LPN (respecte le paramétrage use_prefix_metier)
        new_lpn = generate_unique_lpn_metier(type_operation="TRANSFERT")
        created_count = 0

        for stock_id in selected_ids:
            qty_str = request.POST.get(f"qty_{stock_id}", "0")
            try:
                qty = int(qty_str)
            except ValueError:
                qty = 0
            if qty <= 0:
                continue

            try:
                src = Stock.objects.select_related('reference_article', 'reference_emplacement').get(id=stock_id)
            except Stock.DoesNotExist:
                continue

            # Validation quantité
            if qty > src.quantiter_dispo:
                messages.error(request, f"Quantité demandée ({qty}) supérieure au disponible ({src.quantiter_dispo}) pour l'article {src.reference_article}.")
                return redirect(f"{reverse('generer_lpn')}?emplacement={emplacement_id}")

            # ✅ Filtre destination standardisé selon les règles SAP WM (inclut LPN)
            dest_filters = _creer_filtre_destination(
                reference_article=src.reference_article,
                emplacement_dest=emplacement,
                n_lot=src.n_lot,
                dlc=src.dlc,
                lpn=new_lpn,
            )
            if Stock.objects.filter(**dest_filters).exists():
                dest = Stock.objects.get(**dest_filters)
                dest.quantiter_dispo += qty
            else:
                dest = Stock.objects.create(
                    reference_article=src.reference_article,
                    quantiter_dispo=qty,
                    quantite_reserver=0,
                    reference_emplacement=emplacement,
                    n_lot=src.n_lot,
                    dlc=src.dlc,
                    lpn=new_lpn,
                    observation=f'Génération LPN {new_lpn} depuis stock ID: {src.id}'
                )
            dest.save()

            # Diminuer la source
            src.quantiter_dispo -= qty
            src.observation = f'LPN {new_lpn}: sortie de {qty} unités'
            src.save()

            # Mouvement interne (TRANSFERT) pour traçabilité LPN
            MouvementStock.objects.create(
                article=dest.reference_article,
                reference_article=dest.reference_article.reference_article if dest.reference_article else '',
                designation_article=dest.reference_article.designation_article if dest.reference_article else '',
                famille_article=str(dest.reference_article.famille_article) if dest.reference_article and dest.reference_article.famille_article else '',
                rotation_type=getattr(dest.reference_article, 'rotation_type', '') if dest.reference_article else '',
                unite_mesure=getattr(dest.reference_article, 'unite_mesure', '') if dest.reference_article else '',
                tracabilite=getattr(dest.reference_article, 'tracabilite', '') if dest.reference_article else '',
                controle_lot_par_prevu=getattr(dest.reference_article, 'controle_lot_par_prevu', '') if dest.reference_article else '',
                dlc_type=getattr(dest.reference_article, 'dlc_type', '') if dest.reference_article else '',
                duree_vie_jours=getattr(dest.reference_article, 'duree_vie_jours', None) if dest.reference_article else None,
                n_lot=getattr(dest, 'n_lot', '') or '',
                dlc=getattr(dest, 'dlc', None),
                type_mouvement='TRANSFERT',
                quantite=qty,
                emplacement_code=str(dest.reference_emplacement) if dest.reference_emplacement else '',
                emplacement_source=str(src.reference_emplacement) if src.reference_emplacement else '',
                reference_transfert=str(uuid4()),
                lpn=new_lpn,
                user=request.user if request.user.is_authenticated else None,
            )
            created_count += 1

        if created_count == 0:
            messages.error(request, "Aucune ligne n'a été traitée.")
            return redirect(f"{reverse('generer_lpn')}?emplacement={emplacement_id}")

        messages.success(request, f"LPN {new_lpn} généré et affecté à {created_count} ligne(s).")
        return redirect('etat_stock')