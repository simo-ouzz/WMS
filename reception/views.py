from multiprocessing import context
from os import stat
from django.http import HttpResponseRedirect, request,HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View 
from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView  
from django.views.generic.edit import FormMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import ReceptionForms, ArticleForms
from .models import ListProduct, Reception, Article
from master.models import Emplacement,Fournisseur
from django.contrib import messages
from rangement.models import Rangement
from mobile.models import (
    ReceptionMobile, ReceptionPdaMobile,
    ReceptionMobileReception, ReceptionPdaMobileReception, ReceptionTransactionMobile
)
import io
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from fpdf import FPDF
from django.http import FileResponse
from reportlab.lib.pagesizes import letter
from .forms import UploadFileForm
import pandas as pd
from django.db.models import Sum, Count, Q
from django_serverside_datatable.views import ServerSideDatatableView
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError

# Create your views here.

# Reception



class ReceptionListe(LoginRequiredMixin,ListView):
    template_name = 'components/reception/reception-index.html'
    model = Reception
    

    def get_context_data(self, **kwargs):
        
        context = super().get_context_data(**kwargs)
        context["title"] = "Liste de Receptions"
        context['pageview'] = "Reception" 
        context['form'] = UploadFileForm()
        return context
        
class ReceptionKPIDataView(LoginRequiredMixin, View):
    """Vue pour récupérer les données KPI des réceptions"""
    
    def get(self, request, *args, **kwargs):
        try:
            # Calculer les KPI
            total_receptions = Reception.objects.count()
            
            # Répartition par statut
            statut_creer = Reception.objects.filter(statut_reception='Creer').count()
            statut_en_cours = Reception.objects.filter(statut_reception='En cours').count()
            statut_cloturer = Reception.objects.filter(statut_reception='Cloturer').count()
            statut_supprime = Reception.objects.filter(statut_reception='Suprimer').count()
            statut_archiver = Reception.objects.filter(statut_reception='Archiver').count()
            
            # Calculer les quantités totales
            total_quantite_prevue = Reception.objects.aggregate(
                total=Sum('total_quantiter')
            )['total'] or 0
            
            total_quantite_recue = Reception.objects.aggregate(
                total=Sum('total_quantiter_recue')
            )['total'] or 0
            
            # Calculer le pourcentage de réception
            pourcentage_reception = 0
            if total_quantite_prevue > 0:
                pourcentage_reception = round((total_quantite_recue / total_quantite_prevue) * 100, 2)
            
            # Réceptions en retard (date prévue dépassée)
            from datetime import date
            receptions_en_retard = Reception.objects.filter(
                Q(date_prevu_reception__lt=date.today()) & 
                ~Q(statut_reception='Cloturer')
            ).count()
            
            data = {
                'total_receptions': total_receptions,
                'total_quantite_prevue': total_quantite_prevue,
                'total_quantite_recue': total_quantite_recue,
                'pourcentage_reception': pourcentage_reception,
                'receptions_en_retard': receptions_en_retard,
                # Répartition par statut
                'statut_creer': statut_creer,
                'statut_en_cours': statut_en_cours,
                'statut_cloturer': statut_cloturer,
                'statut_supprime': statut_supprime,
                'statut_archiver': statut_archiver,
                'status': 'success'
            }
            
            return JsonResponse(data)
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

class Reception_list(ServerSideDatatableView):
    queryset = Reception.objects.all()

    columns = ['id','reference_reception','reference_reception_2','category_reception','date_prevu_reception','date_reception','nom_fournisseur__nom_fournisseur','origine_reception__nom_origine','total_quantiter','total_quantiter_recue','statut_reception']

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        id_filter = self.request.GET.get('id')
        if id_filter:
            queryset = queryset.filter(id=id_filter)
        
        reference = self.request.GET.get('reference')
        if reference:
            queryset = queryset.filter(reference_reception__icontains=reference)
        
        reference_2 = self.request.GET.get('reference_2')
        if reference_2:
            queryset = queryset.filter(reference_reception_2__icontains=reference_2)
        
        categorie = self.request.GET.get('categorie')
        if categorie:
            queryset = queryset.filter(category_reception__icontains=categorie)
        
        date_prevue_debut = self.request.GET.get('date_prevue_debut')
        if date_prevue_debut:
            queryset = queryset.filter(date_prevu_reception__gte=date_prevue_debut)
        
        date_prevue_fin = self.request.GET.get('date_prevue_fin')
        if date_prevue_fin:
            queryset = queryset.filter(date_prevu_reception__lte=date_prevue_fin)
        
        date_reelle_debut = self.request.GET.get('date_reelle_debut')
        if date_reelle_debut:
            queryset = queryset.filter(date_reception__gte=date_reelle_debut)
        
        date_reelle_fin = self.request.GET.get('date_reelle_fin')
        if date_reelle_fin:
            queryset = queryset.filter(date_reception__lte=date_reelle_fin)
        
        fournisseur = self.request.GET.get('fournisseur')
        if fournisseur:
            queryset = queryset.filter(nom_fournisseur__nom_fournisseur__icontains=fournisseur)
        
        origine = self.request.GET.get('origine')
        if origine:
            queryset = queryset.filter(origine_reception__nom_origine__icontains=origine)
        
        qte_prevue_min = self.request.GET.get('qte_prevue_min')
        if qte_prevue_min:
            queryset = queryset.filter(total_quantiter__gte=qte_prevue_min)
        
        qte_prevue_max = self.request.GET.get('qte_prevue_max')
        if qte_prevue_max:
            queryset = queryset.filter(total_quantiter__lte=qte_prevue_max)
        
        qte_recue_min = self.request.GET.get('qte_recue_min')
        if qte_recue_min:
            queryset = queryset.filter(total_quantiter_recue__gte=qte_recue_min)
        
        qte_recue_max = self.request.GET.get('qte_recue_max')
        if qte_recue_max:
            queryset = queryset.filter(total_quantiter_recue__lte=qte_recue_max)
        
        statut = self.request.GET.get('statut')
        if statut:
            queryset = queryset.filter(statut_reception=statut)
        
        return queryset


class ReceptionCreate(LoginRequiredMixin,CreateView):
    template_name = 'components/reception/nouvelle-reception.html'
    form_class = ReceptionForms
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouvelle Reception"
        context['pageview'] = "Reception" 
        return context
    
    def get_initial(self):
        """
        Définit les valeurs par défaut pour le formulaire
        """
        from django.utils import timezone
        initial = super().get_initial()
        initial['category_reception'] = 'Reception'
        initial['date_prevu_reception'] = timezone.now().date()
        return initial
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Réception créée avec succès. Référence : {self.object.reference_reception}"
        )
        return response

    def get_success_url(self):
        return reverse('reception_detail',kwargs={'pk': self.object.pk })


class ReceptionDetail(LoginRequiredMixin,DetailView):
    template_name = 'components/reception/reception-detail.html'
    model = Reception
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        list_reference =  Article.objects.all()
        product = ListProduct.objects.filter(reference_reception_index = self.kwargs['pk'])
        # Vérifier s'il y a des produits non validés (statut "Creer")
        has_unvalidated = product.filter(statut_product='Creer').exists()
        context["title"] = "Reception Detail"
        context['pageview'] = "Reception" 
        context['products'] = product
        context['instance'] = self.kwargs['pk']
        context['list_reference'] = list_reference
        context['has_unvalidated_products'] = has_unvalidated
        # Statut PDA réception + compteurs par statut
        try:
            rec = context['object']
            rec_mobile = ReceptionMobile.objects.filter(reference_reception=rec.reference_reception).first()
        except Exception:
            rec_mobile = None
        context['reception_mobile'] = rec_mobile
        pda_counts = { 'Creer': 0, 'En attente': 0, 'En cours': 0, 'RANGER': 0, 'total': 0 }
        if rec_mobile:
            qs = ReceptionPdaMobile.objects.filter(reception=rec_mobile)
            for line in qs:
                status = line.statut_rangement_pda or 'Creer'
                if status not in pda_counts:
                    status = 'Creer'
                pda_counts[status] += 1
                pda_counts['total'] += 1
        context['pda_counts'] = pda_counts
        
        # Calculer le pourcentage complété pour rangement
        pda_percent_done = 0
        if pda_counts['total'] > 0:
            pda_percent_done = int((pda_counts['RANGER'] / pda_counts['total']) * 100)
        context['pda_percent_done'] = pda_percent_done
        context['pda_counts_en_attente'] = pda_counts.get('En attente', 0)
        context['pda_counts_en_cours'] = pda_counts.get('En cours', 0)
        
        # Statut PDA réception mobile + compteurs par statut (nouveau module)
        try:
            rec_mobile_reception = ReceptionMobileReception.objects.filter(
                reception_web=rec
            ).first()
        except Exception:
            rec_mobile_reception = None
        context['reception_mobile_reception'] = rec_mobile_reception
        
        # Calculer les KPIs pour réception mobile
        reception_pda_counts = {
            'en_attente': 0,
            'en_cours': 0,
            'receptionner': 0,
            'total': 0
        }
        if rec_mobile_reception:
            qs = ReceptionPdaMobileReception.objects.filter(
                reception_mobile=rec_mobile_reception
            )
            for line in qs:
                status = line.statut_reception_mobile or 'En attente'
                if status == 'En attente':
                    reception_pda_counts['en_attente'] += 1
                elif status == 'En cours':
                    reception_pda_counts['en_cours'] += 1
                elif status == 'Receptionner':
                    reception_pda_counts['receptionner'] += 1
                reception_pda_counts['total'] += 1
        
        context['reception_pda_counts'] = reception_pda_counts
        
        # Calculer le pourcentage complété pour réception mobile
        reception_percent_done = 0
        if reception_pda_counts['total'] > 0:
            reception_percent_done = int(
                (reception_pda_counts['receptionner'] / reception_pda_counts['total']) * 100
            )
        context['reception_percent_done'] = reception_percent_done
        
        # Récupérer les utilisateurs PDA pour le modal
        try:
            from django.contrib.auth.models import User
            pda_users = User.objects.filter(profile__user_type='MOBILE', is_active=True)
        except Exception:
            pda_users = User.objects.none()
        context['pda_users'] = pda_users
        
        # Ajouter les données de réception mobile pour chaque produit
        products = ListProduct.objects.filter(
            reference_reception_index=self.kwargs['pk']
        ).prefetch_related('receptions_mobile')
        
        for product in products:
            mobile_line = product.receptions_mobile.first()
            if mobile_line:
                # Si réception mobile lancée, utiliser les quantités de la ligne mobile
                product.quantite_conforme_mobile = mobile_line.quantite_conforme
                product.quantite_non_conforme_mobile = mobile_line.quantite_non_conforme
                product.statut_reception_mobile = mobile_line.statut_reception_mobile
                product.operateur_pda = mobile_line.user_pda
                product.operateur_web = None  # Si PDA, pas d'opérateur web
            else:
                # Si réception mobile non lancée, quantité conforme = quantité reçue
                product.quantite_conforme_mobile = product.quantite_recue or 0
                product.quantite_non_conforme_mobile = 0
                product.statut_reception_mobile = None
                product.operateur_pda = None
                
                # Récupérer l'opérateur web depuis l'historique (dernière modification de quantite_recue)
                if product.quantite_recue and product.quantite_recue > 0:
                    try:
                        # Récupérer l'historique pour trouver qui a modifié quantite_recue
                        history_records = product.history.all().order_by('-history_date')
                        prev_quantite_recue = None
                        for record in history_records:
                            # Vérifier si quantite_recue a été modifiée dans cet enregistrement
                            if record.history_user:
                                if record.history_type == '~':
                                    # Pour les modifications, comparer avec l'enregistrement précédent
                                    if prev_quantite_recue is not None and prev_quantite_recue != record.quantite_recue:
                                        product.operateur_web = record.history_user
                                        break
                                    prev_quantite_recue = record.quantite_recue
                                elif record.history_type == '+' and record.quantite_recue > 0:
                                    # Si créé avec quantite_recue > 0
                                    product.operateur_web = record.history_user
                                    break
                                prev_quantite_recue = record.quantite_recue
                    except Exception:
                        product.operateur_web = None
                else:
                    product.operateur_web = None
        
        context['products'] = products
        
        return context
    
@csrf_exempt
def create_producte(request):
    if request.method == 'POST':
        try:
            # Récupération des données de base
            reception = Reception.objects.get(id=int(request.POST['instance']))
            article = Article.objects.get(reference_article=request.POST['ref_ar'])
            
            # Vérifier si une réception mobile existe déjà
            rec_mobile_reception = ReceptionMobileReception.objects.filter(
                reception_web=reception
            ).first()
            
            # Si réception mobile existe, initialiser quantite_recue à 0, sinon à quantite_prevue
            quantite_prevue = int(request.POST['quantite_prevue'])
            if rec_mobile_reception:
                quantite_recue = 0
                ecart_product = 0 - quantite_prevue  # Négatif car reçue = 0
            else:
                quantite_recue = quantite_prevue
                ecart_product = quantite_prevue - quantite_prevue  # = 0
            
            # Création du dictionnaire de données
            product_data = {
                'reference_reception_index': reception,
                'reference_article': article,
                'quantite_prevue': quantite_prevue,
                'quantite_recue': quantite_recue,
                'ecart_product': ecart_product
            }
            
            # Gestion conditionnelle des champs
            tracabilite = (article.tracabilite or '').upper()
            
            if 'LOT' in tracabilite:
                if not request.POST.get('nlot'):
                    return JsonResponse({'success': False, 'message': 'Le numéro de lot est requis'}, status=400)
                product_data['n_lot'] = request.POST['nlot']
            
            if 'DLC' in tracabilite:
                if not request.POST.get('dlc'):
                    return JsonResponse({'success': False, 'message': 'La DLC est requise'}, status=400)
                product_data['dlc_article'] = request.POST['dlc']
            
            # Création et sauvegarde
            add_article = ListProduct(**product_data)
            add_article.full_clean()  # Validation du modèle
            add_article.save()
            
            # Si une réception mobile existe déjà, créer ou réinitialiser la ligne ReceptionPdaMobileReception
            if rec_mobile_reception:
                # Vérifier si la ligne existe déjà
                ligne_existante = ReceptionPdaMobileReception.objects.filter(
                    reception_mobile=rec_mobile_reception,
                    list_product=add_article
                ).first()
                
                if ligne_existante:
                    # Réinitialiser les quantités de la ligne existante
                    ligne_existante.quantite_recue = 0
                    ligne_existante.quantite_conforme = 0
                    ligne_existante.quantite_non_conforme = 0
                    ligne_existante.quantite_prevue = quantite_prevue
                    ligne_existante.statut_reception_mobile = 'En attente'
                    ligne_existante.date_statut_en_attente = timezone.now()
                    ligne_existante.save(update_fields=[
                        'quantite_recue', 'quantite_conforme', 'quantite_non_conforme',
                        'quantite_prevue', 'statut_reception_mobile', 'date_statut_en_attente'
                    ])
                else:
                    # Déterminer si n_lot est requis
                    n_lot_requis = False
                    if add_article.n_lot:
                        n_lot_requis = True
                    elif add_article.reference_article and hasattr(add_article.reference_article, 'tracabilite'):
                        n_lot_requis = add_article.reference_article.tracabilite in ['LOT', 'LOT_DLC']
                    
                    # Créer la ligne avec toutes les quantités à 0 (réception mobile lancée)
                    ReceptionPdaMobileReception.objects.create(
                        reception_mobile=rec_mobile_reception,
                        list_product=add_article,
                        reference_article=add_article.reference_article,
                        quantite_prevue=quantite_prevue,
                        quantite_recue=0,
                        quantite_conforme=0,
                        quantite_non_conforme=0,
                        n_lot=add_article.n_lot if add_article.n_lot else None,
                        n_lot_requis=n_lot_requis,
                        statut_article='Prevu',
                        statut_reception_mobile='En attente',
                        date_statut_en_attente=timezone.now()
                    )
            
            # Retourner les données de l'article créé pour affichage
            from django.template.loader import render_to_string
            
            # Initialiser les quantités conforme/non conforme pour l'affichage
            # Si réception mobile lancée, les valeurs seront dans ReceptionPdaMobileReception
            # Sinon, conforme = reçue et non conforme = 0
            if rec_mobile_reception:
                # Vérifier si une ligne mobile existe déjà
                ligne_mobile = ReceptionPdaMobileReception.objects.filter(
                    reception_mobile=rec_mobile_reception,
                    list_product=add_article
                ).first()
                if ligne_mobile:
                    add_article.quantite_conforme_mobile = ligne_mobile.quantite_conforme
                    add_article.quantite_non_conforme_mobile = ligne_mobile.quantite_non_conforme
                    add_article.statut_reception_mobile = ligne_mobile.statut_reception_mobile
                    add_article.operateur_pda = ligne_mobile.user_pda
                else:
                    # Si pas encore créée, valeurs par défaut
                    add_article.quantite_conforme_mobile = 0
                    add_article.quantite_non_conforme_mobile = 0
                    add_article.statut_reception_mobile = None
                    add_article.operateur_pda = None
            else:
                # Si réception mobile non lancée, quantité conforme = quantité reçue
                add_article.quantite_conforme_mobile = add_article.quantite_recue or 0
                add_article.quantite_non_conforme_mobile = 0
                add_article.statut_reception_mobile = None
                add_article.operateur_pda = None
            
            # Préparer les données de l'article pour le template
            article_data = {
                'product': add_article,
                'object': reception,
                'statut_reception': reception.statut_reception
            }
            
            # Générer le HTML de la nouvelle ligne de table
            row_html = render_to_string('components/reception/partials/product_row.html', article_data, request=request)
            
            return JsonResponse({
                'success': True, 
                'message': 'Article ajouté avec succès',
                'product': {
                    'id': add_article.id,
                    'reference': article.reference_article,
                    'designation': article.designation_article,
                    'quantite_prevue': str(add_article.quantite_prevue),
                    'quantite_recue': str(add_article.quantite_recue),
                    'n_lot': str(add_article.n_lot) if add_article.n_lot else '',
                    'dlc': add_article.dlc_article.strftime('%d/%m/%y') if add_article.dlc_article else '',
                    'tracabilite': article.tracabilite or '',
                    'cod_bar1': article.cod_bar1 or '',
                    'statut_product': add_article.statut_product,
                    'ecart_product': str(add_article.ecart_product),
                    'controle_qualite': str(add_article.controle_qualite) if add_article.controle_qualite else ''
                },
                'row_html': row_html
            })
            
        except Reception.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Réception introuvable'}, status=404)
        except Article.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Article introuvable'}, status=404)
        except ValidationError as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    
@csrf_exempt
def update_producte(request):
    if request.method == 'POST':
        try:
            a = ListProduct.objects.get(id=int(request.POST['instance']))
            b = Article.objects.get(reference_article=request.POST['ref_ar'])
            
            # Récupération des valeurs
            quantite_prevue = int(request.POST.get('quantite_prevue', 0))
            quantite_recue = int(request.POST.get('quantite_recue', 0))
            quantite_conforme = int(request.POST.get('quantite_conforme', 0))
            quantite_non_conforme = int(request.POST.get('quantite_non_conforme', 0))
            
            # Validation des quantités >= 0
            if quantite_prevue < 0 or quantite_recue < 0 or quantite_conforme < 0 or quantite_non_conforme < 0:
                return JsonResponse({
                    'success': False,
                    'message': 'Toutes les quantités doivent être supérieures ou égales à 0.'
                }, status=400)
            
            # Validation de la somme
            somme = quantite_conforme + quantite_non_conforme
            if abs(somme - quantite_recue) > 0.01:
                return JsonResponse({
                    'success': False,
                    'message': f'La somme des quantités conforme ({quantite_conforme}) et non conforme ({quantite_non_conforme}) = {somme} doit être égale à la quantité reçue ({quantite_recue}).'
                }, status=400)
            
            # Mise à jour de ListProduct
            a.reference_article = b
            a.quantite_prevue = quantite_prevue
            a.quantite_recue = quantite_recue
            # Écart = reçue - prévue (si prévue > reçue, écart négatif)
            a.ecart_product = quantite_recue - quantite_prevue
            
            if request.POST.get('date_exp'):
                a.date_expiration_article = request.POST['date_exp']
            
            a.save()
            
            # Mettre à jour ReceptionPdaMobileReception si elle existe
            mobile_line = a.receptions_mobile.first()
            if mobile_line:
                mobile_line.quantite_prevue = quantite_prevue
                mobile_line.quantite_recue = quantite_recue
                mobile_line.quantite_conforme = quantite_conforme
                mobile_line.quantite_non_conforme = quantite_non_conforme
                mobile_line.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Article mis à jour avec succès'
            })
            
        except ListProduct.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Article introuvable'
            }, status=404)
        except Article.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Référence article introuvable'
            }, status=404)
        except ValueError as e:
            return JsonResponse({
                'success': False,
                'message': f'Erreur de format: {str(e)}'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erreur lors de la mise à jour: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'message': 'Méthode non autorisée'
    }, status=405)

def reception_valider(request, id):
    file = Reception.objects.get(id=id)
    file.statut_reception = 'En cours'
    file.date_statut_en_cours = timezone.now()
    file.save()
    messages.success(request, 'Réception lancée avec succès - Vous pouvez maintenant ajouter les articles')
    return redirect('reception_detail', file.id)

def reception_cloturer(request, id):
    file = Reception.objects.get(id=id)
    product_count = ListProduct.objects.filter(reference_reception_index=file.id, statut_product='Creer').count()
    if product_count == 0:
        file.statut_reception = 'Cloturer'
        recep = ListProduct.objects.filter(reference_reception_index=file.id, statut_product='Valider')
        sum_of_units = recep.aggregate(total_units=Sum('quantite_recue'))
        file.total_quantiter_recue = sum_of_units['total_units']
        file.date_cloture_reception = timezone.now()
        file.date_statut_cloturer = timezone.now()
        file.save()
        messages.success(request, 'Réception clôturée avec succès')
    else:
        messages.warning(request, 'Merci de Valider tout les lignes Détail Reception!')
        return redirect('reception_detail', file.id)
    return redirect('reception_detail', file.id)

def reception_delete(request, id):
    file= Reception.objects.get(id=id)
    file.statut_reception = 'Suprimer'
    file.date_statut_suprimer =timezone.now()
    file.save()
    return redirect('reception')



class ReceptionUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/reception/nouvelle-reception.html'
    form_class = ReceptionForms
    queryset = Reception.objects.all()
    
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouvelle Reception"
        context['pageview'] = "Reception" 
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Réception modifiée avec succès.')
        return response

    def get_success_url(self):
        return reverse('reception_detail',kwargs={'pk': self.kwargs['pk'] })

class ArticleCreate(LoginRequiredMixin,CreateView):
    template_name = 'components/reception/nouveaux-article.html'
    form_class = ArticleForms

    def form_valid(self, form):
        form.instance.reference_reception_index= Reception.objects.get(id=self.kwargs['article_id'])
        form.instance.ecart_product = form.instance.quantite_recue - form.instance.quantite_prevue
        form.save()
        return super(ArticleCreate,self).form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouveaux Article"
        context['pageview'] = "Reception" 
        return context

    def get_success_url(self):
        return reverse('reception_detail',kwargs={'pk': self.kwargs['article_id'] })

class ArticleUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/reception/nouveaux-article.html'
    form_class = ArticleForms
    queryset = ListProduct.objects.all()



    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouveaux Article"
        context['pageview'] = "Reception" 
        return context
    
    def form_valid(self, form):
        form.instance.ecart_product = form.instance.quantite_recue - form.instance.quantite_prevue
        form.save()
        return super(ArticleUpdate,self).form_valid(form)

    def get_success_url(self):
        reception = ListProduct.objects.get(id=self.kwargs['pk'])
        return reverse('reception_detail',kwargs={'pk': reception.reference_reception_index.id })



  
def update_view(request, id):
    file= ListProduct.objects.get(id=id)
    if file.quantite_recue != 0 :
        rangement = Rangement.objects.create()
        rangement.reference_reception = file.reference_reception_index
        rangement.reference_detail_reception = file
        rangement.reference_article = file.reference_article
        rangement.quantite_ranger = file.quantite_recue
        if file.reference_article.emplacement_preferer is not None :
            rangement.reference_emplacement = file.reference_article.emplacement_preferer
        rangement.save()

        # Si la réception est en mode PDA (ReceptionMobile existe), créer/mettre à jour la ligne PDA correspondante
        try:
            rec_mobile = ReceptionMobile.objects.filter(reference_reception=file.reference_reception_index.reference_reception).first()
        except Exception:
            rec_mobile = None
        if rec_mobile:
            # Créer la ligne PDA même si la réception est déjà lancée (validation partielle)
            # Ne pas vérifier les doublons car on veut créer toutes les lignes
            from mobile.models import ReceptionPdaMobile
            rpm = ReceptionPdaMobile.objects.create(
                reception=rec_mobile,
                reference_article=rangement.reference_article,
                reference_emplacement=None,  # Ne pas remplir au lancement
                quantite_ranger=rangement.quantite_ranger or 0,
                lpn=rangement.lpn if rangement.lpn and rangement.lpn.strip() else None,  # Copier le LPN si présent
            )
            # Statut initial toujours "En attente" lors de la création
            rpm.statut_rangement_pda = 'En attente'
            rpm.date_statut_en_attente = timezone.now()
            rpm.save(update_fields=['statut_rangement_pda', 'date_statut_en_attente'])

    file.statut_product = 'Valider'
    file.save()
    return redirect('reception_detail',file.reference_reception_index.id)

def delete_view(request, id):
    file= ListProduct.objects.get(id=id)
    file.statut_product = 'Suprimer'
    file.save()
    messages.success(request, 'Produit supprimé avec succès.')
    return redirect('reception_detail',file.reference_reception_index.id)

def create_view(request, id):
    file= ListProduct.objects.get(id=id)
    file.statut_product = 'Creer'
    file.save()
    return redirect('reception_detail',file.reference_reception_index.id)

def dupliquer_detail(request, id):
    file= ListProduct.objects.get(id=id)
    file.pk = None
    file.save()
    return redirect('reception_detail',file.reference_reception_index.id)


def valider_tout_reception(request, id):
    
    details = ListProduct.objects.filter(reference_reception_index = id ,statut_product = 'Creer' )
    # Déterminer si la réception est en mode PDA
    try:
        rec_obj = Reception.objects.get(id=id)
        rec_mobile = ReceptionMobile.objects.filter(reference_reception=rec_obj.reference_reception).first()
    except Exception:
        rec_mobile = None
    for detail in details :
        if detail.statut_product == 'Creer' and detail.quantite_recue != 0 :
            detail.statut_product = 'Valider'
            detail.save()
            rangement = Rangement.objects.create()
            rangement.reference_reception = detail.reference_reception_index
            rangement.reference_detail_reception = detail
            rangement.reference_article = detail.reference_article
            rangement.quantite_ranger = detail.quantite_recue
            if detail.reference_article.emplacement_preferer is not None :
                rangement.reference_emplacement = detail.reference_article.emplacement_preferer
            rangement.save()

            # Créer la ligne PDA si la réception est en PDA (même si déjà lancée)
            if rec_mobile:
                from mobile.models import ReceptionPdaMobile
                # Créer toutes les lignes sans vérifier les doublons (validation partielle)
                rpm = ReceptionPdaMobile.objects.create(
                    reception=rec_mobile,
                    reference_article=rangement.reference_article,
                    reference_emplacement=None,  # Ne pas remplir au lancement
                    quantite_ranger=rangement.quantite_ranger or 0,
                    lpn=rangement.lpn if rangement.lpn and rangement.lpn.strip() else None,  # Copier le LPN si présent
                )
                # Statut initial toujours "En attente" lors de la création
                rpm.statut_rangement_pda = 'En attente'
                rpm.date_statut_en_attente = timezone.now()
                rpm.save(update_fields=['statut_rangement_pda', 'date_statut_en_attente'])
        if detail.statut_product == 'Creer' and detail.quantite_recue == 0 :
            detail.statut_product = 'Valider'
            detail.save()
    
    # Compter le nombre d'articles validés
    validated_count = ListProduct.objects.filter(
        reference_reception_index=id, 
        statut_product='Valider'
    ).count()
    
    messages.success(
        request, 
        f'Détails réception validés avec succès - {validated_count} article(s) validé(s) et prêt(s) pour le rangement'
    )
    return redirect('reception_detail', id)


class FPDFRECEPTION(FPDF):
    def header(self):
        pageNum = self.page_no()
        num_page= self.alias_nb_pages()
        self.set_font("Arial","",11)
        self.cell(35,21,"",align="C",border=1)
        self.image(name='./static/images/logo-rapport.png',x = 12, y = 11 ,w = 32, h = 19)
        self.set_font('Helvetica', 'B', 16)
        self.cell(120,21,"BON DE RECEPTION ",align="C",border=1)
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
        self.cell(18,4, 'R.C.: 478889 -',0,0,'R')
        self.cell(23,4, 'Patente: 646879898 ',0,1,'R')
        self.cell(55, 4, 'I.F.: 1254547 ',0,0,'R')
        self.cell(25, 4, 'C.N.S.S.: 87878 ',0,0,'R')
        self.cell(30, 4, 'I.C.E.: 647979879787897',0,0,'R')
        self.cell(47, 4, 'CERTIFIED Rheinland : ISO 9001V2015',0,0,'R')
        

def bon_reception(request, id):
    file = Reception.objects.get(id=id)
    liste_commandes = ListProduct.objects.filter(reference_reception_index=id, statut_product='Valider')

    pdf = FPDFRECEPTION('P', 'mm', 'A4')
    pdf.add_page()
    
    # Paramètres visuels modifiés (le reste inchangé)
    HEADER_FILL = 230  # Gris très clair
    HEADER_TEXT = 0    # Noir
    DATA_TEXT = 0      # Noir  
    BORDER_COLOR = 120 # Gris moyen
    REF_COLOR = 200    # Gris moyen pour référence

    # Première ligne d'informations
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_draw_color(BORDER_COLOR)
    pdf.set_font('arial', 'B', 8)  # Taille réduite à 8 pour les en-têtes
    
    pdf.cell(80, -21, "", align="C")
    pdf.cell(15, -7, "N° : " + str(file.id), align="C")
    pdf.cell(40, 20, '', 0, 1)
    
    # Première ligne d'informations
    pdf.cell(25, 10, ' Date ', fill=True, align='C', border=1)
    pdf.cell(55, 10, ' Client ', fill=True, align='C', border=1)
    pdf.cell(65, 10, ' N° RECEPTION ', fill=True, align='C', border=1)
    pdf.cell(45, 10, ' N° BL (INBOUND) ', fill=True, align='C', border=1, ln=1)
    
    # Données première ligne
    pdf.set_fill_color(DATA_TEXT)
    pdf.set_text_color(DATA_TEXT)
    pdf.set_font('arial', '', 7)
    # Gérer le cas où date_reception est None - utiliser date de clôture si disponible, sinon date de lancement
    if file.date_cloture_reception:
        date_reception_str = file.date_cloture_reception.strftime("%d/%m/%y")
    elif file.date_statut_en_cours:
        date_reception_str = file.date_statut_en_cours.strftime("%d/%m/%y")
    elif file.date_reception:
        date_reception_str = file.date_reception.strftime("%d/%m/%y")
    else:
        date_reception_str = "-"
    pdf.cell(25, 10, date_reception_str, align='C', border=1)
    pdf.cell(55, 10, ' ' + str(file.nom_fournisseur) if file.nom_fournisseur else "-", align='C', border=1)
    pdf.cell(65, 10, ' ' + str(file.reference_reception) if file.reference_reception else "-", align='C', border=1)
    pdf.cell(45, 10, ' ' + str(file.reference_reception_2) if file.reference_reception_2 else "-", align='C', border=1, ln=1)
    pdf.cell(40, 10, '', 0, 1)
  
    # En-tête du tableau
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_font('arial', 'B', 8)
    
    # Largeurs des colonnes ajustées
    col_ref = 24
    col_des = 80
    col_nlot = 25
    col_dlc = 15
    col_unit = 10
    col_prev = 13
    col_recu = 13
    col_ecart = 10
    
    pdf.cell(col_ref, 10, "Référence", fill=True, align="C", border=1)
    pdf.cell(col_des, 10, "Désignation", fill=True, align="C", border=1)
    pdf.cell(col_nlot, 10, "N° LOT", fill=True, align="C", border=1)
    pdf.cell(col_dlc, 10, "DLC", fill=True, align="C", border=1)
    pdf.cell(col_unit, 10, "UNIT", fill=True, align="C", border=1)
    pdf.cell(col_prev, 10, "Prévue", fill=True, align="C", border=1)
    pdf.cell(col_recu, 10, "Recue", fill=True, align="C", border=1)
    pdf.cell(col_ecart, 10, "Ecart", fill=True, align="C", border=1, ln=1)
    
    # Données du tableau
    pdf.set_text_color(DATA_TEXT)
    pdf.set_font('arial', '', 8)  # Taille 8 pour le corps
    
    somme_Q_P = 0
    somme_Q_R = 0
    
    for line in liste_commandes:
        if pdf.get_y() > 270:
            pdf.add_page()
            pdf.set_y(40)
            # Réafficher l'en-tête sur la nouvelle page
            pdf.set_fill_color(HEADER_FILL)
            pdf.set_text_color(HEADER_TEXT)
            pdf.set_font('arial', 'B', 8)
            pdf.cell(col_ref, 10, "Référence", fill=True, align="C", border=1)
            pdf.cell(col_des, 10, "Désignation", fill=True, align="C", border=1)
            pdf.cell(col_nlot, 10, "N° LOT", fill=True, align="C", border=1)
            pdf.cell(col_dlc, 10, "DLC", fill=True, align="C", border=1)
            pdf.cell(col_unit, 10, "UNIT", fill=True, align="C", border=1)
            pdf.cell(col_prev, 10, "Prévue", fill=True, align="C", border=1)
            pdf.cell(col_recu, 10, "Recue", fill=True, align="C", border=1)
            pdf.cell(col_ecart, 10, "Ecart", fill=True, align="C", border=1, ln=1)
            pdf.set_fill_color(DATA_TEXT)
            pdf.set_font('arial', '', 6)
        
        
        # Référence en gras
        pdf.set_font('arial', 'B', 8)  # Gras pour la référence
        pdf.cell(col_ref, 7, str(line.reference_article.reference_article)[:15], 
                border=1, align="C")
        
        # Autres données en normal
        pdf.set_font('arial', '', 8)
        pdf.cell(col_des, 7, str(line.reference_article.designation_article)[:30], align="L", border=1)
        pdf.cell(col_nlot, 7, str(line.n_lot or ''), align="L", border=1)
        pdf.cell(col_dlc, 7, str(line.dlc_article.strftime('%d/%m/%y') if line.dlc_article else ''), align="C", border=1)
        pdf.cell(col_unit, 7, str(line.reference_article.unite_mesure or ''), align="C", border=1)
        pdf.cell(col_prev, 7, str(line.quantite_prevue), align="C", border=1)
        pdf.cell(col_recu, 7, str(line.quantite_recue), align="C", border=1)
        
        ecart = line.quantite_prevue - line.quantite_recue
        pdf.cell(col_ecart, 7, str(ecart), align="C", border=1, ln=1)
        
        somme_Q_P += int(line.quantite_prevue)
        somme_Q_R += int(line.quantite_recue)

    # Pied de page
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.set_font('arial', 'B', 8)
    pdf.cell(col_ref + col_des + col_unit + col_nlot + col_dlc, 7, 'TOTAL', fill=True, align="C", border=1)
    pdf.cell(col_prev, 7, str(somme_Q_P), fill=True, align="C", border=1)
    pdf.cell(col_recu, 7, str(somme_Q_R), fill=True, align="C", border=1, ln=1)    
    
    # Signature
    pdf.cell(40, 10, '', ln=1)
    pdf.cell(115, 7, '', align="C")
    pdf.set_fill_color(HEADER_FILL)
    pdf.set_text_color(HEADER_TEXT)
    pdf.cell(75, 8, 'Signature Responsable Exploitation', fill=True, border=1, align="C", ln=1) 
    pdf.set_fill_color(DATA_TEXT)
    pdf.set_text_color(DATA_TEXT)
    pdf.cell(115, 18, '', align="C")
    pdf.cell(75, 20, '', border=1, align="C", ln=1)       
        
    pdf.output('bon_de_reception.pdf', 'F')
    return FileResponse(open('bon_de_reception.pdf', 'rb'), content_type='application/pdf')

class FPDF(FPDF):
    def header(self):
        pageNum = self.page_no()
        num_page= self.alias_nb_pages()
        self.set_font("Arial","",11)
        self.cell(35,21,"",align="C",border=1)
        self.image(name='./static/images/logo-rapport.png',x = 12, y = 11 ,w = 32, h = 19)
        self.set_font('Helvetica', 'B', 12)
        self.cell(120,21,"FICHE DE RECEPTION ET DE DECHARGEMENT",align="C",border=1)
        self.set_font('Helvetica', 'B', 10)
        self.cell(35,7,"FOR.WHS.06",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7,"Version 02",align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.cell(35,7," page "+str(pageNum)+" sur "+str(num_page),align="C",border=1,ln=1)
        self.cell(155,7,"",align="C")
        self.set_xy(20,30)
    
def bon_reception_dechargement(request, id):
   
  
    file = Reception.objects.get(id=id)
   
    liste_commandes=ListProduct.objects.filter(reference_reception_index=id,statut_product='Valider')|ListProduct.objects.filter(reference_reception_index=id,statut_product='Creer')
  

    pdf = FPDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.cell(80,-21,"",align="C")
    pdf.cell(15,-7,"N° : "+str(file.id),align="C")
    pdf.cell(40, 20, '',0,1)
    pdf.set_fill_color(r=96,g=96,b=96)
    pdf.set_text_color(r=255,g=255,b=255)
    
    # En-tête du tableau - largeurs alignées avec les données
    pdf.cell(45, 10, ' Date ', fill=True, align='C', border=1)
    pdf.cell(55, 10, ' Client ', fill=True, align='C', border=1)
    pdf.cell(45, 10, ' N° Commande ', fill=True, align='C', border=1)
    pdf.cell(45, 10, ' N° BL (INBOUND) ', fill=True, align='C', border=1, ln=1)
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0, g=0, b=0)
    # Utiliser la date de lancement de la réception (date_statut_en_cours)
    if file.date_statut_en_cours:
        date_reception_str = file.date_statut_en_cours.strftime("%d/%m/%y")
    else:
        date_reception_str = "-"
    # Données du tableau - largeurs identiques à l'en-tête
    pdf.cell(45, 10, date_reception_str, align='C', border=1)
    pdf.cell(55, 10, str(file.nom_fournisseur) if file.nom_fournisseur else "-", align='C', border=1)
    pdf.cell(45, 10, str(file.reference_reception) if file.reference_reception else "-", align='C', border=1)
    pdf.cell(45, 10, str(file.reference_reception_2) if file.reference_reception_2 else "-", align='C', border=1, ln=1)
    pdf.cell(40, 10, '',0,1)
    pdf.set_text_color(r=255,g=255,b=255)
    
    pdf.set_font('arial', 'B', 10)
    pdf.cell(45, 10, ' Quai de préparation ',fill = True,align='C', border=1)
    pdf.cell(55, 10, ' Agent ',fill = True,align='C', border=1)
    pdf.cell(45, 10, ' Matériel ',fill = True,align='C', border=1)
    pdf.cell(45, 10, ' Observations ',fill=True,align='C', border=1,ln=1)
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(45, 10," A9 ",align='C', border=1)
    pdf.cell(55, 10,' ',align='C', border=1)
    pdf.cell(45, 10,' ',align='C', border=1)
    pdf.cell(45, 10,' ',align='C', border=1,ln=1)
    pdf.cell(40, 10, '',0,1)
  
    pdf.set_text_color(r=255,g=255,b=255)
    
    pdf.set_font('arial', 'B', 8)
    pdf.cell(35,10,"Reference article",fill=True,align="C",border=1)
    pdf.cell(90,10,"Désignation ",fill=True,align="C",border=1)
    pdf.cell(15,10,"Prevue",fill=True,align="C",border=1)
    pdf.cell(15,10,"Recue",fill=True,align="C",border=1)
    pdf.cell(34,10,"Observations",fill=True, align="C",border=1,ln=1)
    
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.set_font('arial', '', 7)
    somme_QP=0
    for line in (liste_commandes): 
        if pdf.get_y() > 270:  # Limite pour ajouter une nouvelle page
            pdf.add_page()
            pdf.set_y(40)
            pdf.set_text_color(r=255,g=255,b=255)
    
            pdf.set_font('arial', 'B', 8)
            pdf.cell(35,10,"Reference article",fill=True,align="C",border=1)
            pdf.cell(90,10,"Désignation ",fill=True,align="C",border=1)
            pdf.cell(15,10,"Prevue",fill=True,align="C",border=1)
            pdf.cell(15,10,"Recue",fill=True,align="C",border=1)
            pdf.cell(34,10,"Observations",fill=True, align="C",border=1,ln=1)
            pdf.set_text_color(r=0,g=0,b=0)
            pdf.set_font('arial', '', 7)
        pdf.cell(35,7,str(line.reference_article),align="C",border=1)
        pdf.cell(90,7,str(line.reference_article.designation_article),align="C",border=1)
        pdf.cell(15,7,str(line.quantite_prevue),align="C",border=1)
        pdf.cell(15,7,'',align="C",border=1)
        pdf.cell(34,7,'',align="C",border=1,ln=1)
        somme_QP+=int(line.quantite_prevue)

    pdf.set_text_color(r=255,g=255,b=255)
    pdf.cell(35,7,'')
    pdf.set_font('arial', 'B', 10)
    pdf.cell(90,7,'TOTAL  ',fill=True,align="C",border=1)
    pdf.cell(15,7,str(somme_QP),fill=True,align="C",border=1)    
    pdf.cell(15,7,'',fill=True,align="C",border=1,ln=1)    
    pdf.cell(35,7,'',ln=1)
    pdf.cell(115,7,'',align="C")
    pdf.set_text_color(r=255,g=255,b=255)
    pdf.cell(75,8,'Signature Agent ',fill=True,border=1,align="C",ln=1) 
    pdf.set_text_color(r=0,g=0,b=0)
    pdf.cell(115,18,'',align="C")
    pdf.cell(75,20,'',border=1,align="C",ln=1)       
        
 
    pdf.output('bon_de_reception&dechargement.pdf', 'F')
    return FileResponse(open('bon_de_reception&dechargement.pdf', 'rb'),  content_type='application/pdf')


def import_reception(request):    

    form = UploadFileForm()
    if request.method == 'POST':
        
        if 'form' in request.POST:
           
            form = UploadFileForm(request.POST, request.FILES)
            
            upload_file=request.FILES['file']

            if form.is_valid():
               
                if not upload_file.name.endswith('xlsx') and  not upload_file.name.endswith('XLSX'):
                    messages.warning(request, 'Format invalide')
                  
                    return redirect('reception')

                data=pd.read_excel(upload_file)
                
                
                if len(data)==0:
                    messages.warning(request, 'Aucun detail article detecter')
                  
                    return redirect('reception')
                try:
                    reference_reception = data['Reference Reception'][0]
                except: 
                    messages.warning(request, 'Colonne Reference Reception non detecter')
                    return redirect('reception')
                try:
                    article = data['Reference'][0]
                except: 
                    messages.warning(request, 'Colonne Reference non detecter')
                    return redirect('reception')
                try:
                    quantite = data['Quantity'][0]
                except: 
                    messages.warning(request, 'Colonne Quantity non detecter')
                    return redirect('reception')
                try:
                    n_bl = data['N BL'][0]
                except: 
                    messages.warning(request, 'Colonne N BL non detecter')
                    return redirect('reception')
                try:
                    fournisseur = data['Fournisseur'][0]
                except: 
                    messages.warning(request, 'Colonne Fournisseur non detecter')
                    return redirect('reception')

                
                if Fournisseur.objects.filter(nom_fournisseur=fournisseur).exists() :

                    fournisseur = Fournisseur.objects.get(nom_fournisseur=fournisseur)
                else :
                    messages.warning(request, 'Le Frournisseur '+str(fournisseur)+ ' n existe pas')
                    return redirect('reception')

                if Reception.objects.filter(reference_reception=reference_reception).exists():
                    messages.warning(request, 'N  '+str(reference_reception)+ 'commande existe deja')
                  
                    return redirect('reception')
                
                
                category ='Reception'
                
                

                detail = []
                j = 0
                for i in data.index:

                    if Article.objects.filter(reference_article = data['Reference'][i]).exists():
                        article=Article.objects.get(reference_article = data['Reference'][i])
                        d= ListProduct(reference_article=article,quantite_prevue=data['Quantity'][i])
                        detail.append(d)
                    else : 
                        j = j+1
                        messages.add_message(request, messages.INFO,'Ligne '+ str(i+2) +': Reférence article ('+ str(data['Reference'][i])+ ') Non reconnue' 
                                 )
                
                if j != 0 :
                    
                    
                    return redirect('reception')
                else :    
                    


                    
                    c= Reception(reference_reception=reference_reception ,reference_reception_2=n_bl,nom_fournisseur=fournisseur,category_reception=category)
                    
                    c.save()
                    
                    reception = Reception.objects.get(reference_reception=reference_reception)
                    for k in detail : 
                        detail_reception = ListProduct(reference_reception_index=reception,reference_article=k.reference_article,quantite_prevue=k.quantite_prevue,quantite_recue= k.quantite_prevue)
                        detail_reception.save()

                    
                    return redirect('reception_detail',reception.id)

               
    return redirect('reception')

def controle_detail(request, pk):
    from .models import Reception, ListProduct
    object = Reception.objects.get(pk=pk)
    products = ListProduct.objects.filter(reference_reception_index=pk)
    context = {
        'object': object,
        'products': products
    }
    return render(request, 'components/reception/controle-detail.html', context)


from django.views.decorators.http import require_POST

@require_POST
def lancer_reception_mobile_pda(request, pk):
    """
    Vue pour lancer la réception sur PDA (créer ReceptionMobileReception + lignes)
    """
    try:
        reception = Reception.objects.get(pk=pk)
    except Reception.DoesNotExist:
        messages.error(request, 'Réception introuvable')
        return redirect('reception_detail', pk=pk)
    
    # Vérifier que la réception est en cours
    if reception.statut_reception != 'En cours':
        messages.error(request, 'La réception doit être en cours pour être lancée sur PDA')
        return redirect('reception_detail', pk=pk)
    
    # Récupérer l'utilisateur PDA sélectionné
    pda_user_id = request.POST.get('pda_user_id')
    user = None
    if pda_user_id:
        try:
            from django.contrib.auth.models import User
            user = User.objects.get(id=pda_user_id)
        except User.DoesNotExist:
            messages.error(request, 'Utilisateur PDA introuvable')
            return redirect('reception_detail', pk=pk)
    
    # Vérifier si ReceptionMobileReception existe déjà
    rec_mobile_reception, created = ReceptionMobileReception.objects.get_or_create(
        reception_web=reception,
        defaults={
            'reference_reception': reception.reference_reception,
            'reference_reception_2': reception.reference_reception_2 or '',
            'compte_reception': str(reception.compte_reception.id) if reception.compte_reception else '',
            'nom_fournisseur': reception.nom_fournisseur.nom_fournisseur if reception.nom_fournisseur else '',
            'statut_reception_mobile': 'En attente',
            'date_statut_en_attente': timezone.now()
        }
    )
    
    if not created and rec_mobile_reception.statut_reception_mobile == 'Cloturer':
        messages.error(request, 'La réception mobile est déjà clôturée')
        return redirect('reception_detail', pk=pk)
    
    # Générer les lignes depuis ListProduct (uniquement statut="Creer")
    list_products = ListProduct.objects.filter(
        reference_reception_index=reception,
        statut_product='Creer'
    )
    
    # Réinitialiser les quantités pour toutes les lignes ListProduct lancées sur PDA
    for list_product in list_products:
        # Réinitialiser quantite_recue à 0
        list_product.quantite_recue = 0
        # Mettre à jour l'écart = quantite_recue - quantite_prevue (négatif car reçue = 0)
        list_product.ecart_product = 0 - (list_product.quantite_prevue or 0)
        list_product.save(update_fields=['quantite_recue', 'ecart_product'])
    
    lignes_crees = 0
    lignes_reinitialisees = 0
    for list_product in list_products:
        # Vérifier si la ligne existe déjà
        ligne_existante = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=rec_mobile_reception,
            list_product=list_product
        ).first()
        
        if ligne_existante:
            # Réinitialiser les quantités de la ligne existante
            ligne_existante.quantite_recue = 0
            ligne_existante.quantite_conforme = 0
            ligne_existante.quantite_non_conforme = 0
            ligne_existante.statut_reception_mobile = 'En attente'
            ligne_existante.date_statut_en_attente = timezone.now()
            # Assigner l'utilisateur PDA si fourni
            if user:
                ligne_existante.user_pda = user
            ligne_existante.save(update_fields=[
                'quantite_recue', 'quantite_conforme', 'quantite_non_conforme',
                'statut_reception_mobile', 'date_statut_en_attente', 'user_pda'
            ])
            lignes_reinitialisees += 1
        else:
            # Déterminer si n_lot est requis
            n_lot_requis = False
            if list_product.n_lot:
                n_lot_requis = True
            elif list_product.reference_article and hasattr(list_product.reference_article, 'tracabilite'):
                n_lot_requis = list_product.reference_article.tracabilite in ['LOT', 'LOT_DLC']
            
            ligne = ReceptionPdaMobileReception.objects.create(
                reception_mobile=rec_mobile_reception,
                list_product=list_product,
                reference_article=list_product.reference_article,
                quantite_prevue=list_product.quantite_prevue or 0,
                quantite_recue=0,
                quantite_conforme=0,
                quantite_non_conforme=0,
                n_lot=list_product.n_lot if list_product.n_lot else None,
                n_lot_requis=n_lot_requis,
                statut_article='Prevu',
                statut_reception_mobile='En attente',
                date_statut_en_attente=timezone.now()
            )
            # Assigner l'utilisateur PDA si fourni
            if user:
                ligne.user_pda = user
                ligne.save(update_fields=['user_pda'])
            lignes_crees += 1
    
    # Mettre à jour le statut de la réception mobile
    rec_mobile_reception.statut_reception_mobile = 'En cours'
    rec_mobile_reception.date_statut_en_cours = timezone.now()
    rec_mobile_reception.save()
    
    if lignes_crees > 0 and lignes_reinitialisees > 0:
        messages.success(
            request,
            f'Réception lancée sur PDA avec succès. {lignes_crees} ligne(s) créée(s), {lignes_reinitialisees} ligne(s) réinitialisée(s).'
        )
    elif lignes_crees > 0:
        messages.success(
            request,
            f'Réception lancée sur PDA avec succès. {lignes_crees} ligne(s) créée(s).'
        )
    elif lignes_reinitialisees > 0:
        messages.success(
            request,
            f'Réception relancée sur PDA avec succès. {lignes_reinitialisees} ligne(s) réinitialisée(s).'
        )
    else:
        messages.info(request, 'Aucune ligne à lancer sur PDA.')
    
    return redirect('reception_detail', pk=pk)


class ReceptionMobileDetailView(LoginRequiredMixin, DetailView):
    """
    Vue pour afficher les détails de la réception mobile (traçabilité)
    """
    template_name = 'components/reception/reception-mobile-detail.html'
    model = ReceptionMobileReception
    context_object_name = 'reception_mobile'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Détails Réception PDA'
        context['pageview'] = 'Réception'
        
        reception_mobile = context['object']
        
        # Récupérer toutes les lignes avec leurs transactions
        lignes = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=reception_mobile
        ).select_related('reference_article', 'list_product', 'user_pda').prefetch_related('transactions')
        
        # Récupérer toutes les transactions pour cette réception mobile
        transactions = ReceptionTransactionMobile.objects.filter(
            reception_pda_mobile_reception__reception_mobile=reception_mobile
        ).select_related('reference_article', 'user_pda', 'reception_pda_mobile_reception').order_by('-date_transaction')
        
        # Calculer les statistiques globales
        total_prevue = sum(l.quantite_prevue for l in lignes)
        total_recue = sum(l.quantite_recue for l in lignes)
        total_conforme = sum(l.quantite_conforme for l in lignes)
        total_non_conforme = sum(l.quantite_non_conforme for l in lignes)
        
        context['lignes'] = lignes
        context['transactions'] = transactions
        context['total_prevue'] = total_prevue
        context['total_recue'] = total_recue
        context['total_conforme'] = total_conforme
        context['total_non_conforme'] = total_non_conforme
        
        return context