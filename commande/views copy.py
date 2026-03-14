from django.http import request,HttpResponse
from django.shortcuts import redirect, render
from django.views import View   
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView  
from .models import Commande, ListCommande, Preparation
from django.urls import reverse
from .forms import CommandeForms, ArticleForms, PreparationForms,LivraisonForms,EmplacementForms
from django.contrib import messages
from django.http import HttpResponseRedirect, request
from master.models import Stock,Emplacement,Compte,Article,Fournisseur,MouvementStock
from django.http import FileResponse
import io
from .forms import UploadFileForm
import pandas as pd
import numpy as np
from datetime import datetime
from fpdf import FPDF

import numpy as np
from django.db.models import Sum
from django.http import JsonResponse
from django_serverside_datatable.views import ServerSideDatatableView
from django.utils import timezone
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

class Commande_list(ServerSideDatatableView):
    queryset = Commande.objects.all()

    columns = ['id','n_commande','client__nom_fournisseur','date_created_commande','date_prevu_commande','date_chargement','sous_client','compte_commande__name_compte','quantite','quantite_preparer','statut_commande']

class NouvelleCommandeView(LoginRequiredMixin,CreateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = CommandeForms
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Nouvelle Commande"
        context['pageview'] = "Commande" 
        return context

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.object.pk })

def new_command(request):
    if request.method == 'POST':
        a=Commande.objects.get(id=int(request.POST['instance']))
        b=Article.objects.get(reference_article=request.POST['ref_ar'])
        
        # Récupérer le n_lot, s'il est présent dans la requête
        nlot_value = request.POST.get('nlot', '')

        new_command=ListCommande(reference_commande=a,reference_article=b,
                                quantite_prevue=int(request.POST['quantite_prevue']),
                                ecart = -int(request.POST['quantite_prevue']) ,observation=request.POST['observation'],
                                nlot=nlot_value) # Ajouter le n_lot
        new_command.save()
        succes='data saved successfaly'
    return HttpResponse(succes)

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
        context = super().get_context_data(**kwargs)
        product = ListCommande.objects.filter(reference_commande = self.kwargs['pk'])
        reference_article = Article.objects.filter(statut_article='ACTIVER')
        context["title"] = "Commande Detail"
        context['pageview'] = "Commande" 
        context['products'] = product
        context['instance'] =  self.kwargs['pk']
        context['reference_article']=reference_article
        return context


def commande_valider(request, id):
    file= Commande.objects.get(id=id)
    file.statut_commande = 'En cours'
    file.date_statut_en_cours =timezone.now()
    file.save()
    return redirect('commande_detail',file.id)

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

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.kwargs['pk'] })

class ArticleCommandeCreate(LoginRequiredMixin,CreateView):
    template_name = 'components/commande/nouveaux-article.html'
    form_class = ArticleForms

    def form_valid(self, form):
        form.instance.reference_commande= Commande.objects.get(id=self.kwargs['article_id'])
        form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        
        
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
        form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        form.save()
        return super(ArticleCommandeUpdate,self).form_valid(form)

    def get_success_url(self):
        commande = ListCommande.objects.get(id=self.kwargs['pk'])
        return reverse('commande_detail',kwargs={'pk': commande.reference_commande.id })



  
def update_view_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.statut_article = 'Valider'

    file.save()
    return redirect('commande_detail',file.reference_commande.id)

def delete_view_commande(request, id):
    file= ListCommande.objects.get(id=id)
    file.statut_article = 'Suprimer'
    file.save()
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
        product = Preparation.objects.filter(reference_commande = self.kwargs['pk'])
        context["title"] = "Commande Detail"
        context['pageview'] = "Commande" 
        context['products'] = product
        return context


def lancer_preparation(request, id):
    file= Commande.objects.get(id=id)
    
    

    preparations = Preparation.objects.filter(reference_commande=id,statut_preparation='DISPONIBLE')
    k=0
    for preparation in preparations:
        stock = Stock.objects.get(id=preparation.reference_stock.id)

        if stock.quantiter_dispo < preparation.quantite_prevue :
            k+=1
            messages.add_message(request, messages.INFO,': Reférence article ('+ str(preparation.reference_detail_commande.reference_article)+ ') qte plus disponible sur emplacement '+ str(preparation.reference_emplacement) 
                                 )
        if k!=0 :    
            return redirect('commande_preparation',file.id)
    file.statut_commande = 'En Preparation'
    file.date_statut_en_preparation = timezone.now()
    file.save()
    for preparation in preparations:
        
        stock = Stock.objects.get(id=preparation.reference_stock.id)
        if preparation.statut_preparation == 'DISPONIBLE' :
 
            if stock.quantiter_dispo >= preparation.quantite_prevue :
                preparation.quantite_preparer=preparation.quantite_prevue
                preparation.statut_preparation = 'PREPARATION'
                stock.quantiter_dispo = stock.quantiter_dispo - preparation.quantite_prevue
                stock.quantite_reserver = stock.quantite_reserver + preparation.quantite_prevue
                stock.observation = 'reservation de stock de : '+ str(preparation.quantite_prevue) + '(commande : '+ str(file.n_commande) + ' , ID preparation : ' + str(preparation.id) +')'
                stock.save()
                preparation.save()
            else:
                messages.warning(request, 'La Quantite demmander est plus disponible sur ce emplacement')
                return redirect('commande_preparation',file.id)

    preparations = Preparation.objects.filter(reference_commande=id,statut_preparation='NON DISPONIBLE')
    for preparation in preparations:
        preparation.quantite_preparer=0
        preparation.ecart = - preparation.quantite_preparer
        preparation.save()
    return redirect('commande_preparation',file.id)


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
        form.instance.ecart = form.instance.quantite_preparer - form.instance.quantite_prevue
        form.save()
        return super(ArticlePreparationUpdate,self).form_valid(form)

    def get_success_url(self):
        commande = Preparation.objects.get(id=self.kwargs['pk'])
        return reverse('commande_preparation',kwargs={'pk': commande.reference_commande.id })


def valider_preparation(request, id):
    file= Preparation.objects.get(id=id)
    file.statut_preparation = 'PREPARER'
    file.date_statut_preparer =  timezone.now()
    file.save()
    return redirect('commande_preparation',file.reference_commande.id)

def valider_tout_preparation(request, id):
    files= Preparation.objects.filter(reference_commande=id,statut_preparation='PREPARATION')
    for file in files:
        file.statut_preparation = 'PREPARER'
        file.date_statut_preparer =  timezone.now()
        file.save()
    return redirect('commande_preparation',id)

def cloturer_preparation(request, id):
    file= Commande.objects.get(id=id)
    product_count = Preparation.objects.filter(reference_commande=file.id, statut_preparation='PREPARATION').count()
    if file.statut_commande == 'En Preparation' :

        if product_count == 0:

            file.statut_commande = 'Preparer'
            preparations = Preparation.objects.filter(reference_commande=file.id,statut_preparation='PREPARER')
            sum_qte = preparations.aggregate(total_units=Sum('quantite_preparer'))
            file.quantite_preparer = sum_qte['total_units']
            file.date_statut_preparer =timezone.now()
            file.save()
            for preparation in preparations :
                
                commande = ListCommande.objects.get(id=preparation.reference_detail_commande.id)
                commande.quantite_preparer = commande.quantite_preparer + preparation.quantite_preparer
                commande.ecart = commande.ecart + preparation.quantite_preparer
                commande.statut_article = 'Preparer'
                stock = Stock.objects.get(id = preparation.reference_stock.id)

                stock.quantite_reserver = stock.quantite_reserver - preparation.quantite_prevue
                stock.quantiter_dispo = stock.quantiter_dispo + preparation.quantite_prevue - preparation.quantite_preparer
                stock.observation = 'Preparation de :' + str(preparation.quantite_prevue) + '(commande : ' + str(file.n_commande) + ' , ID preparation : ' + str(preparation.id) +')'
                commande.save()
                stock.save()
                preparation.save()
                 # Créer un mouvement de stock pour chaque préparation
                mouvement=MouvementStock.objects.create(
                    article=preparation.reference_detail_commande.reference_article,
                    n_lot=preparation.reference_detail_commande.nlot or '',
                    dlc=preparation.reference_detail_commande.dlc if preparation.reference_detail_commande.dlc else None,
                    type_mouvement='SORTIE',
                    quantite=preparation.quantite_preparer,
                    emplacement_code=str(preparation.reference_emplacement)
                )
                print(mouvement)
            
        else:
            messages.warning(request, 'Merci de Valider la preparation de tout les lignes Détail Preparation!')
            return redirect('commande_preparation',file.id)
    return redirect('commande_preparation',file.id)

def annuler_analyse(request,id):
    Preparation.objects.filter(reference_commande=id).delete()
    Commande.objects.filter(id=id).update(statut_commande='En cours',date_annuler_analyse = timezone.now())
    return redirect('commande_detail',id)

def annuler_preparation(request,id):
    commande = Commande.objects.get(id=id)
    if commande.statut_commande == 'En Preparation' :
        Commande.objects.filter(id=id).update(statut_commande='En cours',date_annuler_preparation = timezone.now())
        preparations=Preparation.objects.filter(reference_commande=id)
        for preparation in preparations :
            if preparation.statut_preparation == 'PREPARATION' or preparation.statut_preparation == 'PREPARER' :
                stock= Stock.objects.get(id=preparation.reference_stock.id)
                stock.quantiter_dispo = stock.quantiter_dispo + preparation.quantite_prevue
                stock.quantite_reserver = stock.quantite_reserver - preparation.quantite_prevue
                stock.observation = 'Annuler preparation de :' + str(preparation.quantite_prevue) + '(commande : ' + str(commande.n_commande) + ')'
                stock.save()
            preparation.delete()
    return redirect('commande_detail',id)

def actualiser_analyse(request,id):
    Preparation.objects.filter(reference_commande=id).delete()
    commande_cloturer(request,id)
    return redirect('commande_preparation',id)


class LivraisonUpdate(LoginRequiredMixin,UpdateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = LivraisonForms
    queryset = Commande.objects.all()
    


    

    def get_context_data(self, **kwargs):
        commande = Commande.objects.get(id=self.kwargs['pk'])
        commande.statut_commande= 'Livraison'
        commande.date_statut_livraison=timezone.now()
        commande.save()
        context = super().get_context_data(**kwargs)
        context["title"] = "Livraison Commande"
        context['pageview'] = "Commande" 
        return context

    def get_success_url(self):
        return reverse('commande_detail',kwargs={'pk': self.kwargs['pk'] })

def commande_livrer_cloturer(request, id):
    file= Commande.objects.get(id=id)
    file.statut_commande = 'Livrer'
    file.date_statut_livrer =timezone.now()
    file.date_livraison = timezone.now()
    file.save()
    return redirect('commande_detail',file.id)


def import_commande_santoy(request):    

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
                        detail_commande = ListCommande(reference_commande=commande,reference_article=k.reference_article,quantite_prevue=k.quantite_prevue,ecart= - k.quantite_prevue)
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
    def form_valid(self, form):
        prep = Preparation.objects.get(id=self.kwargs.get('pk'))
        stock=Stock.objects.get(id=prep.reference_stock.id)
        
        stock.quantite_reserver = stock.quantite_reserver-form.instance.quantite_prevue
        stock.quantiter_dispo = stock.quantiter_dispo+form.instance.quantite_prevue
        
        stock2=Stock.objects.get(reference_emplacement=form.instance.reference_emplacement,reference_article=prep.reference_detail_commande.reference_article)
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