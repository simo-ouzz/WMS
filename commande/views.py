from django.http import request,HttpResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.views import View   
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView  
from .models import Commande, ListCommande, Preparation
from django.urls import reverse
from .forms import CommandeForms, ArticleForms, PreparationForms,LivraisonForms,EmplacementForms
from django.contrib import messages
from django.http import HttpResponseRedirect, request
from master.models import Stock,Emplacement,Compte,Article,Fournisseur,MouvementStock,Famille
from django.http import FileResponse
import io
from .forms import UploadFileForm
import pandas as pd
import numpy as np
from datetime import datetime
from fpdf import FPDF

import numpy as np
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django_serverside_datatable.views import ServerSideDatatableView
from django.utils import timezone
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from django.db import transaction
from mobile.models import CommandeMobile, Detail_commandeMobile
import logging

logger = logging.getLogger(__name__)
# Create your views here.



# Commande
class CommandeView(LoginRequiredMixin,ListView):

    template_name = 'components/commande/commande-index.html'
    model = Commande
    ordering=['-date_created_commande']
  

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Liste de Commande"
        context['pageview'] = "Commande" 
        context['form'] = UploadFileForm()
        return context

class CommandeKPIDataView(LoginRequiredMixin, View):
    """Vue pour récupérer les données KPI des commandes"""
    
    def get(self, request, *args, **kwargs):
        try:
            # Calculer les KPI
            total_commandes = Commande.objects.count()
            en_preparation = Commande.objects.filter(
                Q(statut_commande='En Preparation') | Q(statut_commande='A Preparer')
            ).count()
            livrees = Commande.objects.filter(statut_commande='Livrer').count()
            a_preparer = Commande.objects.filter(statut_commande='A Preparer').count()
            
            # Calculer les quantités totales
            total_quantite = Commande.objects.aggregate(
                total=Sum('quantite')
            )['total'] or 0
            
            total_quantite_preparee = Commande.objects.aggregate(
                total=Sum('quantite_preparer')
            )['total'] or 0
            
            # Calculer le pourcentage de préparation
            pourcentage_preparation = 0
            if total_quantite > 0:
                pourcentage_preparation = round((total_quantite_preparee / total_quantite) * 100, 2)
            
            # Commandes en retard (date prévue dépassée)
            from datetime import date
            commandes_en_retard = Commande.objects.filter(
                Q(date_prevu_commande__lt=date.today()) & 
                ~Q(statut_commande='Livrer')
            ).count()
            
            # Répartition par statut
            statut_creer = Commande.objects.filter(statut_commande='Creer').count()
            statut_en_cours = Commande.objects.filter(statut_commande='En cours').count()
            statut_a_preparer = Commande.objects.filter(statut_commande='A Preparer').count()
            statut_en_preparation = Commande.objects.filter(statut_commande='En Preparation').count()
            statut_preparee = Commande.objects.filter(statut_commande='Preparer').count()
            statut_livraison = Commande.objects.filter(statut_commande='Livraison').count()
            statut_livrer = Commande.objects.filter(statut_commande='Livrer').count()
            statut_supprime = Commande.objects.filter(statut_commande='Suprimer').count()
            
            data = {
                'total_commandes': total_commandes,
                'en_preparation': en_preparation,
                'livrees': livrees,
                'a_preparer': a_preparer,
                'total_quantite': total_quantite,
                'total_quantite_preparee': total_quantite_preparee,
                'pourcentage_preparation': pourcentage_preparation,
                'commandes_en_retard': commandes_en_retard,
                # Répartition par statut
                'statut_creer': statut_creer,
                'statut_en_cours': statut_en_cours,
                'statut_a_preparer': statut_a_preparer,
                'statut_en_preparation': statut_en_preparation,
                'statut_preparee': statut_preparee,
                'statut_livraison': statut_livraison,
                'statut_livrer': statut_livrer,
                'statut_supprime': statut_supprime,
                'status': 'success'
            }
            
            return JsonResponse(data)
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

class Commande_list(ServerSideDatatableView):
    queryset = Commande.objects.all()

    columns = ['id','n_commande','n_commande_client','client__nom_fournisseur','date_created_commande','date_prevu_commande','date_chargement','sous_client','compte_commande__name_compte','quantite','quantite_preparer','statut_commande']

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        id_filter = self.request.GET.get('id')
        if id_filter:
            queryset = queryset.filter(id=id_filter)
        
        n_commande = self.request.GET.get('n_commande')
        if n_commande:
            queryset = queryset.filter(n_commande__icontains=n_commande)
        
        n_commande_client = self.request.GET.get('n_commande_client')
        if n_commande_client:
            queryset = queryset.filter(n_commande_client__icontains=n_commande_client)
        
        client = self.request.GET.get('client')
        if client:
            queryset = queryset.filter(client__nom_fournisseur__icontains=client)
        
        date_creation_debut = self.request.GET.get('date_creation_debut')
        if date_creation_debut:
            queryset = queryset.filter(date_created_commande__gte=date_creation_debut)
        
        date_creation_fin = self.request.GET.get('date_creation_fin')
        if date_creation_fin:
            queryset = queryset.filter(date_created_commande__lte=date_creation_fin)
        
        date_prevue_debut = self.request.GET.get('date_prevue_debut')
        if date_prevue_debut:
            queryset = queryset.filter(date_prevu_commande__gte=date_prevue_debut)
        
        date_prevue_fin = self.request.GET.get('date_prevue_fin')
        if date_prevue_fin:
            queryset = queryset.filter(date_prevu_commande__lte=date_prevue_fin)
        
        date_chargement_debut = self.request.GET.get('date_chargement_debut')
        if date_chargement_debut:
            queryset = queryset.filter(date_chargement__gte=date_chargement_debut)
        
        date_chargement_fin = self.request.GET.get('date_chargement_fin')
        if date_chargement_fin:
            queryset = queryset.filter(date_chargement__lte=date_chargement_fin)
        
        sous_client = self.request.GET.get('sous_client')
        if sous_client:
            queryset = queryset.filter(sous_client__icontains=sous_client)
        
        compte = self.request.GET.get('compte')
        if compte:
            queryset = queryset.filter(compte_commande__name_compte__icontains=compte)
        
        quantite_min = self.request.GET.get('quantite_min')
        if quantite_min:
            queryset = queryset.filter(quantite__gte=quantite_min)
        
        quantite_max = self.request.GET.get('quantite_max')
        if quantite_max:
            queryset = queryset.filter(quantite__lte=quantite_max)
        
        quantite_preparee_min = self.request.GET.get('quantite_preparee_min')
        if quantite_preparee_min:
            queryset = queryset.filter(quantite_preparer__gte=quantite_preparee_min)
        
        quantite_preparee_max = self.request.GET.get('quantite_preparee_max')
        if quantite_preparee_max:
            queryset = queryset.filter(quantite_preparer__lte=quantite_preparee_max)
        
        statut = self.request.GET.get('statut')
        if statut:
            queryset = queryset.filter(statut_commande=statut)
        
        return queryset

class NouvelleCommandeView(LoginRequiredMixin,CreateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = CommandeForms
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouvelle Commande"
        context['pageview'] = "Commande" 
        return context

    def form_valid(self, form):
        # La référence sera générée automatiquement par le signal pre_save
        response = super().form_valid(form)
        
        # Afficher un message de confirmation avec la référence
        messages.success(
            self.request,
            f"Commande créée avec succès. Référence : {self.object.n_commande}"
        )
        
        return response

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.object.pk })

def new_command(request):
    if request.method == 'POST':
        try:
            a = Commande.objects.get(id=int(request.POST['instance']))
            b = Article.objects.get(reference_article=request.POST['ref_ar'])
            
            # Récupérer le n_lot, s'il est présent dans la requête
            nlot_value = request.POST.get('nlot', '')

            new_command = ListCommande(
                reference_commande=a,
                reference_article=b,
                quantite_prevue=int(request.POST['quantite_prevue']),
                ecart=-int(request.POST['quantite_prevue']),
                observation=request.POST.get('observation', ''),
                nlot=nlot_value
            )
            new_command.save()
            
            # Retourner les données de l'article créé pour affichage
            from django.template.loader import render_to_string
            from commande.utils import get_total_stock_available
            
            # Calculer les informations de stock
            stock_info = get_total_stock_available(
                article=b,
                n_lot=nlot_value if nlot_value else None,
                commande_id=a.id
            )
            
            quantite_prevue = new_command.quantite_prevue or 0
            total_available = stock_info['total_available']
            is_sufficient = total_available >= quantite_prevue
            ecart_stock = quantite_prevue - total_available if not is_sufficient else 0
            
            # Préparer les données pour le template
            article_data = {
                'product': new_command,
                'object': a,
                'statut_commande': a.statut_commande,
                'item': {
                    'product': new_command,
                    'stock_available': total_available,
                    'is_sufficient': is_sufficient,
                    'ecart_stock': ecart_stock,
                    'has_stock': stock_info['has_stock']
                }
            }
            
            # Générer le HTML de la nouvelle ligne de table
            row_html = render_to_string('components/commande/partials/product_row.html', article_data, request=request)
            
            return JsonResponse({
                'success': True, 
                'message': 'Article ajouté avec succès',
                'product': {
                    'id': new_command.id,
                    'reference': b.reference_article,
                    'designation': b.designation_article,
                    'quantite_prevue': str(new_command.quantite_prevue),
                    'quantite_preparer': str(new_command.quantite_preparer or 0),
                    'nlot': str(new_command.nlot) if new_command.nlot else '',
                    'ecart': str(new_command.ecart),
                    'observation': str(new_command.observation) if new_command.observation else '',
                    'statut_article': new_command.statut_article,
                    'cod_bar1': b.cod_bar1 or '',
                },
                'row_html': row_html
            })
        except Commande.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Commande introuvable'}, status=404)
        except Article.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Article introuvable'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)

def update_command(request):
    if request.method == 'POST':
        a=ListCommande.objects.get(id=int(request.POST['list_commande_id']))
        b=Article.objects.get(reference_article=request.POST['ref_ar'])
        a.reference_article=b
        a.quantite_prevue= int(request.POST['quantite_prevue'])
        a.observation=request.POST['observation']
        a.ecart=int(request.POST['quantite_prevue'])-a.quantite_preparer
        a.save()
        succes='data saved successfaly'
    return HttpResponse(succes)
class CommandeDetail(LoginRequiredMixin,DetailView):
    template_name = 'components/commande/commande-detail.html'
    model = Commande
    def get_context_data(self, **kwargs):
        from commande.utils import get_total_stock_available
        
        context = super().get_context_data(**kwargs)
        product = ListCommande.objects.filter(reference_commande = self.kwargs['pk']).select_related('reference_article')
        reference_article = Article.objects.filter(statut_article='ACTIVER')
        
        # Enrichir chaque produit avec les données de disponibilité
        products_with_stock = []
        for p in product:
            stock_info = get_total_stock_available(
                article=p.reference_article,
                n_lot=p.nlot if p.nlot else None,
                commande_id=self.kwargs['pk']
            )
            
            # Calculer si le stock est suffisant
            quantite_prevue = p.quantite_prevue or 0
            total_available = stock_info['total_available']
            is_sufficient = total_available >= quantite_prevue
            ecart_stock = quantite_prevue - total_available if not is_sufficient else 0
            
            # Ajouter les informations de stock au produit
            products_with_stock.append({
                'product': p,
                'stock_available': total_available,
                'is_sufficient': is_sufficient,
                'ecart_stock': ecart_stock,
                'has_stock': stock_info['has_stock']
            })
        
        context["title"] = "Commande Detail"
        context['pageview'] = "Commande" 
        context['products'] = product  # Garder l'ancien pour compatibilité
        context['products_with_stock'] = products_with_stock  # Nouveau avec données de stock
        context['instance'] =  self.kwargs['pk']
        context['reference_article']=reference_article
        context['commande'] = context['object']  # Alias pour compatibilité avec le template
        
        # Ajouter la liste des utilisateurs PDA (profil MOBILE) pour la sélection
        try:
            pda_users = User.objects.filter(profile__user_type='MOBILE', is_active=True)
        except Exception:
            pda_users = User.objects.none()
        context['pda_users'] = pda_users
        
        # Vérifier si la commande a des articles nécessitant récolte série (statut commande = Preparer)
        has_articles_serie = False
        if context['object'].statut_commande == 'Preparer':
            has_articles_serie = ListCommande.objects.filter(
                reference_commande=self.kwargs['pk'],
                statut_article='Preparer',
                reference_article__n_serie=True
            ).exists()
        context['has_articles_serie'] = has_articles_serie
        
        # Statut PDA global pour la commande
        try:
            if context['object'].n_commande:
                cmd_mobile = CommandeMobile.objects.filter(reference_commande=context['object'].n_commande).first()
            else:
                cmd_mobile = None
        except Exception:
            cmd_mobile = None
        context['commande_mobile'] = cmd_mobile
        
        return context


@transaction.atomic
def commande_valider(request, id):
    """
    Valide une commande (passe de 'Creer' à 'En cours').
    Utilise la machine à états pour garantir la cohérence.
    """
    try:
        commande = get_object_or_404(Commande, id=id)
        
        logger.info(
            f"[VALIDER COMMANDE] Début validation commande {commande.id} "
            f"(user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
        )
        
        from mobile.utils import transition_statut, StatutMappingError
        
        transition_statut(
            commande,
            'En cours',
            date_field='date_statut_en_cours',
            validate=True,
            sync_related=False,
            user=request.user if request.user.is_authenticated else None
        )
        
        messages.success(request, 'Commande validée avec succès.')
        logger.info(f"[VALIDER COMMANDE] Commande {commande.id} validée avec succès")
        
    except StatutMappingError as e:
        messages.error(request, f"Erreur de validation : {str(e)}")
        logger.error(f"[VALIDER COMMANDE] Erreur pour commande {id}: {str(e)}")
    except Exception as e:
        messages.error(request, f"Erreur lors de la validation : {str(e)}")
        logger.error(f"[VALIDER COMMANDE] Erreur pour commande {id}: {str(e)}", exc_info=True)
    
    return redirect('commande_detail', id)

def commande_cloturer(request, id):
    file= Commande.objects.get(id=id)
    product_count = ListCommande.objects.filter(reference_commande=file.id, statut_article='Creer').count()
    if product_count == 0:


        liste_detail_commande = ListCommande.objects.filter(reference_commande=file.id, statut_article='Valider')
        for detail in liste_detail_commande :

            if detail.quantite_prevue > 0 :
                preparation = Preparation.objects.create()
                        
                preparation.reference_commande= detail.reference_commande
                preparation.reference_detail_commande = detail
                preparation.quantite_prevue = detail.quantite_prevue
                preparation.statut_preparation = 'NON DISPONIBLE'
                preparation.save()
                print('Ligne creer')
                print(f"Quantité prévue pour la préparation {preparation.reference_detail_commande.reference_article}: {preparation.quantite_prevue}")
                article = preparation.reference_detail_commande.reference_article
                
                # Fonction pour vérifier la traçabilité et filtrer les stocks
                def filter_stocks_by_traceability(article, stock_queryset, detail):
                    if article.tracabilite and 'LOT' in article.tracabilite.upper():
                        # Si l'article nécessite un numéro de lot, on ne prend que les stocks avec le même n_lot
                        if detail.nlot:
                            return stock_queryset.filter(n_lot=detail.nlot)
                        else:
                            # Si pas de nlot spécifié dans le détail, on prend tous les stocks avec un_ n_lot
                            return stock_queryset.exclude(n_lot__isnull=True).exclude(n_lot='')
                    return stock_queryset
                
                # Vérifier d'abord l'emplacement préféré avec traçabilité
                if Stock.objects.filter(reference_article=detail.reference_article,
                                      reference_emplacement=detail.reference_article.emplacement_preferer,
                                      reference_emplacement__statut_emplacement='ACTIVER').exists():
                    
                    stock_queryset = Stock.objects.filter(reference_article=detail.reference_article,
                                                        reference_emplacement=detail.reference_article.emplacement_preferer,
                                                        reference_emplacement__statut_emplacement='ACTIVER')
                    
                    # Filtrer selon la traçabilité
                    stock_queryset = filter_stocks_by_traceability(article, stock_queryset, detail)
                    
                    if stock_queryset.exists():
                        stock = stock_queryset.first()
                        nbr = Preparation.objects.filter(reference_commande=file.id, 
                                                       statut_preparation='DISPONIBLE',
                                                       reference_detail_commande__reference_article=detail.reference_article,
                                                       reference_stock=stock.id)
                        qte = sum(j.quantite_prevue for j in nbr)
                        
                        if preparation.quantite_prevue <= stock.quantiter_dispo - qte:
                            preparation.reference_emplacement = stock.reference_emplacement
                            preparation.statut_preparation = 'DISPONIBLE'
                            preparation.reference_stock = stock
                            preparation.save()
                            continue
                        elif stock.quantiter_dispo - qte > 0:
                            preparation2 = Preparation.objects.create()
                            preparation2.reference_commande = detail.reference_commande
                            preparation2.reference_detail_commande = detail
                            preparation2.reference_emplacement = stock.reference_emplacement
                            preparation2.statut_preparation = 'DISPONIBLE'
                            preparation.quantite_prevue = preparation.quantite_prevue - stock.quantiter_dispo + qte
                            preparation2.quantite_prevue = stock.quantiter_dispo - qte
                            preparation2.reference_stock = stock
                            preparation2.save()
                            preparation.save()

                # Vérifier les autres emplacements avec traçabilité
                if Stock.objects.filter(reference_article=detail.reference_article,
                                      reference_emplacement__statut_emplacement='ACTIVER').exists():
                    
                    excludes = ['Z.M', detail.reference_article.emplacement_preferer]
                    stock_queryset = Stock.objects.filter(reference_article=detail.reference_article,
                                                        reference_emplacement__statut_emplacement='ACTIVER').exclude(
                                                        reference_emplacement__reference_emplacement__in=excludes).order_by('-date_updated_article')
                    
                    # Filtrer selon la traçabilité
                    stock_queryset = filter_stocks_by_traceability(article, stock_queryset, detail)
                    
                    for stock in stock_queryset:
                        nbr = Preparation.objects.filter(reference_commande=file.id,
                                                       statut_preparation='DISPONIBLE',
                                                       reference_detail_commande__reference_article=detail.reference_article,
                                                       reference_stock=stock.id)
                        qte = sum(j.quantite_prevue for j in nbr)
                        
                        if preparation.quantite_prevue <= stock.quantiter_dispo - qte:
                            preparation.reference_emplacement = stock.reference_emplacement
                            preparation.statut_preparation = 'DISPONIBLE'
                            preparation.reference_stock = stock
                            preparation.save()
                            break
                        elif stock.quantiter_dispo - qte > 0:
                            preparation2 = Preparation.objects.create()
                            preparation2.reference_commande = detail.reference_commande
                            preparation2.reference_detail_commande = detail
                            preparation2.quantite_prevue = stock.quantiter_dispo - qte
                            preparation2.reference_emplacement = stock.reference_emplacement
                            preparation.quantite_prevue = preparation.quantite_prevue - stock.quantiter_dispo + qte
                            preparation2.statut_preparation = 'DISPONIBLE'
                            preparation2.reference_stock = stock
                            preparation2.save()
                            preparation.save()

                if preparation.quantite_prevue == 0:
                    preparation.delete()

        # Utiliser la machine à états pour la transition
        from mobile.utils import transition_statut
        try:
            transition_statut(
                file,
                'A Preparer',
                date_field='date_statut_a_preparer',
                validate=True,
                sync_related=False,
                user=request.user if request.user.is_authenticated else None
            )
            logger.info(f"[CLOTURER COMMANDE] Commande {file.id} passée en 'A Preparer'")
        except Exception as e:
            logger.error(f"[CLOTURER COMMANDE] Erreur transition statut pour commande {file.id}: {str(e)}")
            # Fallback sur méthode manuelle si la transition échoue
            file.statut_commande = 'A Preparer'
            file.date_statut_a_preparer = timezone.now()
            file.save()
    else:
        messages.warning(request, 'Merci de Valider tout les lignes Détail Commande!')
        return redirect('commande_detail',file.id)
    return redirect('commande_preparation',file.id)

def commande_delete(request, id):
    file= Commande.objects.get(id=id)
    file.statut_commande = 'Suprimer'
    file.date_statut_suprimer=timezone.now()
    file.save()
    return redirect('commande')

class CommandeUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = CommandeForms
    queryset = Commande.objects.all()
    
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Update Commande"
        context['pageview'] = "Commande" 
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Commande modifiée avec succès.')
        return response

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.kwargs['pk'] })

class ArticleCommandeCreate(LoginRequiredMixin,CreateView):
    template_name = 'components/commande/nouveaux-article.html'
    form_class = ArticleForms

    def form_valid(self, form):
        form.instance.reference_commande= Commande.objects.get(id=self.kwargs['article_id'])
        # Gérer le cas où quantite_prevue est None
        if form.instance.quantite_prevue is not None:
            form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        else:
            form.instance.ecart = form.instance.quantite_preparer or 0
        
        
        form.save()
        return super(ArticleCommandeCreate,self).form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouveaux Article"
        context['pageview'] = "Commande" 
        return context

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.kwargs['article_id'] })



class ArticleCommandeUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/nouveaux-article.html'
    form_class = ArticleForms
    queryset = ListCommande.objects.all()

    


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Update Article"
        context['pageview'] = "Commande" 
        return context
    
    def form_valid(self, form):
        # Gérer le cas où quantite_prevue est None
        if form.instance.quantite_prevue is not None:
            form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        else:
            form.instance.ecart = form.instance.quantite_preparer or 0
        form.save()
        return super(ArticleCommandeUpdate,self).form_valid(form)

    def get_success_url(self):
        commande = ListCommande.objects.get(id=self.kwargs['pk'])
        return reverse('commande_detail',kwargs={'pk': commande.reference_commande.id })



  
def update_view_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.statut_article = 'Valider'

    file.save()
    messages.success(request, 'Ligne validée avec succès.')
    return redirect('commande_detail',file.reference_commande.id)

def delete_view_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.statut_article = 'Suprimer'
    file.save()
    messages.success(request, 'Article supprimé avec succès.')
    return redirect('commande_detail',file.reference_commande.id)

def create_view_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.statut_article = 'Creer'
    file.save()
    return redirect('commande_detail',file.reference_commande.id)

def dupliquer_detail_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.pk = None
    file.save()
    return redirect('commande_detail',file.reference_commande.id)

def valider_detail_commande(request, id):
    
    details = ListCommande.objects.filter(reference_commande = id , statut_article = 'Creer'  )
    for detail in details :
        if detail.statut_article == 'Creer':
            detail.statut_article = 'Valider'
            detail.save()
    return redirect('commande_detail',id)


class CommandePreparation(LoginRequiredMixin,DetailView):
    template_name = 'components/commande/commande-preparation.html'
    model = Commande
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Récupérer les préparations avec optimisations
        preparations = Preparation.objects.filter(
            reference_commande=self.kwargs['pk']
        ).select_related(
            'reference_detail_commande__reference_article',
            'reference_emplacement',
            'reference_stock'
        )
        
        context["title"] = "Commande Detail"
        context['pageview'] = "Commande" 
        context['commande'] = context['object']  # Alias pour compatibilité avec le template
        
        # Ajouter la liste des utilisateurs PDA (profil MOBILE) pour la sélection
        try:
            pda_users = User.objects.filter(profile__user_type='MOBILE', is_active=True)
        except Exception:
            pda_users = User.objects.none()
        context['pda_users'] = pda_users
        
        # Statut PDA global pour la commande
        try:
            if context['object'].n_commande:
                cmd_mobile = CommandeMobile.objects.filter(
                    reference_commande=context['object'].n_commande
                ).first()
            else:
                cmd_mobile = None
        except Exception:
            cmd_mobile = None
        context['commande_mobile'] = cmd_mobile
        
        # Récupérer les Detail_commandeMobile associés séparément pour éviter l'erreur si la colonne preparation_id n'existe pas
        # Utiliser une correspondance par critères (commande, article, emplacement) au lieu de la relation directe
        detail_mobiles_dict = {}
        try:
            if context['object'].n_commande:
                # Récupérer tous les Detail_commandeMobile de cette commande avec optimisations
                detail_mobiles = Detail_commandeMobile.objects.filter(
                    commande__reference_commande=context['object'].n_commande
                ).select_related('user_pda', 'reference_article', 'reference_emplacement')
                
                # Créer un mapping par critères de correspondance (article + emplacement)
                # Convertir en liste pour éviter les requêtes multiples
                detail_mobiles_list = list(detail_mobiles)
                for prep in preparations:
                    if prep.reference_detail_commande and prep.reference_detail_commande.reference_article and prep.reference_emplacement:
                        for dm in detail_mobiles_list:
                            if (dm.reference_article == prep.reference_detail_commande.reference_article and
                                dm.reference_emplacement == prep.reference_emplacement):
                                detail_mobiles_dict[prep.id] = dm
                                break
        except Exception as e:
            logger.warning(f"[COMMANDE PREPARATION] Erreur lors de la récupération des Detail_commandeMobile: {e}")
        
        # Enrichir chaque préparation avec les données mobiles
        from mobile.utils import StatutMapping
        
        preparations_enriched = []
        # Ne pas initialiser les statuts à 0, on les ajoutera uniquement s'ils existent
        statuts_mobile_agreges = {
            'total': 0
        }
        preparateurs_pda_actifs = set()
        has_tasks_in_progress = False
        
        for preparation in preparations:
            # Initialiser les attributs mobiles
            preparation.mobile_status = None
            preparation.mobile_user = None
            preparation.mobile_start_date = None
            preparation.mobile_task_id = None
            preparation.is_synced = True
            preparation.sync_errors = []
            
            # Récupérer le Detail_commandeMobile associé depuis le dictionnaire pré-chargé
            detail_mobile = detail_mobiles_dict.get(preparation.id)
            
            # Fallback : essayer d'accéder via la relation si elle existe (après migration)
            if detail_mobile is None:
                try:
                    detail_mobile = getattr(preparation, 'detail_commande_mobile', None)
                except Exception:
                    detail_mobile = None
            
            if detail_mobile:
                # Enrichir avec les données mobiles
                preparation.mobile_status = detail_mobile.statut_detail_commande
                preparation.mobile_user = detail_mobile.user_pda
                preparation.mobile_start_date = detail_mobile.date_statut_en_attente  # Workflow direct : pas de date_statut_en_cours
                preparation.mobile_task_id = detail_mobile.id
                
                # Compter les statuts mobiles
                if detail_mobile.statut_detail_commande:
                    # Utiliser la clé exacte du statut pour le comptage
                    statut_key = detail_mobile.statut_detail_commande
                    # Initialiser la clé si elle n'existe pas
                    if statut_key not in statuts_mobile_agreges:
                        statuts_mobile_agreges[statut_key] = 0
                    statuts_mobile_agreges[statut_key] += 1
                    statuts_mobile_agreges['total'] += 1
                
                # Collecter les préparateurs PDA actifs
                if detail_mobile.user_pda:
                    preparateurs_pda_actifs.add(detail_mobile.user_pda)
                
                # Note: Workflow direct - pas de statut "En cours" pour Detail_commandeMobile
                # has_tasks_in_progress n'est plus utilisé (statut "En cours" supprimé)
                
                # Vérifier la cohérence de synchronisation (affichage uniquement, pas de correction automatique)
                is_consistent, errors = StatutMapping.validate_sync_consistency(
                    detail_mobile, preparation
                )
                preparation.is_synced = is_consistent
                preparation.sync_errors = errors
                
                if not is_consistent:
                    logger.warning(
                        f"[COMMANDE PREPARATION] Incohérence détectée pour préparation {preparation.id}: {errors}"
                    )
                    # Note: La correction se fera lors de la validation en masse depuis le web
            
            preparations_enriched.append(preparation)
        
        context['products'] = preparations_enriched
        context['statuts_mobile_agreges'] = statuts_mobile_agreges
        context['preparateurs_pda_actifs'] = list(preparateurs_pda_actifs)
        context['has_tasks_in_progress'] = has_tasks_in_progress
        
        # Statistiques globales pour affichage (toujours initialisées, même si commande_mobile n'existe pas)
        total_tasks = statuts_mobile_agreges.get('total', 0)
        en_attente = statuts_mobile_agreges.get('En attente', 0)
        en_cours = statuts_mobile_agreges.get('En cours', 0)
        preparer = statuts_mobile_agreges.get('Preparer', 0)
        
        # Calculer le pourcentage de complétion (comme sur rangement)
        percent_done = (preparer / total_tasks * 100) if total_tasks > 0 else 0
        
        context['mobile_stats'] = {
            'total_tasks': total_tasks,
            'en_attente': en_attente,
            'en_cours': en_cours,
            'preparer': preparer,
            'preparateurs_count': len(preparateurs_pda_actifs),
            'percent_done': round(percent_done, 1),
        }
        
        # Compter les préparations en statut 'PREPARATION' pour afficher le bouton "Valider toutes"
        has_preparations_to_validate = any(
            prep.statut_preparation == 'PREPARATION' 
            for prep in preparations_enriched
        )
        context['has_preparations_to_validate'] = has_preparations_to_validate
        
        logger.debug(
            f"[COMMANDE PREPARATION] Commande {context['object'].id}: "
            f"{len(preparations_enriched)} préparation(s), "
            f"{statuts_mobile_agreges['total']} tâche(s) mobile(s), "
            f"{len(preparateurs_pda_actifs)} préparateur(s) PDA actif(s), "
            f"{'avec' if has_preparations_to_validate else 'sans'} préparations à valider"
        )
        
        return context


class CommandeRecolteSerie(LoginRequiredMixin,DetailView):
    """
    Vue pour la récolte des numéros de série
    Similaire à CommandePreparation mais pour la récolte série
    """
    template_name = 'components/commande/commande-recolte-serie.html'
    model = Commande
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Récupérer les lignes de commande nécessitant récolte série
        from commande.models import ListCommande
        from mobile.models import RecolteSerieMobile, Detail_recolteSerieMobile
        
        list_commandes_serie = ListCommande.objects.filter(
            reference_commande=self.kwargs['pk'],
            statut_article='Preparer',
            reference_article__n_serie=True
        ).select_related('reference_article')
        
        context["title"] = "Récolte Numéros de Série"
        context['pageview'] = "Commande" 
        context['commande'] = context['object']
        context['list_commandes_serie'] = list_commandes_serie
        
        # Ajouter la liste des utilisateurs PDA (profil MOBILE) pour la sélection
        try:
            pda_users = User.objects.filter(profile__user_type='MOBILE', is_active=True)
        except Exception:
            pda_users = User.objects.none()
        context['pda_users'] = pda_users
        
        # Statut PDA global pour la récolte série
        try:
            recolte_serie_mobile = RecolteSerieMobile.objects.filter(
                commande_web=context['object']
            ).first()
        except Exception:
            recolte_serie_mobile = None
        context['recolte_serie_mobile'] = recolte_serie_mobile
        
        # Récupérer les Detail_recolteSerieMobile associés
        detail_recoltes_dict = {}
        statuts_mobile_agreges = {
            'total': 0
        }
        recolteurs_pda_actifs = set()
        
        try:
            if recolte_serie_mobile:
                detail_recoltes = Detail_recolteSerieMobile.objects.filter(
                    recolte_serie=recolte_serie_mobile
                ).select_related('user_pda', 'reference_article', 'list_commande')
                
                detail_recoltes_list = list(detail_recoltes)
                for list_commande in list_commandes_serie:
                    for dr in detail_recoltes_list:
                        if dr.list_commande == list_commande:
                            detail_recoltes_dict[list_commande.id] = dr
                            break
        except Exception as e:
            logger.warning(f"[COMMANDE RECOLTE SERIE] Erreur lors de la récupération des Detail_recolteSerieMobile: {e}")
        
        # Enrichir chaque ligne de commande avec les données mobiles
        list_commandes_enriched = []
        
        for list_commande in list_commandes_serie:
            # Initialiser les attributs mobiles
            list_commande.mobile_status = None
            list_commande.mobile_user = None
            list_commande.mobile_start_date = None
            list_commande.mobile_task_id = None
            list_commande.quantite_recoltee = 0
            list_commande.quantite_a_recolter = list_commande.quantite_preparer or 0
            list_commande.reste_a_recolter = list_commande.quantite_preparer or 0
            
            # Récupérer le Detail_recolteSerieMobile associé
            detail_recolte = detail_recoltes_dict.get(list_commande.id)
            
            if detail_recolte:
                # Déterminer le statut affiché : si des scans ont été effectués mais pas encore validé, afficher "En cours"
                if detail_recolte.statut_recolte == 'En attente' and (detail_recolte.quantite_recoltee or 0) > 0:
                    list_commande.mobile_status = 'En cours'  # Statut virtuel pour l'affichage
                else:
                    list_commande.mobile_status = detail_recolte.statut_recolte
                
                list_commande.mobile_user = detail_recolte.user_pda
                list_commande.mobile_start_date = detail_recolte.date_statut_en_attente
                list_commande.mobile_task_id = detail_recolte.id
                list_commande.quantite_recoltee = detail_recolte.quantite_recoltee or 0
                list_commande.quantite_a_recolter = detail_recolte.quantite_a_recolter or 0
                list_commande.reste_a_recolter = (detail_recolte.quantite_a_recolter or 0) - (detail_recolte.quantite_recoltee or 0)
                
                # Compter les statuts mobiles (utiliser le statut réel pour les statistiques)
                statut_reel = detail_recolte.statut_recolte
                if statut_reel:
                    # Pour les statistiques, compter "En attente" avec scans comme "En cours"
                    if statut_reel == 'En attente' and (detail_recolte.quantite_recoltee or 0) > 0:
                        statut_key = 'En cours'
                    else:
                        statut_key = statut_reel
                    
                    if statut_key not in statuts_mobile_agreges:
                        statuts_mobile_agreges[statut_key] = 0
                    statuts_mobile_agreges[statut_key] += 1
                    statuts_mobile_agreges['total'] += 1
                
                # Collecter les récolteurs PDA actifs
                if detail_recolte.user_pda:
                    recolteurs_pda_actifs.add(detail_recolte.user_pda)
            
            list_commandes_enriched.append(list_commande)
        
        context['list_commandes_enriched'] = list_commandes_enriched
        context['statuts_mobile_agreges'] = statuts_mobile_agreges
        context['recolteurs_pda_actifs'] = list(recolteurs_pda_actifs)
        
        # Statistiques globales pour affichage
        total_tasks = statuts_mobile_agreges.get('total', 0)
        en_attente = statuts_mobile_agreges.get('En attente', 0)
        en_cours = statuts_mobile_agreges.get('En cours', 0)
        recolter = statuts_mobile_agreges.get('Recolter', 0)
        
        # Calculer le pourcentage de complétion
        percent_done = (recolter / total_tasks * 100) if total_tasks > 0 else 0
        
        context['mobile_stats'] = {
            'total_tasks': total_tasks,
            'en_attente': en_attente,
            'en_cours': en_cours,
            'recolter': recolter,
            'recolteurs_count': len(recolteurs_pda_actifs),
            'percent_done': round(percent_done, 1),
        }
        
        logger.debug(
            f"[COMMANDE RECOLTE SERIE] Commande {context['object'].id}: "
            f"{len(list_commandes_enriched)} ligne(s) nécessitant récolte série, "
            f"{statuts_mobile_agreges['total']} tâche(s) mobile(s), "
            f"{len(recolteurs_pda_actifs)} récolteur(s) PDA actif(s)"
        )
        
        return context


class ListeNumerosSerieCommande(LoginRequiredMixin, DetailView):
    """
    Vue pour afficher la liste des numéros de série récoltés pour une commande
    """
    template_name = 'components/commande/liste-numeros-serie-commande.html'
    model = Commande
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Récupérer tous les numéros de série récoltés pour cette commande
        from master.models import NumeroSerie
        
        numeros_serie = NumeroSerie.objects.filter(
            commande_preparee=self.kwargs['pk']
        ).select_related(
            'reference_article',
            'user_creation',
            'list_commande'
        ).order_by('-date_creation', 'reference_article__reference_article', 'numero_serie')
        
        context["title"] = "Liste Numéros de Série Récoltés"
        context['pageview'] = "Commande"
        context['commande'] = context['object']
        context['numeros_serie'] = numeros_serie
        context['total_numeros'] = numeros_serie.count()
        
        # Statistiques par article
        stats_par_article = {}
        for ns in numeros_serie:
            ref_article = ns.reference_article.reference_article if ns.reference_article else "N/A"
            if ref_article not in stats_par_article:
                stats_par_article[ref_article] = {
                    'count': 0,
                    'designation': ns.reference_article.designation_article if ns.reference_article else "N/A"
                }
            stats_par_article[ref_article]['count'] += 1
        
        context['stats_par_article'] = stats_par_article
        
        logger.debug(
            f"[LISTE NUMEROS SERIE] Commande {context['object'].id}: "
            f"{context['total_numeros']} numéro(s) de série récolté(s)"
        )
        
        return context


@transaction.atomic
def lancer_preparation(request, id):
    """
    Lance la préparation d'une commande.
    - Vérifie la disponibilité du stock
    - Passe les préparations DISPONIBLE en PREPARATION
    - Réserve le stock
    - Valide que toutes les préparations ont bien été mises à jour
    """
    logger.info(
        f"[LANCER PREPARATION] Début du lancement de préparation pour commande {id} "
        f"(user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
    )
    
    file = Commande.objects.get(id=id)
    
    # Récupérer toutes les préparations DISPONIBLE
    preparations_disponible = Preparation.objects.filter(
        reference_commande=id,
        statut_preparation='DISPONIBLE'
    ).select_related('reference_stock', 'reference_detail_commande__reference_article', 'reference_emplacement')
    
    logger.debug(
        f"[LANCER PREPARATION] Commande {id}: {preparations_disponible.count()} préparation(s) DISPONIBLE trouvée(s)"
    )
    
    if not preparations_disponible.exists():
        logger.warning(f"[LANCER PREPARATION] Commande {id}: Aucune préparation disponible à lancer")
        messages.warning(request, 'Aucune préparation disponible à lancer.')
        return redirect('commande_preparation', file.id)
    
    # Première passe : vérification de disponibilité avec verrous
    errors = []
    preparations_to_update = []
    
    for preparation in preparations_disponible:
        # Verrouiller le stock pour éviter les race conditions
        try:
            stock = Stock.objects.select_for_update().get(id=preparation.reference_stock.id)
            
            if stock.quantiter_dispo < preparation.quantite_prevue:
                errors.append({
                    'preparation': preparation,
                    'article': preparation.reference_detail_commande.reference_article,
                    'emplacement': preparation.reference_emplacement,
                    'quantite_prevue': preparation.quantite_prevue,
                    'quantite_dispo': stock.quantiter_dispo
                })
            else:
                preparations_to_update.append((preparation, stock))
        except Stock.DoesNotExist:
            errors.append({
                'preparation': preparation,
                'article': preparation.reference_detail_commande.reference_article,
                'emplacement': preparation.reference_emplacement,
                'error': 'Stock introuvable'
            })
    
    # Si des erreurs sont détectées, afficher les messages et arrêter
    if errors:
        logger.error(
            f"[LANCER PREPARATION] Commande {id}: {len(errors)} erreur(s) détectée(s) lors de la vérification de disponibilité"
        )
        for error in errors:
            if 'error' in error:
                error_msg = (
                    f"Erreur pour l'article {error['article']} sur l'emplacement {error['emplacement']}: "
                    f"{error['error']}"
                )
                messages.error(request, error_msg)
                logger.error(
                    f"[LANCER PREPARATION] Commande {id}: {error_msg} "
                    f"(Preparation ID: {error['preparation'].id})"
                )
            else:
                error_msg = (
                    f"Référence article ({error['article']}) : quantité demandée ({error['quantite_prevue']}) "
                    f"supérieure à la quantité disponible ({error['quantite_dispo']}) sur l'emplacement {error['emplacement']}"
                )
                messages.error(request, error_msg)
                logger.error(
                    f"[LANCER PREPARATION] Commande {id}: {error_msg} "
                    f"(Preparation ID: {error['preparation'].id})"
                )
        return redirect('commande_preparation', file.id)
    
    # Si aucune préparation ne peut être mise à jour, arrêter
    if not preparations_to_update:
        logger.warning(
            f"[LANCER PREPARATION] Commande {id}: Aucune préparation ne peut être mise à jour "
            f"(toutes ont des problèmes de disponibilité)"
        )
        messages.warning(request, 'Aucune préparation ne peut être lancée (problèmes de disponibilité).')
        return redirect('commande_preparation', file.id)
    
    logger.info(
        f"[LANCER PREPARATION] Commande {id}: {len(preparations_to_update)} préparation(s) prête(s) à être mise(s) à jour"
    )
    
    # Deuxième passe : mise à jour avec verrous et validation
    preparations_updated = []
    preparations_failed = []
    
    for preparation, stock in preparations_to_update:
        # Re-vérifier le statut et le stock (peut avoir changé entre les deux passes)
        preparation.refresh_from_db()
        stock.refresh_from_db()
        
        if preparation.statut_preparation != 'DISPONIBLE':
            # La préparation a déjà été modifiée, la sauter
            logger.warning(
                f"[LANCER PREPARATION] Preparation {preparation.id} n'est plus en DISPONIBLE "
                f"(statut actuel: {preparation.statut_preparation})"
            )
            continue
        
        if stock.quantiter_dispo >= preparation.quantite_prevue:
            try:
                # Mettre à jour la préparation
                preparation.quantite_preparer = preparation.quantite_prevue
                # Utiliser la machine à états pour la transition
                from mobile.utils import transition_statut
                try:
                    transition_statut(
                        preparation,
                        'PREPARATION',
                        validate=True,
                        sync_related=False,
                        user=request.user if request.user.is_authenticated else None
                    )
                except Exception:
                    # Fallback si la transition échoue
                    preparation.statut_preparation = 'PREPARATION'
                    preparation.save()
                
                # Mettre à jour le stock
                stock.quantiter_dispo = stock.quantiter_dispo - preparation.quantite_prevue
                stock.quantite_reserver = stock.quantite_reserver + preparation.quantite_prevue
                stock.observation = (
                    f'reservation de stock de : {preparation.quantite_prevue} '
                    f'(commande : {file.n_commande}, ID preparation : {preparation.id})'
                )
                
                stock.save()
                preparation.save()
                preparations_updated.append(preparation)
                
                logger.info(
                    f"[LANCER PREPARATION] Preparation {preparation.id} passée en PREPARATION "
                    f"(commande {file.n_commande})"
                )
            except Exception as e:
                logger.error(
                    f"[LANCER PREPARATION] Erreur lors de la mise à jour de Preparation {preparation.id}: {str(e)}"
                )
                preparations_failed.append({
                    'preparation': preparation,
                    'error': str(e)
                })
        else:
            # Le stock a changé entre les deux passes
            preparations_failed.append({
                'preparation': preparation,
                'article': preparation.reference_detail_commande.reference_article,
                'emplacement': preparation.reference_emplacement,
                'quantite_prevue': preparation.quantite_prevue,
                'quantite_dispo': stock.quantiter_dispo,
                'error': 'Stock insuffisant'
            })
    
    # Validation finale : vérifier que toutes les préparations DISPONIBLE ont bien été mises à jour
    preparations_restantes = Preparation.objects.filter(
        reference_commande=id,
        statut_preparation='DISPONIBLE'
    ).count()
    
    if preparations_restantes > 0 or preparations_failed:
        # Certaines préparations n'ont pas pu être mises à jour
        # Forcer le rollback de la transaction pour annuler toutes les modifications
        transaction.set_rollback(True)
        
        error_msg = (
            f"Erreur : {preparations_restantes} préparation(s) n'ont pas pu être passées en PREPARATION. "
            f"Le lancement a été annulé pour éviter les incohérences. Toutes les modifications ont été annulées."
        )
        messages.error(request, error_msg)
        
        # Afficher les détails des échecs
        if preparations_failed:
            messages.error(request, "Détails des erreurs :")
            for failed in preparations_failed:
                if 'article' in failed:
                    messages.error(
                        request,
                        f"- Article {failed['article']} (emplacement {failed['emplacement']}): "
                        f"{failed.get('error', 'Erreur inconnue')}"
                    )
                else:
                    messages.error(
                        request,
                        f"- Préparation ID {failed['preparation'].id}: {failed.get('error', 'Erreur inconnue')}"
                    )
        
        logger.error(
            f"[LANCER PREPARATION] Échec partiel pour commande {file.id}: "
            f"{preparations_restantes} préparation(s) restante(s) en DISPONIBLE, "
            f"{len(preparations_failed)} échec(s) détecté(s). Rollback effectué."
        )
        return redirect('commande_preparation', file.id)
    
    # Toutes les préparations ont été mises à jour avec succès
    # Mettre à jour le statut de la commande
    from mobile.utils import transition_statut
    try:
        transition_statut(
            file,
            'En Preparation',
            date_field='date_statut_en_preparation',
            validate=True,
            sync_related=False,
            user=request.user if request.user.is_authenticated else None
        )
        logger.info(f"[LANCER PREPARATION] Commande {file.id} passée en 'En Preparation'")
    except Exception as e:
        logger.error(f"[LANCER PREPARATION] Erreur transition statut pour commande {file.id}: {str(e)}")
        # Fallback sur méthode manuelle si la transition échoue
        file.statut_commande = 'En Preparation'
        file.date_statut_en_preparation = timezone.now()
        file.save()
    
    # Traiter les préparations NON DISPONIBLE
    preparations_non_disponible = Preparation.objects.filter(
        reference_commande=id,
        statut_preparation='NON DISPONIBLE'
    )
    for preparation in preparations_non_disponible:
        preparation.quantite_preparer = 0
        preparation.ecart = -preparation.quantite_prevue if preparation.quantite_prevue else 0
        preparation.save()
    
    # Message de succès
    success_msg = (
        f"Préparation lancée avec succès. "
        f"{len(preparations_updated)} préparation(s) passée(s) en PREPARATION."
    )
    messages.success(request, success_msg)
    
    logger.info(
        f"[LANCER PREPARATION] Commande {file.id} lancée avec succès: "
        f"{len(preparations_updated)} préparation(s) mise(s) à jour, "
        f"statut commande: {file.statut_commande}, "
        f"date: {file.date_statut_en_preparation}"
    )
    
    return redirect('commande_preparation', file.id)


@require_POST
def lancer_preparation_pda(request, id):
    """Crée les tâches PDA à partir d'une commande en préparation et les assigne à un utilisateur PDA."""
    commande = get_object_or_404(Commande, id=id)
    pda_user_id = request.POST.get('pda_user_id')
    user = get_object_or_404(User, id=pda_user_id) if pda_user_id else None

    # Vérifier que la commande est en préparation
    if commande.statut_commande != 'En Preparation':
        messages.error(request, 'La commande doit être en statut "En Preparation" pour être lancée sur PDA.')
        return redirect('commande_detail', commande.id)

    # Synchroniser/Créer l'entête CommandeMobile
    cmd_mobile, created = CommandeMobile.objects.get_or_create(
        reference_commande=commande.n_commande,
        defaults={
            'client': str(getattr(commande.client, 'nom_fournisseur', '') or ''),
        }
    )
    # Mettre l'entête en "En attente" au lancement depuis le web
    if cmd_mobile.statut_commande is None:
        cmd_mobile.statut_commande = 'En attente'
        cmd_mobile.date_statut_en_attente = timezone.now()
        cmd_mobile.save(update_fields=['statut_commande', 'date_statut_en_attente'])
    elif cmd_mobile.statut_commande == 'En attente' and not cmd_mobile.date_statut_en_attente:
        cmd_mobile.date_statut_en_attente = timezone.now()
        cmd_mobile.save(update_fields=['date_statut_en_attente'])
    
    # Synchroniser le statut après création des détails
    from mobile.utils import sync_commande_mobile_status
    sync_commande_mobile_status(cmd_mobile)

    # Créer les lignes Detail_commandeMobile depuis les préparations à traiter
    # Seulement les préparations avec statut "PREPARATION" (pas "DISPONIBLE")
    preparations = Preparation.objects.filter(
        reference_commande=commande, 
        statut_preparation='PREPARATION'
    ).select_related('reference_detail_commande__reference_article', 'reference_emplacement')
    
    # Compteurs pour le feedback détaillé
    tasks_created = 0
    tasks_skipped = []
    tasks_failed = []
    
    logger.info(
        f"[LANCER PREPARATION PDA] Commande {commande.id}: "
        f"{preparations.count()} préparation(s) en PREPARATION à traiter"
    )
    
    for prep in preparations:
        try:
            # Vérifier si une tâche existe déjà
            existing_task = Detail_commandeMobile.objects.filter(
                commande=cmd_mobile,
                reference_article=prep.reference_detail_commande.reference_article,
                reference_emplacement=prep.reference_emplacement,
            ).first()
            
            if existing_task:
                # Tâche déjà existante
                reason = f"Tâche déjà existante (ID: {existing_task.id}, statut: {existing_task.statut_detail_commande})"
                tasks_skipped.append({
                    'preparation': prep,
                    'existing_task': existing_task,
                    'reason': reason
                })
                logger.debug(
                    f"[LANCER PREPARATION PDA] Préparation {prep.id} sautée: {reason}"
                )
                continue
            
            # Vérifier que les données nécessaires sont présentes
            if not prep.reference_detail_commande or not prep.reference_detail_commande.reference_article:
                error_msg = "Référence article manquante"
                tasks_failed.append({
                    'preparation': prep,
                    'error': error_msg
                })
                logger.error(
                    f"[LANCER PREPARATION PDA] Préparation {prep.id}: {error_msg}"
                )
                continue
            
            if not prep.reference_emplacement:
                error_msg = "Emplacement manquant"
                tasks_failed.append({
                    'preparation': prep,
                    'error': error_msg
                })
                logger.error(
                    f"[LANCER PREPARATION PDA] Préparation {prep.id}: {error_msg}"
                )
                continue
            
            # Récupérer le n_lot depuis le détail de commande si disponible
            n_lot_value = None
            if hasattr(prep.reference_detail_commande, 'nlot') and prep.reference_detail_commande.nlot:
                n_lot_value = prep.reference_detail_commande.nlot
            
            # Créer la tâche mobile
            detail_mobile = Detail_commandeMobile.objects.create(
                commande=cmd_mobile,
                preparation=prep,  # Lier directement la préparation
                reference_article=prep.reference_detail_commande.reference_article,
                reference_emplacement=prep.reference_emplacement,
                quantite_a_preparer=prep.quantite_prevue or 0,
                quantite_preparer=0,
                n_lot=n_lot_value,
            )
            
            # Statut initial des tâches en "En attente"
            if detail_mobile.statut_detail_commande is None:
                detail_mobile.statut_detail_commande = 'En attente'
                detail_mobile.date_statut_en_attente = timezone.now()
                detail_mobile.save(update_fields=['statut_detail_commande', 'date_statut_en_attente'])
            
            # Assigner l'utilisateur PDA si fourni
            if user:
                detail_mobile.user_pda = user
                detail_mobile.save(update_fields=['user_pda'])
            
            tasks_created += 1
            logger.info(
                f"[LANCER PREPARATION PDA] Tâche créée: Detail_commandeMobile {detail_mobile.id} "
                f"pour préparation {prep.id} (article: {prep.reference_detail_commande.reference_article})"
            )
            
        except Exception as e:
            # Gérer les erreurs de création
            error_msg = str(e)
            tasks_failed.append({
                'preparation': prep,
                'error': error_msg
            })
            logger.error(
                f"[LANCER PREPARATION PDA] Erreur lors de la création de la tâche pour préparation {prep.id}: {error_msg}",
                exc_info=True
            )
    
    # Messages détaillés pour l'utilisateur
    if tasks_created > 0:
        messages.success(
            request,
            f'{tasks_created} tâche(s) PDA créée(s) avec succès.'
        )
    
    if tasks_skipped:
        skipped_count = len(tasks_skipped)
        messages.info(
            request,
            f'{skipped_count} tâche(s) déjà existante(s) et non modifiée(s).'
        )
        # Log détaillé des tâches sautées
        for skipped in tasks_skipped[:5]:  # Limiter à 5 pour ne pas surcharger les logs
            logger.debug(
                f"[LANCER PREPARATION PDA] Tâche sautée - Préparation {skipped['preparation'].id}: "
                f"{skipped['reason']}"
            )
    
    if tasks_failed:
        failed_count = len(tasks_failed)
        messages.error(
            request,
            f'{failed_count} tâche(s) n\'ont pas pu être créée(s). '
            f'Vérifiez les logs pour plus de détails.'
        )
        # Log détaillé des erreurs
        for failed in tasks_failed:
            article_ref = (
                failed['preparation'].reference_detail_commande.reference_article
                if failed['preparation'].reference_detail_commande
                else 'N/A'
            )
            logger.error(
                f"[LANCER PREPARATION PDA] Échec création - Préparation {failed['preparation'].id} "
                f"(article: {article_ref}): {failed['error']}"
            )
    
    # Message récapitulatif dans les logs
    logger.info(
        f"[LANCER PREPARATION PDA] Commande {commande.id} - Résumé: "
        f"{tasks_created} créée(s), {len(tasks_skipped)} sautée(s), {len(tasks_failed)} échouée(s)"
    )
    
    return redirect('commande_preparation', commande.id)


@require_POST
@transaction.atomic
def lancer_recolte_serie_pda(request, id):
    """
    Crée les tâches PDA de récolte série à partir d'une commande en Livraison.
    Similaire à lancer_preparation_pda mais pour la récolte de numéros de série
    """
    from mobile.models import RecolteSerieMobile, Detail_recolteSerieMobile
    from commande.models import Commande, ListCommande
    from django.utils import timezone
    from django.contrib import messages
    import logging

    logger = logging.getLogger(__name__)

    commande = get_object_or_404(Commande, id=id)
    pda_user_id = request.POST.get('pda_user_id')
    user = get_object_or_404(User, id=pda_user_id) if pda_user_id else None

    if commande.statut_commande != 'Preparer':
        messages.error(request, 'La commande doit être en statut "Preparer" pour lancer la récolte série sur PDA.')
        return redirect('commande_detail', commande.id)

    # Créer l'en-tête RecolteSerieMobile (SÉPARÉ de CommandeMobile)
    recolte_serie, created = RecolteSerieMobile.objects.get_or_create(
        reference_commande=commande.n_commande,
        defaults={
            'commande_web': commande,
            'client': str(getattr(commande.client, 'nom_fournisseur', '') or ''),
            'statut_recolte': 'En attente',
            'date_statut_en_attente': timezone.now()
        }
    )

    if not created and recolte_serie.statut_recolte == 'Cloturer':
        messages.warning(request, f'La récolte série pour la commande {commande.n_commande} est déjà clôturée.')
        return redirect('commande_detail', commande.id)

    # Récupérer les lignes de commande nécessitant récolte série
    list_commandes_serie = ListCommande.objects.filter(
        reference_commande=commande,
        statut_article='Preparer',
        reference_article__n_serie=True
    ).select_related('reference_article')

    if not list_commandes_serie.exists():
        messages.warning(request, 'Aucune ligne de commande ne nécessite de récolte de numéros de série.')
        return redirect('commande_detail', commande.id)

    tasks_created = 0
    tasks_failed = []

    for list_commande in list_commandes_serie:
        existing_task = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            list_commande=list_commande
        ).first()

        if existing_task:
            logger.info(f"[LANCER RECOLTE SERIE PDA] Tâche existe déjà: Detail_recolteSerieMobile {existing_task.id}")
            continue

        try:
            detail_recolte = Detail_recolteSerieMobile.objects.create(
                recolte_serie=recolte_serie,
                list_commande=list_commande,
                reference_article=list_commande.reference_article,
                quantite_a_recolter=list_commande.quantite_preparer or 0,
                quantite_recoltee=0,
                n_lot=list_commande.nlot if hasattr(list_commande, 'nlot') and list_commande.nlot else None,
                statut_recolte='En attente',
                date_statut_en_attente=timezone.now()
            )

            if user:
                detail_recolte.user_pda = user
                detail_recolte.save(update_fields=['user_pda'])

            tasks_created += 1
            logger.info(
                f"[LANCER RECOLTE SERIE PDA] Tâche créée: Detail_recolteSerieMobile {detail_recolte.id} "
                f"pour article {list_commande.reference_article.reference_article}"
            )
        except Exception as e:
            logger.error(f"[LANCER RECOLTE SERIE PDA] Erreur création tâche: {str(e)}")
            tasks_failed.append({
                'list_commande': list_commande,
                'error': str(e)
            })

    if tasks_created > 0:
        messages.success(request, f'{tasks_created} tâche(s) de récolte série créée(s) sur PDA.')
        if recolte_serie.statut_recolte == 'En attente':
            recolte_serie.statut_recolte = 'En cours'
            recolte_serie.date_statut_en_cours = timezone.now()
            recolte_serie.save(update_fields=['statut_recolte', 'date_statut_en_cours'])
    if tasks_failed:
        error_messages = [f"Article {tf['list_commande'].reference_article.reference_article}: {tf['error']}" for tf in tasks_failed]
        messages.error(request, f"Erreur(s) lors de la création de tâches: {'; '.join(error_messages)}")

    return redirect('commande_recolte_serie', commande.id)


class ArticlePreparationUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/nouveaux-article.html'
    form_class = PreparationForms
    queryset = Preparation.objects.all()

    


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Update Article Preparation"
        context['pageview'] = "Preparation" 
        return context
    
    def form_valid(self, form):
        # Validation de cohérence : quantite_preparer ≤ quantite_prevue
        if form.instance.quantite_prevue is not None and form.instance.quantite_preparer > form.instance.quantite_prevue:
            messages.error(
                self.request,
                f"Erreur de validation : La quantité préparée ({form.instance.quantite_preparer}) "
                f"ne peut pas dépasser la quantité prévue ({form.instance.quantite_prevue})"
            )
            return self.form_invalid(form)
        
        # Gérer le cas où quantite_prevue est None
        if form.instance.quantite_prevue is not None:
            form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        else:
            form.instance.ecart = form.instance.quantite_preparer or 0
        form.save()
        return super(ArticlePreparationUpdate,self).form_valid(form)

    def get_success_url(self):
        commande = Preparation.objects.get(id=self.kwargs['pk'])
        return reverse('commande_preparation',kwargs={'pk': commande.reference_commande.id })


@transaction.atomic
@transaction.atomic
def valider_preparation(request, id):
    """
    Valide une préparation individuelle.
    Logique simple (même principe que validation en masse) :
    1. Récupérer la ligne avec statut 'PREPARATION'
    2. Changer le statut à 'PREPARER'
    3. Mettre à jour les Detail_commandeMobile concernés à 'Preparer'
    4. Mettre à jour ListCommande (quantités, écart, statut_article)
    5. Mettre à jour Stock (quantite_reserver, quantiter_dispo)
    6. Créer MouvementStock
    """
    preparation = get_object_or_404(
        Preparation.objects.select_related(
            'reference_detail_commande__reference_article',
            'reference_emplacement',
            'reference_stock'
        ),
        id=id
    )
    
    logger.info(
        f"[VALIDER PREPARATION] Début validation préparation {preparation.id} "
        f"(commande {preparation.reference_commande.id}, user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
    )
    
    # Vérifier que la préparation est en statut 'PREPARATION'
    if preparation.statut_preparation != 'PREPARATION':
        error_msg = f"La préparation {preparation.id} n'est pas en statut 'PREPARATION' (statut actuel: {preparation.statut_preparation})"
        messages.error(request, error_msg)
        logger.warning(
            f"[VALIDER PREPARATION] {error_msg}"
        )
        return redirect('commande_preparation', preparation.reference_commande.id)
    
    try:
        from mobile.utils import transition_statut, StatutMappingError, sync_commande_mobile_status
        from mobile.models import Detail_commandeMobile, CommandeMobile
        
        commande = preparation.reference_commande
        
        # Récupérer la commande mobile si elle existe
        cmd_mobile = None
        if commande.n_commande:
            cmd_mobile = CommandeMobile.objects.filter(reference_commande=commande.n_commande).first()
        
        # Récupérer d'abord la tâche mobile pour vérifier s'il y a une valeur
        detail_mobile = None
        # Essayer d'abord la relation directe si elle existe
        if hasattr(preparation, 'detail_commande_mobile'):
            try:
                detail_mobile = preparation.detail_commande_mobile
            except Exception:
                detail_mobile = None
        
        # Fallback : chercher par critères si la relation directe n'existe pas
        if detail_mobile is None and cmd_mobile:
            if preparation.reference_detail_commande and preparation.reference_detail_commande.reference_article and preparation.reference_emplacement:
                detail_mobile = Detail_commandeMobile.objects.filter(
                    commande=cmd_mobile,
                    reference_article=preparation.reference_detail_commande.reference_article,
                    reference_emplacement=preparation.reference_emplacement
                ).first()
        
        # 1. Utiliser la valeur existante de quantite_preparer (même si elle est 0)
        # Pas d'initialisation ni de remplacement
        
        # 2. Calculer l'écart
        if preparation.quantite_prevue is not None:
            preparation.ecart = (preparation.quantite_preparer or 0) - preparation.quantite_prevue
        else:
            preparation.ecart = preparation.quantite_preparer or 0
        
        # Sauvegarder l'écart (quantite_preparer reste inchangé)
        preparation.save(update_fields=['ecart'])
        
        # 3. Changer le statut de Preparation vers 'PREPARER'
        transition_statut(
            preparation,
            'PREPARER',
            date_field='date_statut_preparer',
            validate=True,
            sync_related=False,  # On gère manuellement les Detail_commandeMobile
            user=request.user if request.user.is_authenticated else None
        )
        
        # 4. Mettre à jour les Detail_commandeMobile concernés à 'Preparer'
        
        # Si une tâche mobile existe, la mettre à jour à 'Preparer'
        if detail_mobile:
            if detail_mobile.statut_detail_commande != 'Preparer':
                transition_statut(
                    detail_mobile,
                    'Preparer',
                    date_field='date_statut_preparer',
                    validate=True,
                    sync_related=True,  # Synchronise automatiquement CommandeMobile
                    user=request.user if request.user.is_authenticated else None
                )
                logger.info(
                    f"[VALIDER PREPARATION] Detail_commandeMobile {detail_mobile.id} mis à jour à 'Preparer' "
                    f"pour préparation {preparation.id}"
                )
        
        # 5. Mettre à jour ListCommande (détails de commande)
        if preparation.reference_detail_commande:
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
                f"[VALIDER PREPARATION] ListCommande {list_commande.id} mis à jour: "
                f"quantité préparée = {list_commande.quantite_preparer}, écart = {list_commande.ecart}"
            )
        
        # 6. Mettre à jour le stock et créer le mouvement de stock
        if preparation.reference_stock:
            stock = Stock.objects.select_for_update().get(id=preparation.reference_stock.id)
            stock.quantite_reserver = stock.quantite_reserver - preparation.quantite_prevue
            stock.quantiter_dispo = stock.quantiter_dispo + preparation.quantite_prevue - preparation.quantite_preparer
            stock.observation = (
                f'Preparation de : {preparation.quantite_prevue} '
                f'(commande : {commande.n_commande}, ID preparation : {preparation.id})'
            )
            stock.save()
            
            # Créer un mouvement de stock
            if preparation.reference_detail_commande and preparation.reference_detail_commande.reference_article:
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
                    reference_commande=commande,
                    lpn=lpn_value,
                    user=request.user if request.user.is_authenticated else None,
                )
                
                logger.info(
                    f"[VALIDER PREPARATION] Stock mis à jour et mouvement créé pour préparation {preparation.id}"
                )
        
        # 7. Synchroniser le statut de CommandeMobile
        if cmd_mobile:
            try:
                status_changed, old_status, new_status = sync_commande_mobile_status(cmd_mobile)
                if status_changed:
                    logger.info(
                        f"[VALIDER PREPARATION] CommandeMobile {cmd_mobile.id} synchronisé : "
                        f"'{old_status}' → '{new_status}' après validation de préparation {preparation.id}"
                    )
            except Exception as e:
                logger.error(
                    f"[VALIDER PREPARATION] Erreur lors de la synchronisation CommandeMobile {cmd_mobile.id}: {str(e)}"
                )
        
        logger.info(
            f"[VALIDER PREPARATION] Préparation {preparation.id} validée avec succès "
            f"(quantité: {preparation.quantite_preparer}, écart: {preparation.ecart})"
        )
        messages.success(request, 'Préparation validée avec succès.')
        
    except StatutMappingError as e:
        error_msg = f"Erreur de transition de statut : {str(e)}"
        messages.error(request, error_msg)
        logger.error(
            f"[VALIDER PREPARATION] Préparation {preparation.id}: {error_msg}"
        )
        return redirect('commande_preparation', preparation.reference_commande.id)
    except Exception as e:
        error_msg = f"Erreur lors de la validation : {str(e)}"
        messages.error(request, error_msg)
        logger.error(
            f"[VALIDER PREPARATION] Préparation {preparation.id}: {error_msg}",
            exc_info=True
        )
        return redirect('commande_preparation', preparation.reference_commande.id)
    
    return redirect('commande_preparation', preparation.reference_commande.id)

@transaction.atomic
def valider_tout_preparation(request, id):
    """
    Valide toutes les préparations d'une commande en statut 'PREPARATION'.
    Logique simple :
    1. Récupérer les lignes avec statut 'PREPARATION'
    2. Changer le statut à 'PREPARER'
    3. Mettre à jour les Detail_commandeMobile concernés à 'Preparer'
    """
    commande = get_object_or_404(Commande, id=id)
    
    logger.info(
        f"[VALIDER TOUT PREPARATION] Début validation de toutes les préparations "
        f"pour commande {commande.id} (user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
    )
    
    preparations = Preparation.objects.filter(
        reference_commande=id,
        statut_preparation='PREPARATION'
    ).select_related('reference_detail_commande__reference_article', 'reference_emplacement')
    
    if not preparations.exists():
        messages.info(request, 'Aucune préparation en statut "PREPARATION" à valider.')
        return redirect('commande_preparation', id)
    
    # Compteurs pour le feedback
    validated_count = 0
    failed_count = 0
    errors = []
    
    from mobile.utils import transition_statut, StatutMappingError
    from mobile.models import Detail_commandeMobile, CommandeMobile
    
    # Récupérer la commande mobile si elle existe
    cmd_mobile = None
    if commande.n_commande:
        cmd_mobile = CommandeMobile.objects.filter(reference_commande=commande.n_commande).first()
    
    # Dictionnaire pour regrouper les mises à jour par ListCommande (au cas où plusieurs préparations pointent vers la même ListCommande)
    list_commande_updates = {}
    
    for preparation in preparations:
        try:
            # Récupérer d'abord la tâche mobile pour vérifier s'il y a une valeur
            detail_mobile = None
            # Essayer d'abord la relation directe si elle existe
            if hasattr(preparation, 'detail_commande_mobile'):
                try:
                    detail_mobile = preparation.detail_commande_mobile
                except Exception:
                    detail_mobile = None
            
            # Fallback : chercher par critères si la relation directe n'existe pas
            if detail_mobile is None and cmd_mobile:
                if preparation.reference_detail_commande and preparation.reference_detail_commande.reference_article and preparation.reference_emplacement:
                    detail_mobile = Detail_commandeMobile.objects.filter(
                        commande=cmd_mobile,
                        reference_article=preparation.reference_detail_commande.reference_article,
                        reference_emplacement=preparation.reference_emplacement
                    ).first()
            
            # Utiliser la valeur existante de quantite_preparer (même si elle est 0)
            # Pas d'initialisation ni de remplacement
            
            # Calculer l'écart
            if preparation.quantite_prevue is not None:
                preparation.ecart = (preparation.quantite_preparer or 0) - preparation.quantite_prevue
            else:
                preparation.ecart = preparation.quantite_preparer or 0
            
            # Sauvegarder l'écart (quantite_preparer reste inchangé)
            preparation.save(update_fields=['ecart'])
            
            # 1. Changer le statut de Preparation vers 'PREPARER'
            transition_statut(
                preparation,
                'PREPARER',
                date_field='date_statut_preparer',
                validate=True,
                sync_related=False,  # On gère manuellement les Detail_commandeMobile
                user=request.user if request.user.is_authenticated else None
            )
            
            # 2. Mettre à jour les Detail_commandeMobile concernés à 'Preparer'
            
            # Si une tâche mobile existe, la mettre à jour à 'Preparer'
            if detail_mobile:
                if detail_mobile.statut_detail_commande != 'Preparer':
                    transition_statut(
                        detail_mobile,
                        'Preparer',
                        date_field='date_statut_preparer',
                        validate=True,
                        sync_related=True,  # Synchronise automatiquement CommandeMobile
                        user=request.user if request.user.is_authenticated else None
                    )
                    logger.info(
                        f"[VALIDER TOUT PREPARATION] Detail_commandeMobile {detail_mobile.id} mis à jour à 'Preparer' "
                        f"pour préparation {preparation.id}"
                    )
            
            # 3. Préparer la mise à jour des ListCommande (détails de commande)
            if preparation.reference_detail_commande:
                list_commande_id = preparation.reference_detail_commande.id
                if list_commande_id not in list_commande_updates:
                    list_commande_updates[list_commande_id] = {
                        'list_commande': preparation.reference_detail_commande,
                        'quantite_preparer_total': 0
                    }
                list_commande_updates[list_commande_id]['quantite_preparer_total'] += preparation.quantite_preparer
            
            validated_count += 1
            logger.info(
                f"[VALIDER TOUT PREPARATION] Préparation {preparation.id} validée avec succès"
            )
            
        except StatutMappingError as e:
            failed_count += 1
            errors.append({
                'preparation': preparation,
                'reason': f"Erreur de transition: {str(e)}"
            })
            logger.error(
                f"[VALIDER TOUT PREPARATION] Préparation {preparation.id}: Erreur de transition - {str(e)}"
            )
        except Exception as e:
            failed_count += 1
            errors.append({
                'preparation': preparation,
                'reason': f"Erreur: {str(e)}"
            })
            logger.error(
                f"[VALIDER TOUT PREPARATION] Préparation {preparation.id}: Erreur - {str(e)}",
                exc_info=True
            )
    
    # 4. Mettre à jour les ListCommande (détails de commande) avec les quantités totales
    for list_commande_id, update_data in list_commande_updates.items():
        list_commande = update_data['list_commande']
        quantite_preparer_total = update_data['quantite_preparer_total']
        
        # Mettre à jour la quantité préparée (additionner avec la valeur existante)
        list_commande.quantite_preparer = (list_commande.quantite_preparer or 0) + quantite_preparer_total
        
        # Recalculer l'écart
        if list_commande.quantite_prevue is not None:
            list_commande.ecart = list_commande.quantite_preparer - list_commande.quantite_prevue
        else:
            list_commande.ecart = list_commande.quantite_preparer
        
        list_commande.statut_article = 'Preparer'
        list_commande.save()
        
        logger.info(
            f"[VALIDER TOUT PREPARATION] ListCommande {list_commande.id} mis à jour: "
            f"quantité préparée = {list_commande.quantite_preparer}, écart = {list_commande.ecart}"
        )
    
    # 5. Mettre à jour le stock et créer les mouvements de stock pour chaque préparation validée
    for preparation in preparations:
        if preparation.statut_preparation == 'PREPARER':
            try:
                # Mettre à jour le stock avec verrou
                if preparation.reference_stock:
                    stock = Stock.objects.select_for_update().get(id=preparation.reference_stock.id)
                    stock.quantite_reserver = stock.quantite_reserver - preparation.quantite_prevue
                    stock.quantiter_dispo = stock.quantiter_dispo + preparation.quantite_prevue - preparation.quantite_preparer
                    stock.observation = (
                        f'Preparation de : {preparation.quantite_prevue} '
                        f'(commande : {commande.n_commande}, ID preparation : {preparation.id})'
                    )
                    stock.save()
                    
                    # Créer un mouvement de stock
                    if preparation.reference_detail_commande and preparation.reference_detail_commande.reference_article:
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
                            reference_commande=commande,
                            lpn=lpn_value,
                            user=request.user if request.user.is_authenticated else None,
                        )
                        
                        logger.info(
                            f"[VALIDER TOUT PREPARATION] Stock mis à jour et mouvement créé pour préparation {preparation.id}"
                        )
            except Exception as e:
                logger.error(
                    f"[VALIDER TOUT PREPARATION] Erreur lors de la mise à jour du stock pour préparation {preparation.id}: {str(e)}"
                )
    
    # Messages de feedback
    if validated_count > 0:
        messages.success(
            request,
            f'{validated_count} préparation(s) validée(s) avec succès.'
        )
    
    if failed_count > 0:
        messages.error(
            request,
            f'{failed_count} préparation(s) n\'ont pas pu être validée(s). '
            f'Vérifiez les détails ci-dessous.'
        )
        # Afficher les détails des préparations échouées
        for error in errors[:5]:  # Limiter à 5 pour ne pas surcharger
            article_ref = 'N/A'
            try:
                if error.get('preparation'):
                    prep = error['preparation']
                    if prep.reference_detail_commande and prep.reference_detail_commande.reference_article:
                        article_ref = prep.reference_detail_commande.reference_article.reference_article or 'N/A'
            except (AttributeError, KeyError, TypeError):
                pass
            
            messages.error(
                request,
                f"- Article {article_ref}: {error.get('reason', 'Erreur inconnue')}"
            )
    
    # Synchroniser le statut de CommandeMobile après validation en masse
    if validated_count > 0 and cmd_mobile:
        try:
            from mobile.utils import sync_commande_mobile_status
            # Synchroniser le statut de CommandeMobile en fonction des statuts des détails
            # Cette fonction gère automatiquement les transitions : 'En attente' → 'En cours' → 'Cloturer'
            status_changed, old_status, new_status = sync_commande_mobile_status(cmd_mobile)
            if status_changed:
                logger.info(
                    f"[VALIDER TOUT PREPARATION] CommandeMobile {cmd_mobile.id} synchronisé : "
                    f"'{old_status}' → '{new_status}' après validation en masse de {validated_count} préparation(s)"
                )
            else:
                logger.debug(
                    f"[VALIDER TOUT PREPARATION] CommandeMobile {cmd_mobile.id} : "
                    f"statut inchangé ({old_status}) après validation en masse"
                )
        except Exception as e:
            logger.error(
                f"[VALIDER TOUT PREPARATION] Erreur lors de la synchronisation CommandeMobile {cmd_mobile.id}: {str(e)}"
            )
    
    logger.info(
        f"[VALIDER TOUT PREPARATION] Commande {commande.id} - Résumé: "
        f"{validated_count} validée(s), {failed_count} échouée(s)"
    )
    
    return redirect('commande_preparation', id)

def check_preparation_sync_consistency(commande_id):
    """
    Vérifie la cohérence entre Detail_commandeMobile et Preparation pour une commande.
    
    Args:
        commande_id: ID de la commande (Commande)
    
    Returns:
        tuple: (is_consistent: bool, inconsistencies: list, reconciled_count: int)
    """
    inconsistencies = []
    reconciled_count = 0
    
    try:
        commande = Commande.objects.get(id=commande_id)
        if not commande.n_commande:
            return True, [], 0
        
        # Récupérer la commande mobile correspondante
        cmd_mobile = CommandeMobile.objects.filter(reference_commande=commande.n_commande).first()
        if not cmd_mobile:
            # Pas de commande mobile, pas de vérification nécessaire
            return True, [], 0
        
        # Récupérer toutes les préparations de la commande
        preparations = Preparation.objects.filter(reference_commande=commande)
        
        for preparation in preparations:
            # Chercher le Detail_commandeMobile correspondant
            detail_mobile = Detail_commandeMobile.objects.filter(
                preparation=preparation
            ).first()
            
            if detail_mobile:
                # Vérifier la cohérence
                if detail_mobile.statut_detail_commande == 'Preparer':
                    # Si le détail mobile est préparé, la préparation doit être en 'PREPARER'
                    if preparation.statut_preparation != 'PREPARER':
                        inconsistencies.append({
                            'preparation_id': preparation.id,
                            'detail_mobile_id': detail_mobile.id,
                            'issue': f"Detail_commandeMobile en 'Preparer' mais Preparation en '{preparation.statut_preparation}'",
                            'preparation_statut': preparation.statut_preparation,
                            'detail_mobile_statut': detail_mobile.statut_detail_commande
                        })
                        
                        # Tentative de réconciliation automatique
                        try:
                            # Validation de cohérence avant réconciliation
                            if preparation.quantite_prevue is not None and detail_mobile.quantite_preparer > preparation.quantite_prevue:
                                logger.warning(
                                    f"[RECONCILIATION] Validation échouée pour Preparation {preparation.id}: "
                                    f"quantite_preparer ({detail_mobile.quantite_preparer}) > quantite_prevue ({preparation.quantite_prevue})"
                                )
                                inconsistencies.append({
                                    'preparation_id': preparation.id,
                                    'detail_mobile_id': detail_mobile.id,
                                    'issue': f"Validation de cohérence échouée: quantite_preparer ({detail_mobile.quantite_preparer}) > quantite_prevue ({preparation.quantite_prevue})",
                                    'preparation_qte': preparation.quantite_preparer,
                                    'detail_mobile_qte': detail_mobile.quantite_preparer,
                                    'quantite_prevue': preparation.quantite_prevue
                                })
                            else:
                                preparation.quantite_preparer = detail_mobile.quantite_preparer
                                # Gérer le cas où quantite_prevue est None
                                if preparation.quantite_prevue is not None:
                                    preparation.ecart = detail_mobile.quantite_preparer - preparation.quantite_prevue
                                else:
                                    preparation.ecart = detail_mobile.quantite_preparer or 0
                                preparation.statut_preparation = 'PREPARER'
                                preparation.date_statut_preparer = detail_mobile.date_statut_preparer or timezone.now()
                                preparation.save(update_fields=['quantite_preparer', 'ecart', 'statut_preparation', 'date_statut_preparer'])
                                reconciled_count += 1
                                logger.info(
                                    f"[RECONCILIATION] Preparation {preparation.id} réconciliée avec "
                                    f"Detail_commandeMobile {detail_mobile.id}"
                                )
                        except Exception as e:
                            logger.error(
                                f"[RECONCILIATION] Échec réconciliation Preparation {preparation.id}: {str(e)}"
                            )
                    elif preparation.quantite_preparer != detail_mobile.quantite_preparer:
                        # Quantités différentes
                        inconsistencies.append({
                            'preparation_id': preparation.id,
                            'detail_mobile_id': detail_mobile.id,
                            'issue': f"Quantités différentes: Preparation={preparation.quantite_preparer}, Detail_commandeMobile={detail_mobile.quantite_preparer}",
                            'preparation_qte': preparation.quantite_preparer,
                            'detail_mobile_qte': detail_mobile.quantite_preparer
                        })
                        
                        # Tentative de réconciliation automatique
                        try:
                            # Validation de cohérence avant réconciliation
                            if preparation.quantite_prevue is not None and detail_mobile.quantite_preparer > preparation.quantite_prevue:
                                logger.warning(
                                    f"[RECONCILIATION] Validation échouée pour Preparation {preparation.id}: "
                                    f"quantite_preparer ({detail_mobile.quantite_preparer}) > quantite_prevue ({preparation.quantite_prevue})"
                                )
                                inconsistencies.append({
                                    'preparation_id': preparation.id,
                                    'detail_mobile_id': detail_mobile.id,
                                    'issue': f"Validation de cohérence échouée: quantite_preparer ({detail_mobile.quantite_preparer}) > quantite_prevue ({preparation.quantite_prevue})",
                                    'preparation_qte': preparation.quantite_preparer,
                                    'detail_mobile_qte': detail_mobile.quantite_preparer,
                                    'quantite_prevue': preparation.quantite_prevue
                                })
                            else:
                                preparation.quantite_preparer = detail_mobile.quantite_preparer
                                # Gérer le cas où quantite_prevue est None
                                if preparation.quantite_prevue is not None:
                                    preparation.ecart = detail_mobile.quantite_preparer - preparation.quantite_prevue
                                else:
                                    preparation.ecart = detail_mobile.quantite_preparer or 0
                                preparation.save(update_fields=['quantite_preparer', 'ecart'])
                                reconciled_count += 1
                                logger.info(
                                    f"[RECONCILIATION] Quantités synchronisées pour Preparation {preparation.id}"
                                )
                        except Exception as e:
                            logger.error(
                                f"[RECONCILIATION] Échec synchronisation quantités Preparation {preparation.id}: {str(e)}"
                            )
            else:
                # Cas où la préparation est en 'PREPARER' mais pas de Detail_commandeMobile associé
                # (peut arriver si la préparation a été validée manuellement sur le web)
                if preparation.statut_preparation == 'PREPARER':
                    # Ce n'est pas une incohérence critique, juste une information
                    logger.info(
                        f"[CHECK SYNC] Preparation {preparation.id} en 'PREPARER' sans Detail_commandeMobile associé "
                        f"(probablement validée manuellement sur le web)"
                    )
    
    except Exception as e:
        logger.error(f"[CHECK SYNC] Erreur lors de la vérification de cohérence: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False, [{'error': str(e)}], 0
    
    is_consistent = len(inconsistencies) == 0
    return is_consistent, inconsistencies, reconciled_count


@transaction.atomic
@transaction.atomic
def cloturer_preparation(request, id):
    """
    Clôture la préparation d'une commande.
    - Vérifie la cohérence web/mobile
    - Vérifie que toutes les préparations sont validées
    - Clôture la commande (change le statut à 'Preparer')
    - Synchronise avec CommandeMobile
    
    Note: La mise à jour du stock et des ListCommande est gérée lors de la validation
    (valider_preparation ou valider_tout_preparation), pas lors de la clôture.
    """
    commande = get_object_or_404(Commande, id=id)
    
    logger.info(
        f"[CLOTURE PREPARATION] Début clôture pour commande {commande.id} "
        f"(user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
    )
    
    # Vérifier que la commande est en préparation
    if commande.statut_commande != 'En Preparation':
        error_msg = f"La commande doit être en statut 'En Preparation' pour être clôturée. Statut actuel: {commande.statut_commande}"
        messages.error(request, error_msg)
        logger.warning(
            f"[CLOTURE PREPARATION] Commande {commande.id}: Tentative de clôture avec statut incorrect ({commande.statut_commande})"
        )
        return redirect('commande_preparation', commande.id)
    
    # Vérifier les tâches PDA en attente (workflow direct : pas de statut "En cours")
    # Les tâches en "En attente" peuvent être ignorées car la préparation peut être faite manuellement
    # Note: Avec le workflow direct, il n'y a plus de statut "En cours" pour Detail_commandeMobile
    cmd_mobile = CommandeMobile.objects.filter(reference_commande=commande.n_commande).first()
    if cmd_mobile:
        # Vérifier s'il y a des tâches non préparées (en attente)
        tasks_en_attente = Detail_commandeMobile.objects.filter(
            commande=cmd_mobile,
            statut_detail_commande='En attente'
        )
        
        # Note: Avec workflow direct, on peut clôturer même s'il y a des tâches en attente
        # car elles peuvent être préparées manuellement sur le web
        # On ne bloque plus la clôture pour les tâches en attente
        
        # Vérifier s'il y a des tâches en "En attente" et informer l'utilisateur
        tasks_pending = Detail_commandeMobile.objects.filter(
            commande=cmd_mobile,
            statut_detail_commande='En attente'
        )
        if tasks_pending.exists():
            logger.info(
                f"[CLOTURE PREPARATION] Commande {commande.id}: {tasks_pending.count()} tâche(s) PDA en 'En attente' "
                f"seront ignorées (préparation validée manuellement)"
            )
    
    # Vérification de cohérence avant clôture
    is_consistent, inconsistencies, reconciled_count = check_preparation_sync_consistency(id)
    
    # Afficher les détails des incohérences réconciliées pour transparence
    if reconciled_count > 0:
        messages.info(
            request,
            f"{reconciled_count} incohérence(s) détectée(s) et réconciliée(s) automatiquement. "
            f"Vérifiez les logs pour plus de détails."
        )
        # Log détaillé des réconciliations
        for inconsistency in inconsistencies[:5]:  # Limiter à 5 pour ne pas surcharger
            if 'preparation_id' in inconsistency:
                logger.info(
                    f"[CLOTURE PREPARATION] Réconciliation - Préparation {inconsistency['preparation_id']}: "
                    f"{inconsistency.get('issue', 'N/A')}"
                )
    
    if not is_consistent and reconciled_count == 0:
        # Des incohérences détectées et non réconciliées automatiquement
        error_msg = (
            f"Des incohérences critiques ont été détectées entre les données mobile et web. "
            f"Veuillez vérifier les préparations avant de clôturer. "
            f"Nombre d'incohérences: {len(inconsistencies)}"
        )
        messages.error(request, error_msg)
        
        # Afficher les détails des incohérences
        for inconsistency in inconsistencies[:3]:  # Limiter à 3 pour l'affichage
            if 'preparation_id' in inconsistency:
                article_ref = 'N/A'
                try:
                    prep = Preparation.objects.get(id=inconsistency['preparation_id'])
                    if prep.reference_detail_commande and prep.reference_detail_commande.reference_article:
                        article_ref = prep.reference_detail_commande.reference_article
                except:
                    pass
                
                messages.error(
                    request,
                    f"- Article {article_ref}: {inconsistency.get('issue', 'Incohérence détectée')}"
                )
        
        logger.warning(
            f"[CLOTURE PREPARATION] Incohérences non réconciliées pour commande {id}: {inconsistencies}"
        )
        return redirect('commande_preparation', commande.id)
    
    # Vérifier que toutes les préparations sont validées
    preparations_en_cours = Preparation.objects.filter(
        reference_commande=commande.id,
        statut_preparation='PREPARATION'
    ).count()
    
    if preparations_en_cours > 0:
        error_msg = (
            f"Impossible de clôturer : {preparations_en_cours} préparation(s) sont encore en statut 'PREPARATION'. "
            f"Veuillez valider toutes les préparations avant de clôturer."
        )
        messages.warning(request, error_msg)
        logger.warning(
            f"[CLOTURE PREPARATION] Commande {commande.id}: {preparations_en_cours} préparation(s) encore en PREPARATION"
        )
        return redirect('commande_preparation', commande.id)
    
    # Toutes les vérifications sont passées, procéder à la clôture
    try:
        # Mettre à jour le statut de la commande
        # Utiliser la machine à états pour la transition
        from mobile.utils import transition_statut
        try:
            transition_statut(
                commande,
                'Preparer',
                date_field='date_statut_preparer',
                validate=True,
                sync_related=False,
                user=request.user if request.user.is_authenticated else None
            )
            logger.info(f"[CLOTURE PREPARATION] Commande {commande.id} passée en 'Preparer'")
        except Exception as e:
            logger.error(f"[CLOTURE PREPARATION] Erreur transition statut pour commande {commande.id}: {str(e)}")
            # Fallback sur méthode manuelle si la transition échoue
            commande.statut_commande = 'Preparer'
            commande.save()
        preparations = Preparation.objects.filter(
            reference_commande=commande.id,
            statut_preparation='PREPARER'
        )
        sum_qte = preparations.aggregate(total_units=Sum('quantite_preparer'))
        commande.quantite_preparer = sum_qte['total_units'] or 0
        commande.date_statut_preparer = timezone.now()
        commande.save()
        
        logger.info(
            f"[CLOTURE PREPARATION] Commande {commande.id} passée en 'Preparer' "
            f"(quantité totale: {commande.quantite_preparer})"
        )
        
        # Note: La mise à jour du stock et des ListCommande est gérée lors de la validation
        # (valider_preparation ou valider_tout_preparation), pas lors de la clôture
        
        # Synchroniser avec CommandeMobile si existe
        if cmd_mobile:
            from mobile.utils import transition_statut
            try:
                transition_statut(
                    cmd_mobile,
                    'Cloturer',
                    date_field='date_statut_cloturer',
                    validate=True,
                    sync_related=False,  # Pas de sync inverse nécessaire
                    user=request.user if request.user.is_authenticated else None
                )
                logger.info(
                    f"[CLOTURE PREPARATION] CommandeMobile {cmd_mobile.id} synchronisée en 'Cloturer'"
                )
            except Exception as e:
                # Ne pas bloquer la clôture si la sync mobile échoue
                logger.warning(
                    f"[CLOTURE PREPARATION] Erreur lors de la synchronisation CommandeMobile {cmd_mobile.id}: {str(e)}"
                )
                messages.warning(
                    request,
                    f"La commande a été clôturée mais la synchronisation avec PDA a échoué. "
                    f"Vérifiez le statut de la commande mobile."
                )
        
        messages.success(
            request,
            f'Préparation clôturée avec succès. {preparations.count()} préparation(s) traitée(s).'
        )
        
        logger.info(
            f"[CLOTURE PREPARATION] Commande {commande.id} clôturée avec succès: "
            f"{preparations.count()} préparation(s) traitée(s)"
        )
        
    except Exception as e:
        error_msg = f"Erreur lors de la clôture : {str(e)}"
        messages.error(request, error_msg)
        logger.error(
            f"[CLOTURE PREPARATION] Erreur lors de la clôture de la commande {commande.id}: {str(e)}",
            exc_info=True
        )
        # Le rollback est automatique grâce à @transaction.atomic
        return redirect('commande_preparation', commande.id)
    
    return redirect('commande_preparation', commande.id)

def annuler_analyse(request,id):
    Preparation.objects.filter(reference_commande=id).delete()
    Commande.objects.filter(id=id).update(statut_commande='En cours',date_annuler_analyse = timezone.now())
    return redirect('commande_detail',id)

@transaction.atomic
def annuler_preparation(request, id):
    """
    Annule la préparation d'une commande.
    - Vérifie qu'aucune ligne n'est déjà préparée
    - Vérifie les tâches PDA en cours
    - Libère le stock réservé
    - Supprime les préparations et les tâches PDA
    - Met à jour CommandeMobile
    """
    commande = get_object_or_404(Commande, id=id)
    
    logger.info(
        f"[ANNULER PREPARATION] Début annulation pour commande {commande.id} "
        f"(user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
    )
    
    # Vérifier que la commande est en préparation
    if commande.statut_commande != 'En Preparation':
        error_msg = (
            f"La commande doit être en statut 'En Preparation' pour être annulée. "
            f"Statut actuel: {commande.statut_commande}"
        )
        messages.error(request, error_msg)
        logger.warning(
            f"[ANNULER PREPARATION] Commande {commande.id}: Tentative d'annulation avec statut incorrect ({commande.statut_commande})"
        )
        return redirect('commande_detail', id)
    
    # Vérifier s'il y a des préparations déjà préparées (statut 'PREPARER')
    preparations_preparees = Preparation.objects.filter(
        reference_commande=id,
        statut_preparation='PREPARER'
    )
    
    if preparations_preparees.exists():
        count = preparations_preparees.count()
        error_msg = (
            f"Impossible d'annuler la préparation : {count} ligne(s) sont déjà préparées (statut 'PREPARER'). "
            f"Veuillez clôturer la préparation au lieu de l'annuler."
        )
        messages.error(request, error_msg)
        logger.warning(
            f"[ANNULER PREPARATION] Commande {commande.id}: Tentative d'annulation avec {count} préparation(s) déjà préparée(s)"
        )
        return redirect('commande_preparation', id)
    
    # Vérifier les tâches PDA (workflow direct : pas de statut "En cours")
    cmd_mobile = CommandeMobile.objects.filter(reference_commande=commande.n_commande).first()
    
    if cmd_mobile:
        # Vérifier si des tâches sont déjà préparées (workflow direct : pas de statut "En cours")
        tasks_preparees = Detail_commandeMobile.objects.filter(
            commande=cmd_mobile,
            statut_detail_commande='Preparer'
        )
        
        if tasks_preparees.exists():
            count = tasks_preparees.count()
            error_msg = (
                f"Impossible d'annuler la préparation : {count} tâche(s) PDA sont déjà préparées. "
                f"Veuillez clôturer la préparation au lieu de l'annuler."
            )
            messages.error(request, error_msg)
            logger.warning(
                f"[ANNULER PREPARATION] Commande {commande.id}: Tentative d'annulation avec {count} tâche(s) PDA déjà préparée(s)"
            )
            return redirect('commande_preparation', id)
        
        # Vérifier si des tâches sont déjà préparées
        tasks_preparees = Detail_commandeMobile.objects.filter(
            commande=cmd_mobile,
            statut_detail_commande='Preparer'
        )
        
        if tasks_preparees.exists():
            count = tasks_preparees.count()
            error_msg = (
                f"Impossible d'annuler la préparation : {count} tâche(s) PDA sont déjà préparées. "
                f"Veuillez clôturer la préparation au lieu de l'annuler."
            )
            messages.error(request, error_msg)
            logger.warning(
                f"[ANNULER PREPARATION] Commande {commande.id}: Tentative d'annulation avec {count} tâche(s) PDA déjà préparée(s)"
            )
            return redirect('commande_preparation', id)
    
    # Toutes les vérifications sont passées, procéder à l'annulation
    try:
        # Récupérer toutes les préparations
        preparations = Preparation.objects.filter(reference_commande=id)
        preparations_count = preparations.count()
        
        # Libérer le stock et supprimer les préparations
        stock_liberations = 0
        for preparation in preparations:
            prep_id = preparation.id  # Sauvegarder l'ID avant suppression
            prep_qte = preparation.quantite_prevue
            
            if preparation.statut_preparation in ('PREPARATION', 'PREPARER'):
                try:
                    # Verrouiller le stock pour éviter les race conditions
                    stock = Stock.objects.select_for_update().get(id=preparation.reference_stock.id)
                    stock.quantiter_dispo = stock.quantiter_dispo + prep_qte
                    stock.quantite_reserver = stock.quantite_reserver - prep_qte
                    stock.observation = (
                        f'Annuler preparation de : {prep_qte} '
                        f'(commande : {commande.n_commande}, ID preparation : {prep_id})'
                    )
                    stock.save()
                    stock_liberations += 1
                    logger.debug(
                        f"[ANNULER PREPARATION] Stock libéré pour préparation {prep_id}: "
                        f"{prep_qte} unités"
                    )
                except Stock.DoesNotExist:
                    logger.warning(
                        f"[ANNULER PREPARATION] Stock introuvable pour préparation {prep_id}"
                    )
                except Exception as e:
                    logger.error(
                        f"[ANNULER PREPARATION] Erreur lors de la libération du stock pour préparation {prep_id}: {str(e)}"
                    )
            
            # Supprimer la préparation
            preparation.delete()
            logger.debug(f"[ANNULER PREPARATION] Préparation {prep_id} supprimée")
        
        # Supprimer les tâches PDA si elles existent
        if cmd_mobile:
            tasks_count = Detail_commandeMobile.objects.filter(commande=cmd_mobile).count()
            
            # Supprimer toutes les tâches PDA
            Detail_commandeMobile.objects.filter(commande=cmd_mobile).delete()
            logger.info(
                f"[ANNULER PREPARATION] {tasks_count} tâche(s) PDA supprimée(s) pour CommandeMobile {cmd_mobile.id}"
            )
            
            # Supprimer la commande mobile
            cmd_mobile.delete()
            logger.info(
                f"[ANNULER PREPARATION] CommandeMobile {cmd_mobile.id} supprimée"
            )
        
        # Mettre à jour le statut de la commande
        # Utiliser la machine à états pour la transition
        from mobile.utils import transition_statut
        try:
            transition_statut(
                commande,
                'En cours',
                validate=True,
                sync_related=False,
                user=request.user if request.user.is_authenticated else None
            )
            logger.info(f"[ANNULER PREPARATION] Commande {commande.id} repassée en 'En cours'")
        except Exception as e:
            logger.error(f"[ANNULER PREPARATION] Erreur transition statut pour commande {commande.id}: {str(e)}")
            # Fallback sur méthode manuelle si la transition échoue
            commande.statut_commande = 'En cours'
            commande.save()
        commande.date_annuler_preparation = timezone.now()
        commande.save()
        
        # Messages de succès
        success_msg = (
            f'Préparation annulée avec succès. '
            f'{preparations_count} préparation(s) supprimée(s), '
            f'{stock_liberations} stock(s) libéré(s).'
        )
        if cmd_mobile:
            success_msg += f' {tasks_count} tâche(s) PDA supprimée(s).'
        
        messages.success(request, success_msg)
        
        logger.info(
            f"[ANNULER PREPARATION] Commande {commande.id} annulée avec succès: "
            f"{preparations_count} préparation(s) supprimée(s), "
            f"{stock_liberations} stock(s) libéré(s)"
        )
        
    except Exception as e:
        error_msg = f"Erreur lors de l'annulation : {str(e)}"
        messages.error(request, error_msg)
        logger.error(
            f"[ANNULER PREPARATION] Erreur lors de l'annulation de la commande {commande.id}: {str(e)}",
            exc_info=True
        )
        # Le rollback est automatique grâce à @transaction.atomic
        return redirect('commande_preparation', id)
    
    return redirect('commande_detail', id)

def actualiser_analyse(request,id):
    Preparation.objects.filter(reference_commande=id).delete()
    commande_cloturer(request,id)
    return redirect('commande_preparation',id)


class LivraisonUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = LivraisonForms
    queryset = Commande.objects.all()
    
    def get_object(self, queryset=None):
        """
        Récupère l'objet et met à jour le statut en 'Livraison' AVANT le rendu du template.
        Cela garantit que le template affiche le formulaire de livraison et non le formulaire de création.
        """
        obj = super().get_object(queryset)
        # Mettre à jour le statut AVANT le rendu du template pour que le template affiche les bons champs
        if obj.statut_commande != 'Livraison':
            obj.statut_commande = 'Livraison'
            obj.date_statut_livraison = timezone.now()
            obj.save(update_fields=['statut_commande', 'date_statut_livraison'])
            logger.info(
                f"[LIVRAISON UPDATE] Commande {obj.id} passée en 'Livraison' "
                f"(user: {self.request.user.id if self.request.user.is_authenticated else 'anonymous'})"
            )
            # Recharger l'objet depuis la base pour avoir le statut mis à jour
            obj.refresh_from_db()
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Livraison Commande"
        context['pageview'] = "Commande" 
        return context

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.kwargs['pk'] })

@transaction.atomic
def commande_livrer_cloturer(request, id):
    """
    Clôture la livraison d'une commande (passe de 'Livraison' à 'Livrer').
    Utilise la machine à états pour garantir la cohérence.
    """
    try:
        commande = get_object_or_404(Commande, id=id)
        
        logger.info(
            f"[LIVRER COMMANDE] Début clôture livraison commande {commande.id} "
            f"(user: {request.user.id if request.user.is_authenticated else 'anonymous'})"
        )
        
        from mobile.utils import transition_statut, StatutMappingError
        
        transition_statut(
            commande,
            'Livrer',
            date_field={'date_statut_livrer': True, 'date_livraison': True},
            validate=True,
            sync_related=False,
            user=request.user if request.user.is_authenticated else None
        )
        
        messages.success(request, 'Commande livrée avec succès.')
        logger.info(f"[LIVRER COMMANDE] Commande {commande.id} livrée avec succès")
        
    except StatutMappingError as e:
        messages.error(request, f"Erreur de livraison : {str(e)}")
        logger.error(f"[LIVRER COMMANDE] Erreur pour commande {id}: {str(e)}")
    except Exception as e:
        messages.error(request, f"Erreur lors de la livraison : {str(e)}")
        logger.error(f"[LIVRER COMMANDE] Erreur pour commande {id}: {str(e)}", exc_info=True)
    
    return redirect('commande_detail', id)


def import_commande_santoy2(request):    

    form = UploadFileForm()
    if request.method == 'POST':
        
        if 'form' in request.POST:
           
            form = UploadFileForm(request.POST, request.FILES)
            
            upload_file=request.FILES['file']

            if form.is_valid():
               
                if not upload_file.name.endswith('xlsx'):
                    messages.warning(request, 'Format invalide')
                  
                    return redirect('commande')

                data=pd.read_excel(upload_file)
                
                entete = data.iloc[:18,:]
                details_title = data.iloc[18:19,:]
                
                
                n_commande = entete['Unnamed: 2'][0]
                compte = 'SANTOY'
                client = 'SANTOY'
                sous_client = entete['Unnamed: 2'][1]
                date_prevue = entete['Unnamed: 2'][6]

                
                if details_title['Unnamed: 0'][18] != 'Code Article':
                    messages.warning(request, 'format non valide (Colone Code Article non existante)')
                  
                    return redirect('commande')

                if details_title['Unnamed: 1'][18] != 'Code  a barre ':
                    messages.warning(request, 'format non valide (Colone Code  a barre  non existante)')
                  
                    return redirect('commande')
                if details_title['Unnamed: 2'][18] != 'Designation':
                    messages.warning(request, 'format non valide (Colone Designation non existante)')
                  
                    return redirect('commande')
                if details_title['Unnamed: 3'][18] != 'Quantité ':
                    messages.warning(request, 'format non valide (Colone Quantité  non existante)')
                  
                    return redirect('commande')

                if pd.isna(n_commande):
                    messages.warning(request, 'numero commande est Vide')
                  
                    return redirect('commande')

                if pd.isna(sous_client):
                    messages.warning(request, 'Nom client Vide')
                  
                    return redirect('commande')

                if pd.isna(date_prevue):
                    messages.warning(request, 'date prevue Vide')
                  
                    return redirect('commande')

                
                try:
                    nbr=data.loc[data['Unnamed: 2'] == 'Total '].index.item()
                    details = data.iloc[19:nbr,:]
                except :
                    messages.warning(request, 'Format Invalid Total Non detecter')
                  
                    return redirect('commande')

                if len(details)==0:
                    messages.warning(request, 'Aucun detail article detecter')
                  
                    return redirect('commande')
                detail = []

                if Commande.objects.filter(n_commande=n_commande).exists():
                    messages.warning(request, 'N commande existe deja')
                  
                    return redirect('commande')
                j = 0
                for i in details.index:
                    if Article.objects.filter(reference_article = details['Unnamed: 0'][i]).exists():
                        article=Article.objects.get(reference_article = details['Unnamed: 0'][i])
                        d= ListCommande(reference_article=article,quantite_prevue=details['Unnamed: 3'][i])
                        detail.append(d)
                    else : 
                        j = j+1
                        messages.add_message(request, messages.INFO,'Ligne '+ str(i+2) +': Reférence article ('+ str(details['Unnamed: 0'][i])+ ') Non disponible' 
                                 )
                        
                if j != 0 :
                    
                    
                    return redirect('commande')

                else :    
                    


                
                    c= Commande(n_commande=n_commande , compte_commande = Compte.objects.get(name_compte = compte),client=Fournisseur.objects.get(nom_fournisseur = client),sous_client=sous_client,date_prevu_commande=date_prevue)
                    
                    c.save()
                    
                    commande = Commande.objects.get(n_commande=n_commande)
                    for k in detail : 
                        # Gérer le cas où quantite_prevue est None
                        quantite_prevue = k.quantite_prevue or 0
                        detail_commande = ListCommande(
                            reference_commande=commande,
                            reference_article=k.reference_article,
                            quantite_prevue=k.quantite_prevue,
                            ecart=-quantite_prevue
                        )
                        detail_commande.save()

                    
                    return redirect('commande_detail',commande.id)

                

               
    return redirect('commande')


class FPDF(FPDF):
    def header(self):
        pageNum = self.page_no()
        num_page= self.alias_nb_pages()
        self.set_font("Arial","",11)
        self.cell(35,21,"",align="C",border=1)
        self.image(name='./static/images/logo-rapport.png',x = 12, y = 11 ,w = 32, h = 19)
        self.set_font('Helvetica', 'B', 16)
        self.cell(120,21,"BON DE LIVRAISON",align="C",border=1)
        self.set_font('Helvetica', 'B', 10)
        self.cell(35,7,"FOR.WHS.06",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7,"Version 02",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7," page "+str(pageNum)+" sur "+str(num_page),align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.set_xy(20,30)
    
    def footer(self):
        self.set_y(-15)
        
        # if pageNum >1:
        self.line(40, 280, 170, 280)
        self.set_font('arial', '', 7)
        self.cell(90,4, 'Capital de 60000.00Dh -',0,0,'R')
        self.cell(18,4, 'R.C.: 278663 -',0,0,'R')
        self.cell(23,4, 'Patente: 32481147 ',0,1,'R')
        self.cell(55, 4, 'I.F.: 14422658 ',0,0,'R')
        self.cell(25, 4, 'C.N.S.S.: 9412058 ',0,0,'R')
        self.cell(30, 4, 'I.C.E.: 000082908000050',0,0,'R')
        self.cell(47, 4, 'CERTIFIED Rheinland : ISO 9001V2015',0,0,'R')
        
        
def bon_livraison(request,id):
    file = Commande.objects.get(id=id)
    print(file)
    # Modification de la requête pour récupérer tous les articles préparés ou validés
    liste_commandes = ListCommande.objects.filter(
        reference_commande=file.id, 
        statut_article__in=['Valider', 'Preparer','Expedier']
    )
    
    
    # Paramètres visuels
    HEADER_FILL = 230  # Gris très clair
    HEADER_TEXT = 0    # Noir
    DATA_TEXT = 0      # Noir
    BORDER_COLOR = 120 # Gris moyen
    pdf = FPDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.set_font('arial')
    pdf.cell(80,-21,"",align="C")
    pdf.cell(15,-7,"N° : "+str(file.id),align="C")
    
    pdf.cell(40, 20, '',0,1)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    
    pdf.cell(60, 6, ' Expéditeur ',fill = True,align='C', border=1)
    pdf.cell(70,7,"",align="C")
    pdf.cell(60, 6, ' Déstinataire ',fill=True,align='C', border=1,ln=1)
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(60, 20,"" +str(file.nom_transporteur),align='C', border=1)
    pdf.cell(70,7,"",align="C")
    pdf.cell(60, 20,' '+str(file.sous_client),align='C', border=1,ln=1)

    pdf.cell(40, 10, '',0,1)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_font('arial', 'B', 9)
    
    pdf.cell(46,7,"N BL",fill=True,align="C",border=1)
    pdf.cell(68,7,"Client ",fill=True,align="C",border=1)
    pdf.cell(48,7,"N Commande",fill=True,align="C",border=1)
    pdf.cell(28,7,"Date Commande",fill=True,align="C",border=1,ln=1)
    pdf.set_font('arial', 'B', 8)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(46,7,' '+str(file.n_bl),align="C",border=1)
    pdf.cell(68,7,' '+str(file.client),align="C",border=1)
    pdf.cell(48,7,''+str(file.n_commande),align="C",border=1)
    pdf.cell(28,7,''+str(file.date_chargement),align="C",border=1,ln=1)
    pdf.cell(40, 7, '',0,1)
    pdf.set_font('arial', 'B', 9)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.cell(46,7,"Date Expédition",fill=True,align="C",border=1)
    pdf.cell(48,7,"Date Préparation  ",fill=True,align="C",border=1)
    pdf.cell(48,7,"Nbr Palettes ",fill=True,align="C",border=1)
    pdf.cell(48,7,"Nombre de colis ",fill=True,align="C",border=1,ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.set_font('arial', 'B', 8)
    pdf.cell(46,7,' '+str(file.date_chargement),align="C",border=1)
    pdf.cell(48,7,' '+str(file.date_chargement),align="C",border=1)
    pdf.cell(48,7,' ',align="C",border=1)
    pdf.cell(48,7,' '+str(file.nbr_carton),align="C",border=1,ln=1)
    pdf.cell(40, 7, '',0,1)
    
    # En-tête du tableau
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_draw_color(BORDER_COLOR)
    pdf.set_font('arial', 'B', 8)  # Taille réduite à 8 pour les en-têtes
    
    # Largeurs des colonnes ajustées
    col_ref = 30
    col_des = 85
    col_nlot = 25
    col_dlc = 25
    col_qte = 25
    
    pdf.cell(col_ref, 7, "Référence", fill=True, align="C", border=1)
    pdf.cell(col_des, 7, "Désignation", fill=True, align="C", border=1)
    pdf.cell(col_nlot, 7, "N° LOT", fill=True, align="C", border=1)
    pdf.cell(col_dlc, 7, "DLC", fill=True, align="C", border=1)
    pdf.cell(col_qte, 7, "Quantité", fill=True, align="C", border=1, ln=1)

    # Données du tableau
    pdf.set_text_color(DATA_TEXT)
    pdf.set_font('arial', '', 8)  # Taille 8 pour le corps
    
    somme_Q = 0
    for line in liste_commandes:
        if pdf.get_y() > 270:
            pdf.add_page()
            pdf.set_y(40)
            # Réafficher l'en-tête sur la nouvelle page
            pdf.set_fill_color(HEADER_FILL)
            pdf.set_text_color(HEADER_TEXT)
            pdf.set_font('arial', 'B', 8)
            pdf.cell(col_ref, 7, "Référence", fill=True, align="C", border=1)
            pdf.cell(col_des, 7, "Désignation", fill=True, align="C", border=1)
            pdf.cell(col_nlot, 7, "N° LOT", fill=True, align="C", border=1)
            pdf.cell(col_dlc, 7, "DLC", fill=True, align="C", border=1)
            pdf.cell(col_qte, 7, "Quantité", fill=True, align="C", border=1, ln=1)
            pdf.set_text_color(DATA_TEXT)
            pdf.set_font('arial', '', 8)
            
        article = line.reference_article
        
        # Référence en gras
        pdf.set_font('arial', 'B', 8)
        pdf.cell(col_ref, 7, str(article)[:15], border=1, align="C")
        
        # Autres données en normal
        pdf.set_font('arial', '', 8)
        pdf.cell(col_des, 7, str(article.designation_article)[:30], align="L", border=1)
        pdf.cell(col_nlot, 7, str(line.nlot) if line.nlot else '', align="L", border=1)
        pdf.cell(col_dlc, 7, str(line.dlc.strftime("%d/%m/%y")) if line.dlc else '', align="C", border=1)
        pdf.cell(col_qte, 7, str(line.quantite_preparer), align="C", border=1, ln=1)
        
        somme_Q += int(line.quantite_preparer)

    pdf.set_font('arial', 'B', 10)
    pdf.cell(165,7,'Total',align="C",fill=True,border=1)
    pdf.cell(25,7,str(somme_Q),align="C",border=1,fill=True, ln=1)
    
    pdf.cell(40, 10, '',0,1)
    pdf.cell(64, 6, "Signature de l'Expéditeur ",fill = True,align='C', border=1)
    pdf.cell(64, 6, ' Signature du Transporteur ',fill=True,align='C', border=1)
    pdf.cell(64, 6, ' Signature du Déstinataire ',fill=True,align='C', border=1,ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(64, 26, ' ',align='C', border=1)
    pdf.cell(64, 26, '  ',align='C', border=1)
    pdf.cell(64, 26, '  ',align='C', border=1,ln=1)
    pdf.set_font('arial', '', 7)
    pdf.cell(45, -13, '  ', ln=1)
    pdf.cell(45, -0, '  ', ln=1)
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ',ln=1)
    pdf.cell(45, -0, '  ',ln=1)
    pdf.cell(20, -4, 'Heure :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Heure :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Heure :',ln=1)
    pdf.cell(45, 0, '  ',ln=1)
    pdf.cell(20, -4, 'Date :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Date :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Date :',ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.output('bon_de_livraison.pdf', 'F')
    return FileResponse(open('bon_de_livraison.pdf', 'rb'),  content_type='application/pdf')

    # return redirect('commande_detail',i

class FPDFPREPARATION(FPDF):
    def header(self):
        pageNum = self.page_no()
        num_page= self.alias_nb_pages()
        self.set_font("Arial","",11)
        self.cell(35,21,"",align="C",border=1)
        self.image(name='./static/images/logo-rapport.png',x = 12, y = 11 ,w = 32, h = 19)
        self.set_font('Helvetica', 'B', 12)
        self.cell(120,21,"FICHE DE PREPARATION DES COMMANDES",align="C",border=1)
        self.set_font('Helvetica', 'B', 10)
        self.cell(35,7,"FOR.WHS.06",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7,"Version 02",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7," page "+str(pageNum)+" sur "+str(num_page),align="C",border=1,ln=1)
        self.set_xy(20,30)
    
    def footer(self):
        self.set_y(-15)
        
        # if pageNum >1:
        self.line(40, 280, 170, 280)
        self.set_font('arial', '', 7)
        self.cell(90,4, 'Capital de 60000.00Dh -',0,0,'R')
        self.cell(18,4, 'R.C.: 278663 -',0,0,'R')
        self.cell(23,4, 'Patente: 32481147 ',0,1,'R')
        self.cell(55, 4, 'I.F.: 14422658 ',0,0,'R')
        self.cell(25, 4, 'C.N.S.S.: 9412058 ',0,0,'R')
        self.cell(30, 4, 'I.C.E.: 000082908000050',0,0,'R')
        self.cell(47, 4, 'CERTIFIED Rheinland : ISO 9001V2015',0,0,'R')
        
        

def bon_preparation(request, id):
    file = Commande.objects.get(id=id)
    
    liste_commandes = Preparation.objects.filter(reference_commande=id, statut_preparation__in=['PREPARATION', 'PREPARER']).order_by('reference_emplacement__reference_emplacement')
    liste_commandes2 = Preparation.objects.filter(reference_commande=id, statut_preparation='NON DISPONIBLE')
    # Paramètres visuels
    HEADER_FILL = 230  # Gris très clair
    HEADER_TEXT = 0    # Noir
    DATA_TEXT = 0      # Noir
    BORDER_COLOR = 120 # Gris moyen
    pdf = FPDFPREPARATION('P', 'mm', 'A4')
    pdf.add_page()
    pdf.add_font('arial', '', r"c:\WINDOWS\Fonts\arial.ttf", uni=True)
# Définition des largeurs de colonnes
    col_ref = 25     # Référence article
    col_des = 45     # Désignation
    col_cab = 20     # Code à barres
    col_lot = 20     # N° LOT
    col_dlc = 20     # DLC
    col_emp = 25     # Emplacement
    col_qte = 15     # Quantité
    col_obs = 20     # Observation
    # Fonction pour ajouter l'en-tête du tableau avec des largeurs prédéfinies
    def add_table_header():
        pdf.set_text_color(HEADER_TEXT)
        pdf.set_font('arial', 'B', 8)
        
        
        
        pdf.cell(col_ref, 10, "Référence", fill=True, align="C", border=1)
        pdf.cell(col_des, 10, "Désignation", fill=True, align="C", border=1)
        pdf.cell(col_cab, 10, "CAB", fill=True, align="C", border=1)
        pdf.cell(col_lot, 10, "N° LOT", fill=True, align="C", border=1)
        pdf.cell(col_dlc, 10, "DLC", fill=True, align="C", border=1)
        pdf.cell(col_emp, 10, "Emplacement", fill=True, align="C", border=1)
        pdf.cell(col_qte, 10, "QTE", fill=True, align="C", border=1)
        pdf.cell(col_obs, 10, "Observation", fill=True, align="C", border=1, ln=1)
    
    # En-tête des informations de commande
    pdf.cell(40, 20, '', 0, 1)
    pdf.set_fill_color(HEADER_FILL)
    
    pdf.set_text_color(HEADER_TEXT)
    
    pdf.cell(25, 6, ' Date ', fill=True, align='C', border=1)
    pdf.cell(40, 6, ' Client ', fill=True, align='C', border=1)
    pdf.cell(45, 6, 'Sous Client ', fill=True, align='C', border=1)
    pdf.cell(45, 6, ' N° Commande ', fill=True, align='C', border=1)
    pdf.cell(35, 6, ' Agent ', fill=True, align='C', border=1, ln=1)
    
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0, g=0, b=0)
    
    pdf.cell(25, 10, str(file.date_created_commande.strftime("%d/%m/%y")), align='C', border=1)
    pdf.cell(40, 10, str(file.client), align='C', border=1)
    pdf.cell(45, 10, str(file.sous_client), align='C', border=1)
    pdf.cell(45, 10, str(file.n_commande), align='C', border=1)
    pdf.cell(35, 10, '', align='C', border=1, ln=1)
    
    pdf.cell(40, 10, '', 0, 1)
    
    add_table_header()
    

    
    somme_Q = 0
    for line in liste_commandes:
        if pdf.get_y() > 270:  # Limite pour ajouter une nouvelle page
            pdf.add_page()
            pdf.set_y(40)
            add_table_header()
        
        pdf.set_text_color(r=0, g=0, b=0)
        pdf.set_font('arial', '', 6)
        pdf.cell(col_ref, 7, str(line.reference_detail_commande.reference_article)[:15], align="C", border=1)
        pdf.cell(col_des, 7, str(line.reference_detail_commande.reference_article.designation_article)[:30], align="L", border=1)
        pdf.cell(col_cab, 7, str(line.reference_detail_commande.reference_article.cod_bar1)[:15], align="C", border=1)
        pdf.cell(col_lot, 7, str(line.reference_detail_commande.nlot)[:15] if line.reference_detail_commande.nlot else '', align="C", border=1)
        pdf.cell(col_dlc, 7, str(line.reference_detail_commande.dlc.strftime("%d/%m/%y"))[:10] if line.reference_detail_commande.dlc else '', align="C", border=1)
        pdf.cell(col_emp, 7, str(line.reference_emplacement)[:15], align="C", border=1)
        pdf.cell(col_qte, 7, str(line.quantite_preparer), align="C", border=1)
        pdf.cell(col_obs, 7, '', align="C", border=1, ln=1)
        somme_Q += int(line.quantite_preparer)
    
    for line in liste_commandes2:
        if pdf.get_y() > 270:  # Limite pour ajouter une nouvelle page
            pdf.add_page()
            pdf.set_y(40)
            add_table_header()
        
        pdf.set_text_color(r=0, g=0, b=0)
        pdf.set_font('arial', '', 6)
        pdf.cell(col_ref, 7, str(line.reference_detail_commande.reference_article)[:15], align="C", border=1)
        pdf.cell(col_des, 7, str(line.reference_detail_commande.reference_article.designation_article)[:30], align="L", border=1)
        pdf.cell(col_cab, 7, str(line.reference_detail_commande.reference_article.cod_bar1)[:15], align="C", border=1)
        pdf.cell(col_lot, 7, str(line.reference_detail_commande.nlot)[:15] if line.reference_detail_commande.nlot else '', align="C", border=1)
        pdf.cell(col_dlc, 7, str(line.reference_detail_commande.dlc.strftime("%d/%m/%y"))[:10] if line.reference_detail_commande.dlc else '', align="C", border=1)
        pdf.cell(col_emp, 7, str(line.reference_emplacement)[:15], align="C", border=1)
        pdf.cell(col_qte, 7, str(line.quantite_preparer), align="C", border=1)
        pdf.cell(col_obs, 7, 'Non Disponible', align="C", border=1, ln=1)
    
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_font('arial', 'B', 10)
    pdf.cell(col_ref + col_des + col_cab + col_lot + col_dlc + col_emp, 7, 'TOTAL', fill=True, align="C", border=1)
    pdf.cell(col_qte, 7, str(somme_Q), fill=True, align="C", border=1)

    
    pdf.cell(40, 20, '', 0, 1)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    
    pdf.cell(60, 6, ' Signature Preparateur ', fill=True, align='C', border=1)
    pdf.cell(70, 7, "", align="C")
    pdf.cell(60, 6, ' Signature Controleur ', fill=True, align='C', border=1, ln=1)
    
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0, g=0, b=0)
    pdf.cell(60, 25, "", align='C', border=1)
    pdf.cell(70, 7, "", align="C")
    pdf.cell(60, 25, '', align='C', border=1, ln=1)

    pdf.output('preparation.pdf', 'F')
    return FileResponse(open('preparation.pdf', 'rb'), content_type='application/pdf')



class EmplacementPreparationUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/emplacement-update.html'
    form_class = EmplacementForms
    queryset = Preparation.objects.all()


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Update Emplacement Preparation"
        context['pageview'] = "Preparation" 
        return context
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'article_id': self.kwargs.get('pk')}) # self.kwargs is the kwargs passed to the view
        return kwargs
    @transaction.atomic
    def form_valid(self, form):
        prep = Preparation.objects.get(id=self.kwargs.get('pk'))
        # Verrouiller les deux stocks pour éviter les race conditions
        stock=Stock.objects.select_for_update().get(id=prep.reference_stock.id)
        
        stock.quantite_reserver = stock.quantite_reserver-form.instance.quantite_prevue
        stock.quantiter_dispo = stock.quantiter_dispo+form.instance.quantite_prevue
        
        stock2=Stock.objects.select_for_update().get(
            reference_emplacement=form.instance.reference_emplacement,
            reference_article=prep.reference_detail_commande.reference_article
        )
        stock2.quantite_reserver = stock2.quantite_reserver+form.instance.quantite_prevue
        stock2.quantiter_dispo = stock2.quantiter_dispo-form.instance.quantite_prevue
        stock.observation = 'Update preparation  de :' + str(form.instance.quantite_prevue) + '(distination stock id : ' + str(stock2.id) + ' , ID preparation : ' + str(prep.id) +')'
        stock2.observation = 'Update preparation  de :' + str(form.instance.quantite_prevue) + '(source stock id : ' + str(stock2.id) + ' , ID preparation : ' + str(prep.id) +')'
        
        stock.save()
        stock2.save()
        self.stock = stock2
        
        return super(EmplacementPreparationUpdate,self).form_valid(form)

    def get_success_url(self):
        commande = Preparation.objects.get(id=self.kwargs['pk'])
        commande.reference_stock = self.stock
        commande.reference_emplacement = self.stock.reference_emplacement
        commande.save()
        return reverse('commande_preparation',kwargs={'pk': commande.reference_commande.id })



class FPDF(FPDF):
    def header(self):
        pageNum = self.page_no()
        num_page= self.alias_nb_pages()
        self.set_font("Arial","",11)
        self.cell(35,21,"",align="C",border=1)
        self.image(name='./static/images/logo-rapport.png',x = 12, y = 11 ,w = 32, h = 19)
        self.set_font('Helvetica', 'B', 16)
        self.cell(120,21,"BON DE LIVRAISON",align="C",border=1)
        self.set_font('Helvetica', 'B', 10)
        self.cell(35,7,"FOR.WHS.06",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7,"Version 02",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7," page "+str(pageNum)+" sur "+str(num_page),align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.set_xy(20,30)
    
    def footer(self):
        self.set_y(-15)
        
        # if pageNum >1:
        self.line(40, 280, 170, 280)
        self.set_font('arial', '', 7)
        self.cell(90,4, 'Capital de 60000.00Dh -',0,0,'R')
        self.cell(18,4, 'R.C.: 278663 -',0,0,'R')
        self.cell(23,4, 'Patente: 32481147 ',0,1,'R')
        self.cell(55, 4, 'I.F.: 14422658 ',0,0,'R')
        self.cell(25, 4, 'C.N.S.S.: 9412058 ',0,0,'R')
        self.cell(30, 4, 'I.C.E.: 000082908000050',0,0,'R')
        self.cell(47, 4, 'CERTIFIED Rheinland : ISO 9001V2015',0,0,'R')
        
        
def rapport_tracabilite(request,id):
    file = Commande.objects.get(id=id)
    liste_commandes=ListCommande.objects.filter(reference_commande=id,statut_article='Valider').values()|ListCommande.objects.filter(reference_commande=id,statut_article='Preparer').values()
    # Paramètres visuels
    HEADER_FILL = 230  # Gris très clair
    HEADER_TEXT = 0    # Noir
    DATA_TEXT = 0      # Noir
    BORDER_COLOR = 120 # Gris moyen
    pdf = FPDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.set_font('arial')
    pdf.cell(80,-21,"",align="C")
    pdf.cell(15,-7,"N° : "+str(file.id),align="C")
    
    pdf.cell(40, 20, '',0,1)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    
    pdf.cell(60, 6, ' Expéditeur ',fill = True,align='C', border=1)
    pdf.cell(70,7,"",align="C")
    pdf.cell(60, 6, ' Déstinataire ',fill=True,align='C', border=1,ln=1)
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(60, 20,"" +str(file.nom_transporteur),align='C', border=1)
    pdf.cell(70,7,"",align="C")
    pdf.cell(60, 20,' '+str(file.sous_client),align='C', border=1,ln=1)

    pdf.cell(40, 10, '',0,1)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_font('arial', 'B', 9)
    
    pdf.cell(46,7,"N BL",fill=True,align="C",border=1)
    pdf.cell(68,7,"Client ",fill=True,align="C",border=1)
    pdf.cell(48,7,"N Commande",fill=True,align="C",border=1)
    pdf.cell(28,7,"Date Commande",fill=True,align="C",border=1,ln=1)
    pdf.set_font('arial', 'B', 8)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(46,7,' '+str(file.n_bl),align="C",border=1)
    pdf.cell(68,7,' '+str(file.client),align="C",border=1)
    pdf.cell(48,7,''+str(file.n_commande),align="C",border=1)
    pdf.cell(28,7,''+str(file.date_chargement),align="C",border=1,ln=1)
    pdf.cell(40, 7, '',0,1)
    pdf.set_font('arial', 'B', 9)
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.cell(46,7,"Date Expédition",fill=True,align="C",border=1)
    pdf.cell(48,7,"Date Préparation  ",fill=True,align="C",border=1)
    pdf.cell(48,7,"Nbr Palettes ",fill=True,align="C",border=1)
    pdf.cell(48,7,"Nombre de colis ",fill=True,align="C",border=1,ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.set_font('arial', 'B', 8)
    pdf.cell(46,7,' '+str(file.date_chargement),align="C",border=1)
    pdf.cell(48,7,' '+str(file.date_chargement),align="C",border=1)
    pdf.cell(48,7,' ',align="C",border=1)
    pdf.cell(48,7,' '+str(file.nbr_carton),align="C",border=1,ln=1)
    pdf.cell(40, 7, '',0,1)
    
    

    # En-tête du tableau
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_draw_color(BORDER_COLOR)
    pdf.set_font('arial', 'B', 8)  # Taille réduite à 8 pour les en-têtes
    
    # Largeurs des colonnes ajustées
    col_ref = 30
    col_des = 85
    col_nlot = 25
    col_dlc = 25
    col_qte = 25
    
    pdf.cell(col_ref, 7, "Référence", fill=True, align="C", border=1)
    pdf.cell(col_des, 7, "Désignation", fill=True, align="C", border=1)
    pdf.cell(col_nlot, 7, "N° LOT", fill=True, align="C", border=1)
    pdf.cell(col_dlc, 7, "DLC", fill=True, align="C", border=1)
    pdf.cell(col_qte, 7, "Quantité", fill=True, align="C", border=1, ln=1)

    # Données du tableau
    pdf.set_text_color(DATA_TEXT)
    pdf.set_font('arial', '', 8)  # Taille 8 pour le corps
    
    somme_Q = 0
    for line in liste_commandes:
        if pdf.get_y() > 270:
            pdf.add_page()
            pdf.set_y(40)
            # Réafficher l'en-tête sur la nouvelle page
            pdf.set_fill_color(HEADER_FILL)
            pdf.set_text_color(HEADER_TEXT)
            pdf.set_font('arial', 'B', 8)
            pdf.cell(col_ref, 7, "Référence", fill=True, align="C", border=1)
            pdf.cell(col_des, 7, "Désignation", fill=True, align="C", border=1)
            pdf.cell(col_nlot, 7, "N° LOT", fill=True, align="C", border=1)
            pdf.cell(col_dlc, 7, "DLC", fill=True, align="C", border=1)
            pdf.cell(col_qte, 7, "Quantité", fill=True, align="C", border=1, ln=1)
            pdf.set_text_color(DATA_TEXT)
            pdf.set_font('arial', '', 8)
            
        article = Article.objects.get(id=line['reference_article_id'])
        
        # Référence en gras
        pdf.set_font('arial', 'B', 8)
        pdf.cell(col_ref, 7, str(article)[:15], border=1, align="C")
        
        # Autres données en normal
        pdf.set_font('arial', '', 8)
        pdf.cell(col_des, 7, str(article.designation_article)[:30], align="L", border=1)
        pdf.cell(col_nlot, 7, str(line['nlot']) if line['nlot'] else '', align="L", border=1)
        pdf.cell(col_dlc, 7, str(line['dlc'].strftime("%d/%m/%y")) if line['dlc'] else '', align="C", border=1)
        pdf.cell(col_qte, 7, str(line['quantite_preparer']), align="C", border=1, ln=1)
        
        somme_Q += int(line['quantite_preparer'])



    pdf.set_font('arial', 'B', 10)
    pdf.cell(170,7,'Total',align="C",fill=True,border=1)
    pdf.cell(25,7,str(somme_Q),align="C",border=1,fill=True, ln=1)
    
    pdf.cell(40, 10, '',0,1)
    pdf.cell(64, 6, "Signature de l'Expéditeur ",fill = True,align='C', border=1)
    pdf.cell(64, 6, ' Signature du Transporteur ',fill=True,align='C', border=1)
    pdf.cell(64, 6, ' Signature du Déstinataire ',fill=True,align='C', border=1,ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(64, 26, ' ',align='C', border=1)
    pdf.cell(64, 26, '  ',align='C', border=1)
    pdf.cell(64, 26, '  ',align='C', border=1,ln=1)
    pdf.set_font('arial', '', 7)
    pdf.cell(45, -13, '  ', ln=1)
    pdf.cell(45, -0, '  ', ln=1)
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Nom + Signature + Cachet : ',ln=1)
    pdf.cell(45, -0, '  ',ln=1)
    pdf.cell(20, -4, 'Heure :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Heure :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Heure :',ln=1)
    pdf.cell(45, 0, '  ',ln=1)
    pdf.cell(20, -4, 'Date :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Date :')
    pdf.cell(45, 0, '  ')
    pdf.cell(20, -4, 'Date :',ln=1)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.output('bon_de_livraison.pdf', 'F')
    return FileResponse(open('bon_de_livraison.pdf', 'rb'),  content_type='application/pdf')

    # return redirect('commande_detail',i
    
    

def import_commande_santoy(request):    

    form = UploadFileForm()
    if request.method == 'POST':
        
        if 'form' in request.POST:
           
            form = UploadFileForm(request.POST, request.FILES)
            
            upload_file=request.FILES['file']

            if form.is_valid():
               
                if not upload_file.name.endswith('xlsx') and  not upload_file.name.endswith('XLSX'):
                    messages.warning(request, 'Format invalide')
                  
                    return redirect('commande')

                data = pd.read_excel(upload_file)

                # Supprimer la dernière ligne si elle est vide (tous les champs NaN ou vides)
                if len(data) > 0 and data.tail(1).isnull().all(axis=1).iloc[0]:
                    data = data.iloc[:-1]
                elif len(data) > 0 and all(str(x).strip() == '' or pd.isna(x) for x in data.tail(1).iloc[0]):
                    data = data.iloc[:-1]
                print(data)
                
                compte ='EATON ELECTRIC'
                if len(data)==0:
                    messages.warning(request, 'Aucun detail article detecter')
                  
                    return redirect('commande')
                # Vérifier uniquement la présence des entêtes de colonnes nécessaires
                required_columns = ['Delivery Number', 'Material', 'Picked quantity']
                for col in required_columns:
                    if col not in data.columns:
                        messages.warning(request, f"Colonne {col} non detectée")
                        return redirect('commande')

                # Vérifier que le fichier contient au moins une des colonnes client requises
                if not (('Sold To Name' in data.columns) or ('Ship To Name' in data.columns)):
                    messages.warning(request, "Le fichier doit contenir la colonne 'Sold To Name' ou 'Ship To Name'")
                    return redirect('commande')

                # Déterminer la colonne client présente
                client_column = None
                if 'Sold To Name' in data.columns:
                    client_column = 'Sold To Name'
                elif 'Ship To Name' in data.columns:
                    client_column = 'Ship To Name'

                # Vérifier que les champs requis sont tous remplis pour chaque ligne, y compris la colonne client présente
                required_fields = ['Delivery Number', 'Material', 'Picked quantity', client_column]
                for idx, row in data.iterrows():
                    for field in required_fields:
                        if pd.isna(row[field]) or str(row[field]).strip() == '':
                            messages.warning(request, f"Champ '{field}' manquant ou vide à la ligne {idx+2}")
                            return redirect('commande')
                

                # Consolider les Delivery Number pour créer une liste unique
                delivery_numbers = data['Delivery Number'].astype(str).unique()
                commandes_existantes = []
                clients_non_disponibles = []
                articles_non_disponibles = []

                famille = Famille.objects.get(code_famille='EATON ELECTRIC')

                # Pour chaque Delivery Number, vérifier si la commande existe déjà et si le client existe (consolidé par commande)
                for delivery_number in delivery_numbers:
                    # Filtrer les lignes correspondant à ce Delivery Number
                    subset = data[data['Delivery Number'].astype(str) == delivery_number]
                    # Récupérer le client associé à ce Delivery Number (on suppose qu'il est identique pour toutes les lignes de la commande)
                    client_value = subset[client_column].iloc[0]
                    # Vérifier si la commande existe déjà
                    if Commande.objects.filter(n_commande=delivery_number).exists():
                        commandes_existantes.append(delivery_number)
                    # Vérifier si le client existe (consolidé par commande)
                    if not Fournisseur.objects.filter(nom_fournisseur=client_value).exists():
                        clients_non_disponibles.append(f"Ligne {subset.index[0]+2} : Commande {delivery_number} : Client ({client_value}) Non disponible")

                if commandes_existantes:
                    for num in commandes_existantes:
                        messages.warning(request, f"N : {num} commande existe deja")
                    return redirect('commande')

                # Vérifier la présence des articles (ligne par ligne)
                for i in data.index:
                    if not Article.objects.filter(reference_article=data['Material'][i]).exists():
                        articles_non_disponibles.append(f"Ligne {i+2} : Référence article ({data['Material'][i]}) Non disponible")

                if articles_non_disponibles or clients_non_disponibles:
                    for msg in articles_non_disponibles:
                        messages.add_message(request, messages.INFO, msg)
                    for msg in clients_non_disponibles:
                        messages.add_message(request, messages.INFO, msg)
                    return redirect('commande')

                else :   
                    
                    # Pour chaque ligne, créer la commande si elle n'existe pas, puis créer la ligne de commande
                    commandes_ajoutees = 0
                    liste_commandes_ajoutees = []
                    for idx, row in data.iterrows():
                        reference_commande = str(row['Delivery Number'])
                        reference_article = str(row['Material'])
                        quantite_prevue = row['Picked quantity']

                        # Récupérer l'instance Fournisseur correspondant au client
                        client_instance = Fournisseur.objects.get(nom_fournisseur=row[client_column])

                        # Vérifier si la commande existe déjà
                        commande, created = Commande.objects.get_or_create(
                            n_commande=reference_commande,
                            defaults={
                                'client': client_instance,
                                'famille_commande': famille,
                            }
                        )
                        if created:
                            commandes_ajoutees += 1
                            liste_commandes_ajoutees.append(reference_commande)
                        # Récupérer l'article
                        article = Article.objects.get(reference_article=reference_article)
                        # Créer la ligne de commande
                        ListCommande.objects.create(
                            reference_commande=commande,
                            reference_article=article,
                            quantite_prevue=quantite_prevue,
                            ecart= -quantite_prevue
                        )
                    if commandes_ajoutees > 0:
                        commandes_str = ", ".join(liste_commandes_ajoutees)
                        messages.success(request, f"Importation des commandes effectuée avec succès. {commandes_ajoutees} commande(s) ajoutée(s) : {commandes_str}.")
                    else:
                        messages.success(request, "Importation des commandes effectuée avec succès. Aucune nouvelle commande ajoutée.")

                    return redirect('commande')

               
    return redirect('commande')