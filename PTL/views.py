from django.http import request,HttpResponse
from django.shortcuts import redirect, render
from django.views import View   
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView  
from .models import ConsoliderIndex,ConsoliderDetails,ConsoliderList,DispatchList,DispatchListDetail
from commande.models import Commande, ListCommande, Preparation
from django.urls import reverse
from django.contrib import messages
from django.http import HttpResponseRedirect, request
from master.models import Stock,Emplacement,Compte,Article,Fournisseur
from django.http import FileResponse
import io
from .forms import NewFileForm
import pandas as pd
import numpy as np
from datetime import datetime
from fpdf import FPDF

import numpy as np
from django.db.models import Sum
from django.http import JsonResponse
from django_serverside_datatable.views import ServerSideDatatableView
from django.utils import timezone
import socket
import time
import os

# Consolider
class ConsoliderIndexView(LoginRequiredMixin,ListView):

    template_name = 'components/PTL/index_consolider.html'
    model = ConsoliderIndex
    context_object_name = 'consolider_list'
  

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["title"] = "Liste de Commande consolider"
        context['pageview'] = "Commande Consolider" 
        return context

def ajouter_commande(request):
    ConsoliderIndex.objects.create()
    return redirect('consolider')

class CommandeConsoliderDetail(LoginRequiredMixin,DetailView):
    template_name = 'components/PTL/consolider-detail.html'
    model = ConsoliderIndex
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = ConsoliderDetails.objects.filter(consolider_id= self.kwargs['pk'])
        context["title"] = "Consolier Detail"
        context['pageview'] = "Commande Consolider" 
        context['products'] = product
        context['form'] = NewFileForm(initial={'consolider_id':  self.kwargs['pk']})
        return context

def ajout_commande(request,id):    

    form = NewFileForm(initial={'consolider_id': id})
    if request.method == 'POST':
        
        if 'form' in request.POST:
           
            form = NewFileForm(request.POST, request.FILES, initial={'consolider_id': id})
            

            if form.is_valid():
                if ConsoliderDetails.objects.filter(reference_commande_consolider=form.instance.reference_commande_consolider).exists():
                    messages.warning(request, 'N :'+str(form.instance.reference_commande_consolider)+ '  commande existe deja')
                  
                    return redirect('consolider_detail',id)
                form.instance.consolider_id = ConsoliderIndex.objects.get(id=id)
                
                form.save()
                consolider=ConsoliderIndex.objects.get(id=id)
                consolider.nbr +=1
                consolider.save() 
                        
            return redirect('consolider_detail',id)

               
    return redirect('consolider_detail',id)

def deletecommandedispatch(request,id):
    
    c=ConsoliderDetails.objects.get(id= id)
    commande=ConsoliderDetails.objects.get(id= id)
    c=ConsoliderIndex.objects.get(id=commande.consolider_id.id)
    c.nbr -=1 
    commande.delete()
    c.save()
    return redirect('consolider_detail',c.id)

def deletedispatch(request,id):
    dispatch=ConsoliderIndex.objects.get(id= id)
    dispatch.delete()
    return redirect('consolider')

def lancer(request,id):
    consolider=ConsoliderIndex.objects.get(id=id)
    products = ConsoliderDetails.objects.filter(consolider_id = id)
    for p in products:
        if p.reference_commande_consolider.statut_commande != "En Preparation" :
            messages.warning(request, 'Commande N :'+str(p.reference_commande_consolider)+ 'statut non valide')
                  
            return redirect('consolider_detail',id)
        p.reference_commande_consolider.statut_CONSOLIDER ='CONSOLIDER'
    consolider.statut_consolider = 'En cours'
    consolider.save()
    
    preparations= Preparation.objects.none()
    for product in products:
        preparations = preparations | Preparation.objects.filter(reference_commande=product.reference_commande_consolider,statut_preparation ='PREPARATION')
    for preparation in preparations:
        if ConsoliderList.objects.filter(consolider_id=consolider,reference_article=preparation.reference_detail_commande.reference_article,emplacement=preparation.reference_emplacement).exists():
           consol=ConsoliderList.objects.get(consolider_id=id,reference_article=preparation.reference_detail_commande.reference_article,emplacement=preparation.reference_emplacement) 
           consol.quantiter += preparation.quantite_prevue
           consol.save()
        else : 
            ConsoliderList.objects.create(consolider_id=consolider,reference_article=preparation.reference_detail_commande.reference_article,emplacement=preparation.reference_emplacement,quantiter=preparation.quantite_prevue)
        if DispatchList.objects.filter(consolider_id=consolider,reference_article=preparation.reference_detail_commande.reference_article).exists():
            dispatch=DispatchList.objects.get(consolider_id=consolider,reference_article=preparation.reference_detail_commande.reference_article)
            dispatch.quantiter +=preparation.quantite_prevue
            dispatch.save()
        else:
            dispatch=DispatchList.objects.create(consolider_id=consolider,reference_article=preparation.reference_detail_commande.reference_article,quantiter=preparation.quantite_prevue)
        
        if DispatchListDetail.objects.filter(consolider_id=consolider,commande_id=preparation.reference_commande,reference_article=preparation.reference_detail_commande.reference_article).exists():
            detail=DispatchListDetail.objects.get(consolider_id=consolider,commande_id=preparation.reference_commande,reference_article=preparation.reference_detail_commande.reference_article)
            detail.quantiter +=preparation.quantite_prevue
            detail.consolider_commande=ConsoliderDetails.objects.get(consolider_id=consolider,reference_commande_consolider=preparation.reference_commande)
            detail.save()
        else:
            DispatchListDetail.objects.create(consolider_id=consolider,commande_id=preparation.reference_commande,reference_article=preparation.reference_detail_commande.reference_article,consolider_commande=ConsoliderDetails.objects.get(consolider_id=consolider,reference_commande_consolider=preparation.reference_commande),quantiter=preparation.quantite_prevue,dispatch_list=dispatch)
            
    return redirect('consolider_detail',id)


class ConsoliderListView(LoginRequiredMixin, View):
    template_name = 'components/PTL/consolider_list.html'

    def get(self, request, id, *args, **kwargs):
        # Récupérer l'ID de l'URL (il est passé comme argument dans la méthode)
        consolider_id = id
        # Créer le contexte avec l'ID et d'autres variables nécessaires
        context = {
            
            "consolider_id": consolider_id,
            "title": "Consolider liste article",
            "pageview": "Consolider",
        }
        
        # Rendre le template avec le contexte
        return render(request, self.template_name, context)

class ConsoliderListDataView(ServerSideDatatableView):
    queryset = ConsoliderList.objects.all()
    columns = ['id', 'reference_article__reference_article', 'reference_article__cod_bar1', 'reference_article__designation_article', 'emplacement__reference_emplacement', 'quantiter']

    def get(self, request, *args, **kwargs):
        print("GET request received")
        filter_id = self.request.GET.get('consolider_id')
        print("ok")  # Vérifie si cette ligne s'exécute
        print("consolider_id:", filter_id)  # Affiche le `consolider_id` pour débogage
        
        self.queryset = self.queryset.filter(consolider_id=filter_id)
        print(self.queryset)
        return super().get(request, *args, **kwargs)

class DispatchListView(LoginRequiredMixin, View):
    template_name = 'components/PTL/dispatch_list.html'

    def get(self, request, id, *args, **kwargs):
        # Récupérer l'ID de l'URL (il est passé comme argument dans la méthode)
        consolider_id = id
        consolider= ConsoliderIndex.objects.get(id=id)
        # Créer le contexte avec l'ID et d'autres variables nécessaires
        context = {
            "consolider":consolider,
            "consolider_id": consolider_id,
            "title": "dispatch liste article",
            "pageview": "Dispatch",
        }
        
        # Rendre le template avec le contexte
        return render(request, self.template_name, context)  

class DispatchListDataView(ServerSideDatatableView):
    queryset = DispatchList.objects.all()
    columns = ['id', 'reference_article__reference_article', 'reference_article__cod_bar1', 'reference_article__designation_article','quantiter','statut_dispatch']

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtre consolider_id (obligatoire)
        filter_id = self.request.GET.get('consolider_id')
        if filter_id:
            queryset = queryset.filter(consolider_id=filter_id)
        
        # Filtres depuis les paramètres GET - Toutes les colonnes
        id_filter = self.request.GET.get('id')
        if id_filter:
            queryset = queryset.filter(id=id_filter)
        
        reference = self.request.GET.get('reference')
        if reference:
            queryset = queryset.filter(reference_article__reference_article__icontains=reference)
        
        cab = self.request.GET.get('cab')
        if cab:
            queryset = queryset.filter(reference_article__cod_bar1__icontains=cab)
        
        designation = self.request.GET.get('designation')
        if designation:
            queryset = queryset.filter(reference_article__designation_article__icontains=designation)
        
        quantite_min = self.request.GET.get('quantite_min')
        if quantite_min:
            queryset = queryset.filter(quantiter__gte=quantite_min)
        
        quantite_max = self.request.GET.get('quantite_max')
        if quantite_max:
            queryset = queryset.filter(quantiter__lte=quantite_max)
        
        statut = self.request.GET.get('statut')
        if statut:
            queryset = queryset.filter(statut_dispatch=statut)
        
        return queryset

    def get(self, request, *args, **kwargs):
        # Utiliser get_queryset() pour appliquer tous les filtres
        self.queryset = self.get_queryset()
        return super().get(request, *args, **kwargs)

class DispatchDetailsView(LoginRequiredMixin,View):
    template_name = 'components/PTL/dispatch_details.html'
    model = DispatchList
    def get(self, request, id, *args, **kwargs):
        context = super().get_context_data(**kwargs)
        product = ConsoliderDetails.objects.filter(consolider_id= self.kwargs['pk'])
        context["title"] = "Consolier Detail"
        context['pageview'] = "Commande Consolider" 
        context['products'] = product
        context['form'] = NewFileForm()
        return context

class DispatchListDetailView(LoginRequiredMixin, View):
    template_name = 'components/PTL/dispatch_detail.html'

    def get(self, request, id, *args, **kwargs):
        # Récupérer l'ID de l'URL (il est passé comme argument dans la méthode)
        dispatch=DispatchList.objects.get(id=id)
        details=DispatchListDetail.objects.filter(consolider_id=dispatch.consolider_id,reference_article=dispatch.reference_article)
        # Créer le contexte avec l'ID et d'autres variables nécessaires
        context = {
            
            "details": details,
            "title": "Dispatch article détails",
            "pageview": "Dispatch",
        }
        
        # Rendre le template avec le contexte
        return render(request, self.template_name, context)
    
def get_dispatch_details(request, dispatch_id):
    print("HERE")
    try:
        print("Getting dispatch details")
        print(dispatch_id)
        # Retrieve the main dispatch based on dispatch_id
        dispatch = DispatchList.objects.get(id=dispatch_id)
        
        # Filter DispatchListDetail based on consolider_id and reference_article from DispatchList
        dispatch_items = DispatchListDetail.objects.filter(
            consolider_id=dispatch.consolider_id,
            reference_article=dispatch.reference_article
        ).values('id','commande_id','commande_id__n_commande', 'quantiter', 'consolider_commande__ptl_id')
        
        # Return the data as JSON
        return JsonResponse({'dispatchItems': list(dispatch_items)}, safe=False)
    
    except DispatchList.DoesNotExist:
        # Handle case where the dispatch_id is not found
        return JsonResponse({'error': 'Dispatch not found'}, status=404)

def dispatch_ptl(request, dispatch_id):
    try:
        dispatch = DispatchList.objects.get(id=dispatch_id)
        dispatch_items = DispatchListDetail.objects.filter(
            consolider_id=dispatch.consolider_id,
            reference_article=dispatch.reference_article
        )
    except DispatchList.DoesNotExist:
        return JsonResponse({"error": "Dispatch not found"}, status=404)

    count = 0
    
    HOST = "192.168.0.201"  # Standard loopback interface address 
    PORT = 8234  # Port to listen on (non-privileged ports are > 1023)
    # Function to check if the port is in use
    def is_port_in_use(port):
        with os.popen(f"netstat -aon | findstr :{port}") as result:
            return bool(result.read())

    # Function to free the port by killing the process using it
    def free_port(port):
        with os.popen(f"netstat -aon | findstr :{port}") as result:
            output = result.read()
            if output:
                pid = output.split()[-1]
                print(f"Killing process with PID {pid} to free the port")
                os.system(f"taskkill /F /PID {pid}")
                time.sleep(1)  # Wait a second for the port to be freed

    # Check if the port is in use and free it if necessary
    if is_port_in_use(PORT):
        print(f"Port {PORT} is in use. Attempting to free it...")
        free_port(PORT)
    
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try :
            
            print('start')
            s.bind((HOST, PORT))
            s.listen(1)
            #Définir un délai d'attente pour l'acceptation de connexions
            s.settimeout(3)  # Temps d'attente en secondes
            conn, addr = s.accept()
            print(f"Connected to {addr}")
            all_responses_ok = True  # Variable pour suivre si toutes les réponses sont "OK"
            responses = []  # Liste pour stocker les réponses

            for ptl in dispatch_items:
                max_attempts = 3  # Nombre maximum d'essais
                response_ok = False  # Variable pour suivre la réponse de chaque élément

                for attempt in range(max_attempts):
                    requette = bytes("{1-" + str(ptl.consolider_commande.ptl_id) + ";2;G1;" + str(ptl.quantiter) + ";1}", encoding='utf-8')
                    print(requette)
                    conn.sendall(requette)
                    time.sleep(0.2)
                    
                    response = conn.recv(1024).decode()
                    print(response)
                    
                    if "OK" in response:
                        response_ok = True
                        responses.append((ptl, response))  # Stocke l'objet et la réponse
                        break
                    else:
                        print("ERROR PTL ID NO RESPONSE: " + str(ptl.consolider_commande.ptl_id))

                if not response_ok:
                    all_responses_ok = False  # Marque que tout n'est pas "OK"
                    print("ERROR PTL RESPONSE")
                    break  # Arrête la boucle si une réponse n'est pas "OK"

            # Effectue le traitement si toutes les réponses sont "OK"
            if all_responses_ok:
                count = 0
                for ptl, response in responses:
                    ptl.statut_dispatch_detail = "DISPATCH"
                    ptl.save()
                    count += 1
                dispatch.statut_dispatch='DISPATCH'
                dispatch.save()
                print('Dispatch ptl SUCCES')
            else:
                return JsonResponse({"error": "Une ou plusieurs réponses n'ont pas été OK"}, status=404)

            k=0
            j=0
            with conn:
                print(f"Connected by {addr}")
                
                # Liste pour stocker les données reçues
                received_data_list = []
                
                # Boucle de réception des données sans traitement
                while True:
                    data = conn.recv(1024)
                    if data:
                        print(f"Received {data!r}")
                        result = str(data)  # Décoder les données
                        received_data_list.append(result)  # Ajouter les données reçues à la liste
                        k+=1
                        if k==count:
                            print('receive success'+ str(k))
                            break
                    else:
                        break  # Fin de la réception si aucune donnée n'est reçue
                
                # Traitement des données après la fin de la réception
                print('traitement data:')
                print(received_data_list)
                for data in received_data_list:
                    parts = data.strip("b'{}").split(';')

                    # Extraire les variables
                    var1, var2, var3, var4, var5 = parts
                    print(var1, var2, var3, var4, var5)
                    
                    # Traitement des données extraites
                    parts2 = var1.split('-')
                    v1, v2 = parts2
                    j += 1

                    disp = DispatchListDetail.objects.get(
                        dispatch_list=dispatch_id, consolider_commande__ptl_id=v2
                    )
                    print(disp)
                    disp.quantiter_preparer = int(var4)
                    
                    # Logique pour ajuster les préparations
                    quantiter = int(var4)
                    preparations = Preparation.objects.filter(
                        reference_commande=disp.commande_id,
                        reference_detail_commande__reference_article=disp.reference_article,
                        statut_preparation='PREPARATION'
                    )
                    print('preparation:')
                    print(preparations)
                    for preparation in preparations:
                        if quantiter > preparation.quantite_prevue:
                            quantiter -= preparation.quantite_prevue
                            preparation.date_statut_preparer =  timezone.now()
                            preparation.statut_preparation = 'PREPARER'
                            disp.preparation_id += f" * {preparation.id}"
                            print(preparation.id)
                        else:
                            preparation.quantite_preparer = quantiter
                            quantiter = 0
                            preparation.date_statut_preparer =  timezone.now()                           
                            preparation.statut_preparation = 'PREPARER'
                            disp.preparation_id += f" * {preparation.id}"
                            print(preparation.id)
                        preparation.save()
                    disp.date_dispatch=timezone.now()
                    disp.statut_dispatch_detail = "TERMINER"
                    disp.save()

                if j == count:
                    dispatch.statut_dispatch='TERMINER'
                    dispatch.save()
                    messages.add_message(
                            request, messages.SUCCESS,
                            f'Le dispatch est terminé avec succès. Article : {dispatch.reference_article}'
                        )
            
            
        except Exception as e:
            print(f"An error occurred: {e}")
            data = {'success': False, 'error': str(e)}
            print("ERROR CONNECTING")
            return JsonResponse(data, status=500)
        finally:
            print("FIN")
            s.close()
            
            
    
    data = {'success': True}
    return JsonResponse(data)  

def cloturer_consolider(request, id):
    
    consolider_commande=ConsoliderDetails.objects.filter(consolider_id=id)
    for commande in consolider_commande :
        commande.statut_CONSOLIDER = 'DISPATCHER'
        commande.save()
    consolider=ConsoliderIndex.objects.get(id=id)
    consolider.statut_consolider='Cloturer'
    consolider.save()
    messages.success(request, "clôturée avec succès.")
    
    return redirect('dispatch_list', id)



    
def to_string(date):
    if date:
        string = date.strftime("%d/%m/%y")
    else:
        string = ""

    return string



def safe_text(text):
    """
    Remplace les caractères non compatibles avec FPDF par un point d'interrogation.
    """
    if not isinstance(text, str):
        text = str(text)
    return ''.join(
        (char if ord(char) < 256 else '?') for char in text
    )

class FPDFPREPARATION(FPDF):
    def header(self):
        self.set_font("Arial", "", 11)
        self.cell(35, 21, "", align="C", border=1)
        self.image(name='./static/js/logoc.png', x=12, y=11, w=32, h=19)
        self.set_font('Helvetica', 'B', 12)
        self.cell(120, 21, "FICHE DE PREPARATION CONSOLIDER", align="C", border=1)
        self.set_font('Helvetica', 'B', 10)
        self.cell(35, 7, "FOR.WHS.06", align="C", border=1, ln=1)
        self.cell(155, 7, "", align="C")
        self.cell(35, 7, "Version 02", align="C", border=1, ln=1)
        self.cell(155, 7, "", align="C")
        self.cell(35, 7, "Page " + str(self.page_no()) + " sur {nb}", align="C", border=1, ln=1)
        self.set_xy(10, 50)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()} / {{nb}}', 0, 0, 'C')

    def table_header(self):
        self.set_text_color(255, 255, 255)
        self.set_font('arial', 'B', 8)
        self.cell(25, 10, safe_text("Reference article"), fill=True, align="C", border=1)
        self.cell(25, 10, safe_text("CAB"), fill=True, align="C", border=1)
        self.cell(85, 10, safe_text("Désignation"), fill=True, align="C", border=1)
        self.cell(20, 10, safe_text("Emplacement"), fill=True, align="C", border=1)
        self.cell(15, 10, safe_text("Qte"), fill=True, align="C", border=1)
        self.cell(20, 10, safe_text("Observation"), fill=True, align="C", border=1, ln=1)
  

def bon_preparation_consolider(request, id):
    file = ConsoliderIndex.objects.get(id=id)
    liste_commandes = ConsoliderList.objects.filter(consolider_id=file).order_by('emplacement__reference_emplacement')

    pdf = FPDFPREPARATION('P', 'mm', 'A4')
    pdf.alias_nb_pages()  # Activer le comptage des pages
    pdf.add_page()
    pdf.add_font('arial', '', r"c:\WINDOWS\Fonts\arial.ttf", uni=True)
    pdf.set_fill_color(96, 96, 96)
    pdf.set_text_color(0, 0, 0)  # Réinitialiser la couleur du texte à noir

    # En-têtes de tableau
    total_width = 190
    column_width = total_width / 3
    pdf.cell(column_width, 6, safe_text('Date'), fill=True, align='C', border=1)
    pdf.cell(column_width, 6, safe_text('N° Consolider'), fill=True, align='C', border=1)
    pdf.cell(column_width, 6, safe_text('Nombre commande'), fill=True, align='C', border=1, ln=1)

    # Données principales
    pdf.set_font('arial', '', 7)
    pdf.set_text_color(0, 0, 0)  # Réinitialiser la couleur du texte à noir
    pdf.cell(column_width, 10, safe_text(file.date_created_consolider.strftime("%d/%m/%y")), align='C', border=1)
    pdf.cell(column_width, 10, safe_text(file.id), align='C', border=1)
    pdf.cell(column_width, 10, safe_text(file.nbr), align='C', border=1)
    pdf.cell(20, 10, '', 0, 1)

    # Tableau principal
    pdf.cell(40, 10, '', 0, 1)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('arial', 'B', 8)
    pdf.cell(25, 10, safe_text("Reference article"), fill=True, align="C", border=1)
    pdf.cell(25, 10, safe_text("CAB"), fill=True, align="C", border=1)
    pdf.cell(85, 10, safe_text("Désignation"), fill=True, align="C", border=1)
    pdf.cell(20, 10, safe_text("Emplacement"), fill=True, align="C", border=1)
    pdf.cell(15, 10, safe_text("Qte"), fill=True, align="C", border=1)
    pdf.cell(20, 10, safe_text("Observation"), fill=True, align="C", border=1, ln=1)

    pdf.set_text_color(0, 0, 0)  # Réinitialiser la couleur du texte à noir
    pdf.set_font('arial', '', 7)
    somme_Q = 0

    for line in liste_commandes:
        # Calculez la hauteur nécessaire pour la colonne "Désignation"
        x = pdf.get_x()
        y = pdf.get_y()
        pdf.set_text_color(0, 0, 0)  # Réinitialiser la couleur du texte à noir
        pdf.set_font('arial', '', 7)

        # Colonne Désignation
        pdf.set_xy(x + 50, y)
        pdf.multi_cell(85, 7, safe_text(line.reference_article.designation_article), align="C", border=1)
        designation_height = pdf.get_y() - y
        
        # Réinitialiser la position pour les autres colonnes
        pdf.set_xy(x, y)
        pdf.cell(25, designation_height, safe_text(line.reference_article.reference_article), align="C", border=1)
        pdf.cell(25, designation_height, safe_text(line.reference_article.cod_bar1), align="C", border=1)
        pdf.set_xy(x + 135, y)
        pdf.cell(20, designation_height, safe_text(line.emplacement.reference_emplacement), align="C", border=1)
        pdf.cell(15, designation_height, safe_text(line.quantiter), align="C", border=1)
        pdf.cell(20, designation_height, '', align="C", border=1, ln=1)

        # Si la ligne dépasse la limite de la page, ajoutez une nouvelle page et répétez l'en-tête
        if pdf.get_y() + designation_height > 270:
            pdf.add_page()
            pdf.table_header()  # Répéter l'en-tête du tableau

            y = pdf.get_y()  # Mettre à jour y avec la nouvelle position
        

        somme_Q += int(line.quantiter)

    pdf.set_text_color(255, 255, 255)
    pdf.cell(50, 7, '')
    pdf.set_font('arial', 'B', 10)
    pdf.cell(105, 7, safe_text('TOTAL'), fill=True, align="C", border=1)
    pdf.cell(15, 7, safe_text(somme_Q), fill=True, align="C", border=1, ln=1)

    # Signature
    pdf.cell(40, 20, '', 0, 1)  # Espacement avant la signature (hauteur vide pour la première cellule)


        # Signature
    pdf.set_fill_color(96, 96, 96)
    pdf.set_text_color(255, 255, 255)

    # Colonne "Signature Préparateur"
    pdf.cell(60, 6, safe_text('Signature Préparateur'), fill=True, align='C', border=1)

    pdf.cell(60, 40, ' ', align='C', border=1, ln=1)



    pdf.output('preparation_consolider.pdf', 'F')
    return FileResponse(open('preparation_consolider.pdf', 'rb'), content_type='application/pdf')