from django.http import request, JsonResponse
from django.shortcuts import redirect, render
from django.views import View   
from django.contrib.auth.mixins import LoginRequiredMixin
from commande.models import Commande, ListCommande, Preparation
from master.models import Preparateur,Compte,Article,Stock,Magasin,Famille,Fournisseur, Transporteur, Origine , LieuReception, Unite, Emplacement
from rangement.models import Rangement
from reception.models import ListProduct, Reception
from django.utils import timezone
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.db.models import Count, Q ,Sum,F
from django.db import models
from datetime import datetime, timedelta
from django.utils import timezone
from authentication.utils import user_type_required
from django.utils.decorators import method_decorator
from decimal import Decimal

# Dashboard
@method_decorator(user_type_required('WEB'), name='dispatch')
class DashboardView(LoginRequiredMixin,View):
    def get(self, request):
        print(request.session)
        
        greeting = {}
        greeting['title'] = "Dashboard"
        greeting['pageview'] = "SLSPARTNER"
        nbr_reception =Reception.objects.filter(category_reception='Reception').exclude(statut_reception = 'Suprimer').count()
        nbr_commande = Commande.objects.exclude(statut_commande = 'Suprimer').count()
        nbr_retour = Reception.objects.filter(category_reception='Retour').exclude(statut_reception = 'Suprimer').count()
        total = nbr_reception + nbr_commande + nbr_retour
        greeting['nbr_reception'] =  nbr_reception    
        greeting['nbr_commande'] = nbr_commande    
        greeting['nbr_retour'] =  nbr_retour   
        greeting['nbr_reception_en_cours'] =  Reception.objects.filter(category_reception='Reception',statut_reception = 'En cours').count()  
        greeting['nbr_commande_en_cours'] =  Commande.objects.filter(statut_commande = 'En cours').count()  
        greeting['nbr_retour_en_cours'] =  Reception.objects.filter(category_reception='Retour',statut_reception = 'En cours').count()  
        
        ###### calculer le nombre des receptions sur les 12 dernnier mois   # # # # #
        
        today = timezone.now()
        twelve_months_ago = today - timedelta(days=365)

        # Effectuez une requête pour compter les réceptions pour chaque mois
        receptions_count = (
            Reception.objects
            .filter(category_reception='Reception', date_created_reception__gte=twelve_months_ago)
            .exclude(Q(statut_reception='Suprimer'))
            .values('date_created_reception__year', 'date_created_reception__month')
            .annotate(count=Count('id'))
            .order_by('date_created_reception__year', 'date_created_reception__month')
        )

        # Créez une liste de résultats au format mois-année et comptage
        datacount = [{'month_year': f"{item['date_created_reception__month']:02d}-{item['date_created_reception__year']}", 'count': item['count']} for item in receptions_count]

        # Créez une liste de tous les mois des 12 derniers mois, y compris septembre de l'année précédente
        all_months = [(twelve_months_ago + timedelta(days=30 * i)).strftime('%m-%Y') for i in range(13)]

        # Créez un dictionnaire pour stocker les données complètes avec des mois manquants remplis à zéro
        complete_data = {month: 0 for month in all_months}

        # Mettez à jour le dictionnaire avec les données existantes
        for item in datacount:
            complete_data[item['month_year']] = item['count']

        # Transformez le dictionnaire en une liste
        datacount_reception = [{'month_year': month, 'count': count} for month, count in complete_data.items()]
        counts_receptions = [item['count'] for item in datacount_reception]

        



        ###### calculer le nombre des retours sur les 12 dernnier mois  # # # #
        
        today = datetime.now()
        twelve_months_ago = today - timedelta(days=365)

        # Effectuez une requête pour compter les réceptions pour chaque mois
        receptions_count_retours = (
            Reception.objects
            .filter(category_reception='Retour', date_created_reception__gte=twelve_months_ago)
            .exclude(Q(statut_reception='Suprimer'))
            .values('date_created_reception__year', 'date_created_reception__month')
            .annotate(count=Count('id'))
            .order_by('date_created_reception__year', 'date_created_reception__month')
        )

        # Créez une liste de résultats au format mois-année et comptage
        datacount_retours = [{'month_year': f"{item['date_created_reception__month']:02d}-{item['date_created_reception__year']}", 'count': item['count']} for item in receptions_count_retours]

        

        # Créez un dictionnaire pour stocker les données complètes avec des mois manquants remplis à zéro
        complete_data_retours = {month: 0 for month in all_months}

        # Mettez à jour le dictionnaire avec les données existantes
        for item in datacount_retours:
            complete_data_retours[item['month_year']] = item['count']

        # Transformez le dictionnaire en une liste
        datacount_retours = [{'month_year': month, 'count': count} for month, count in complete_data_retours.items()]
        counts_retours = [item['count'] for item in datacount_retours]


         # # # # # Calculer nombre de commandes sur les 12 dernier mois  # # # # # #


        # Effectuez une requête pour compter les réceptions pour chaque mois
        commande_count = (
            Commande.objects
            .filter( date_created_commande__gte=twelve_months_ago)
            .exclude(Q(statut_commande='Suprimer'))
            .values('date_created_commande__year', 'date_created_commande__month')
            .annotate(count=Count('id'))
            .order_by('date_created_commande__year', 'date_created_commande__month')
        )

        # Créez une liste de résultats au format mois-année et comptage
        datacount = [{'month_year': f"{item['date_created_commande__month']:02d}-{item['date_created_commande__year']}", 'count': item['count']} for item in commande_count]

        # Créez une liste de tous les mois des 12 derniers mois, y compris septembre de l'année précédente
        all_months = [(twelve_months_ago + timedelta(days=30 * i)).strftime('%m-%Y') for i in range(13)]

        # Créez un dictionnaire pour stocker les données complètes avec des mois manquants remplis à zéro
        complete_data = {month: 0 for month in all_months}

        # Mettez à jour le dictionnaire avec les données existantes
        for item in datacount:
            complete_data[item['month_year']] = item['count']

        # Transformez le dictionnaire en une liste
        datacount_commande = [{'month_year': month, 'count': count} for month, count in complete_data.items()]
        counts_commande = [item['count'] for item in datacount_commande]
        last_month = [item['month_year'] for item in datacount_commande]


        greeting['all_months'] = last_month
        greeting['counts_receptions'] = counts_receptions
        greeting['counts_retours'] =counts_retours
        greeting['counts_commande'] =counts_commande

        ######### Préparez les données pour le graphique (calcul des pourcentages) ########

        try :
            if total > 0:
                pourcentage = [(nbr_reception / total) * 100, (nbr_commande / total) * 100, (nbr_retour / total) * 100]
            else:
                pourcentage = [0, 0, 0]
        except : 
            pourcentage = [0, 0, 0]
        greeting['pourcentage'] = pourcentage

        ####### récupérer le nombre de redondances, la quantité prévue globale et la quantité préparée globale pour chaque article à partir de la table ListCommande  #######
        # Utilisez annotate() avec Count() pour obtenir le nombre de redondances pour chaque article
        # Utilisez annotate() avec Sum() pour obtenir la quantité prévue et préparée globale
        redondances_articles = (
        ListCommande.objects
        .filter(statut_article='Preparer')  # Filtrer par le statut "Preparer"
        .values('reference_article__reference_article')  # Groupez par référence d'article 
        .annotate(count=Count('reference_article'))
        .annotate(quantite_prevue_globale=Sum('quantite_prevue'))
        .annotate(quantite_preparer_globale=Sum('quantite_preparer'))
        .annotate(designation=F('reference_article__designation_article'))
        .annotate(reference=F('reference_article__reference_article'))
        .order_by('-count','-quantite_preparer')  # Triez par count décroissante
        
        )
        # Sélectionnez les 10 premiers résultats  top 10 article commander
        top10_article = redondances_articles[:10]
        greeting['top10_article'] = top10_article


        # Utilisez annotate() avec Count() pour obtenir le nombre de redondances pour chaque article
        # Utilisez annotate() avec Sum() pour obtenir la quantité prévue et préparée globale
        redondances_rangement = (
            ListProduct.objects
            .filter(statut_product='Valider')  # Filtrer par le statut "Ranger" 
            .values('reference_article__reference_article')  # Groupez par référence d'article 
            .annotate(count=Count('reference_article'))
            .annotate(quantite_prevue_globale=Sum('quantite_prevue'))
            .annotate(quantite_recue_global=Sum('quantite_recue'))
            .annotate(designation=F('reference_article__designation_article'))
            .annotate(reference=F('reference_article__reference_article'))
            .order_by('-count','-quantite_recue')  # Triez par count décroissante
            
            )

        # Sélectionnez les 10 premiers résultats (top 10 articles préparés)
        top10_article_reception = redondances_rangement[:10]
        greeting['top10_article_reception'] = top10_article_reception

        # Effectuez une requête pour obtenir les données pour les 12 derniers mois
        satisfaction_data = (
            ListCommande.objects
            .filter(Q(statut_article='Preparer') | Q(statut_article='Valider'),date_created_article__gte=twelve_months_ago)
            .values('date_created_article__year', 'date_created_article__month')
            .annotate(quantite_prevue_totale=Sum('quantite_prevue'))
            .annotate(quantite_preparer_totale=Sum('quantite_preparer'))
            .order_by('date_created_article__year', 'date_created_article__month')
        )

        # Calculez le taux de satisfaction pour chaque mois
        satisfaction_by_month = []
        for entry in satisfaction_data:
            quantite_prevue = entry['quantite_prevue_totale']
            quantite_preparer = entry['quantite_preparer_totale']
            year = entry['date_created_article__year']
            month = entry['date_created_article__month']
            
            if quantite_prevue > 0:
                taux_satisfaction = (quantite_preparer / quantite_prevue) * 100
            else:
                taux_satisfaction = 0
             
            date = f"{year}-{month:02d}"
            taux_satisfaction = round(taux_satisfaction, 2)
            ecart = quantite_prevue - quantite_preparer
            satisfaction_by_month.append({
                 'date':date,
                 'taux_satisfaction':taux_satisfaction,
                 'ecart':ecart,
                 'quantite_prevue':quantite_preparer,
            
            })
        # Format des données pour ApexCharts
        chart_data = {
            'months': [],
            'quantite_prevue': [],
            'ecart': [],
            'taux_satisfaction': [],
        }

        for entry in satisfaction_by_month:
            chart_data['months'].append(entry['date'])
            chart_data['quantite_prevue'].append(entry['quantite_prevue'])
            chart_data['ecart'].append(entry['ecart'])
            chart_data['taux_satisfaction'].append(entry['taux_satisfaction'])
        print(chart_data)

        greeting['chart_data'] = chart_data

        # Effectuez une requête pour obtenir les données pour les 12 derniers mois
        satisfaction_data_product = (
            ListProduct.objects
            .filter(statut_product='Valider', date_created_product__gte=twelve_months_ago)
            .values('date_created_product__year', 'date_created_product__month')
            .annotate(quantite_prevue_totale=Sum('quantite_prevue'))
            .annotate(quantite_recue_totale=Sum('quantite_recue'))
            .order_by('date_created_product__year', 'date_created_product__month')
        )

        # Calculez le taux de satisfaction pour chaque mois
        satisfaction_by_month_product = []
        for entry in satisfaction_data_product:
            quantite_prevue_product = entry['quantite_prevue_totale']
            quantite_recue_product = entry['quantite_recue_totale']
            year_product = entry['date_created_product__year']
            month_product = entry['date_created_product__month']

            if quantite_prevue_product > 0:
                taux_satisfaction_product = (quantite_recue_product / quantite_prevue_product) * 100
            else:
                taux_satisfaction_product = 0

            date_product = f"{year_product}-{month_product:02d}"
            taux_satisfaction_product = round(taux_satisfaction_product, 2)
            ecart_product = quantite_prevue_product - quantite_recue_product
            satisfaction_by_month_product.append({
                'date_product': date_product,
                'taux_satisfaction_product': taux_satisfaction_product,
                'ecart_product': ecart_product,
                'quantite_prevue_product': quantite_recue_product,
            })

        # Format des données pour ApexCharts
        chart_data_product = {
            'months': [],
            'quantite_prevue': [],
            'ecart': [],
            'taux_satisfaction': [],
        }

        for entry in satisfaction_by_month_product:
            chart_data_product['months'].append(entry['date_product'])
            chart_data_product['quantite_prevue'].append(entry['quantite_prevue_product'])
            chart_data_product['ecart'].append(entry['ecart_product'])
            chart_data_product['taux_satisfaction'].append(entry['taux_satisfaction_product'])
        print(chart_data_product)
        greeting['chart_data_product'] = chart_data_product
        return render(request, 'menu/index.html',greeting)


# Vue API pour les KPI du dashboard en temps réel
@method_decorator(user_type_required('WEB'), name='dispatch')
class DashboardKPIDataView(LoginRequiredMixin, View):
    def get(self, request):
        try:
            today = timezone.now().date()
            yesterday = today - timedelta(days=1)
            this_week_start = today - timedelta(days=today.weekday())
            this_month_start = today.replace(day=1)
            
            # KPI de base
            total_receptions = Reception.objects.filter(category_reception='Reception').exclude(statut_reception='Suprimer').count()
            total_commandes = Commande.objects.exclude(statut_commande='Suprimer').count()
            total_retours = Reception.objects.filter(category_reception='Retour').exclude(statut_reception='Suprimer').count()
            
            # KPI du jour
            receptions_aujourd_hui = Reception.objects.filter(
                category_reception='Reception',
                date_created_reception__date=today
            ).exclude(statut_reception='Suprimer').count()
            
            commandes_aujourd_hui = Commande.objects.filter(
                date_created_commande__date=today
            ).exclude(statut_commande='Suprimer').count()
            
            # KPI de la semaine
            receptions_semaine = Reception.objects.filter(
                category_reception='Reception',
                date_created_reception__date__gte=this_week_start
            ).exclude(statut_reception='Suprimer').count()
            
            commandes_semaine = Commande.objects.filter(
                date_created_commande__date__gte=this_week_start
            ).exclude(statut_commande='Suprimer').count()
            
            # KPI du mois
            receptions_mois = Reception.objects.filter(
                category_reception='Reception',
                date_created_reception__date__gte=this_month_start
            ).exclude(statut_reception='Suprimer').count()
            
            commandes_mois = Commande.objects.filter(
                date_created_commande__date__gte=this_month_start
            ).exclude(statut_commande='Suprimer').count()
            
            # KPI par statut - Réceptions
            receptions_creer = Reception.objects.filter(
                category_reception='Reception',
                statut_reception='Creer'
            ).count()
            
            receptions_en_cours = Reception.objects.filter(
                category_reception='Reception',
                statut_reception='En cours'
            ).count()
            
            receptions_cloturer = Reception.objects.filter(
                category_reception='Reception',
                statut_reception='Cloturer'
            ).count()
            
            receptions_suprimer = Reception.objects.filter(
                category_reception='Reception',
                statut_reception='Suprimer'
            ).count()
            
            receptions_archiver = Reception.objects.filter(
                category_reception='Reception',
                statut_reception='Archiver'
            ).count()
            
            # KPI par statut - Commandes
            commandes_creer = Commande.objects.filter(statut_commande='Creer').count()
            commandes_en_cours = Commande.objects.filter(statut_commande='En cours').count()
            commandes_a_preparer = Commande.objects.filter(statut_commande='A Preparer').count()
            commandes_en_preparation = Commande.objects.filter(statut_commande='En Preparation').count()
            commandes_preparer = Commande.objects.filter(statut_commande='Preparer').count()
            commandes_livraison = Commande.objects.filter(statut_commande='Livraison').count()
            commandes_livrer = Commande.objects.filter(statut_commande='Livrer').count()
            commandes_suprimer = Commande.objects.filter(statut_commande='Suprimer').count()
            
            # KPI de performance
            # Taux de réception (réceptions cloturées / total réceptions)
            taux_reception = 0
            if total_receptions > 0:
                taux_reception = round((receptions_cloturer / total_receptions) * 100, 2)
            
            # Taux de préparation (commandes préparées / total commandes)
            taux_preparation = 0
            if total_commandes > 0:
                commandes_terminees = commandes_livrer + commandes_preparer
                taux_preparation = round((commandes_terminees / total_commandes) * 100, 2)
            
            # Quantités totales
            quantite_totale_receptionnee = ListProduct.objects.filter(
                statut_product='Valider'
            ).aggregate(total=Sum('quantite_recue'))['total'] or 0
            
            quantite_totale_preparee = ListCommande.objects.filter(
                statut_article='Preparer'
            ).aggregate(total=Sum('quantite_preparer'))['total'] or 0
            
            # Articles en stock
            articles_en_stock = Stock.objects.filter(quantiter_dispo__gt=0).count()
            articles_rupture_stock = Stock.objects.filter(quantiter_dispo=0).count()
            
            # Articles avec stock critique (sous le stock de sécurité)
            articles_stock_critique = Stock.objects.filter(
                reference_article__safety_stock__gt=0,
                quantiter_dispo__lt=models.F('reference_article__safety_stock')
            ).count()
            
            # Articles avec traçabilité (lot/DLC)
            articles_trace = Stock.objects.exclude(n_lot__isnull=True).exclude(n_lot='').count()
            
            # Articles sous stock minimum
            today = timezone.now().date()
            articles_sous_min = Stock.objects.filter(
                reference_article__min_stock__gt=0,
                quantiter_dispo__lt=models.F('reference_article__min_stock')
            ).count()
            
            # Valeur totale du stock (estimation)
            # Calculer la valeur en tenant compte de la devise et conversion en MAD
            valeur_stock = 0
            taux_conversion_eur_mad = 11  # 1 EUR = 11 MAD
            taux_conversion_usd_mad = 9.5  # 1 USD ≈ 9.5 MAD (approximation)
            
            # Récupérer tous les stocks avec leurs articles
            stocks = Stock.objects.select_related('reference_article').filter(quantiter_dispo__gt=0)
            
            for stock in stocks:
                if stock.reference_article and stock.reference_article.unit_price:
                    prix_unitaire = float(stock.reference_article.unit_price)
                    devise = stock.reference_article.currency or 'EUR'  # Devise par défaut
                    quantite = stock.quantiter_dispo
                    
                    # Convertir en MAD selon la devise
                    if devise.upper() == 'EUR':
                        prix_mad = prix_unitaire * taux_conversion_eur_mad
                    elif devise.upper() == 'USD':
                        prix_mad = prix_unitaire * taux_conversion_usd_mad
                    elif devise.upper() == 'MAD':
                        prix_mad = prix_unitaire
                    elif devise.upper() == 'GBP':
                        prix_mad = prix_unitaire * 13  # 1 GBP ≈ 13 MAD
                    else:
                        prix_mad = prix_unitaire * taux_conversion_eur_mad  # Par défaut EUR
                    
                    valeur_stock += quantite * prix_mad
            
            # Arrondir à 2 décimales
            valeur_stock = round(valeur_stock, 2)
            
            # Taux d'utilisation des emplacements
            total_emplacements = Emplacement.objects.filter(statut_emplacement='ACTIVER').count()
            emplacements_utilises = Stock.objects.values('reference_emplacement').distinct().count()
            
            taux_utilisation_emplacements = 0
            if total_emplacements > 0:
                taux_utilisation_emplacements = round((emplacements_utilises / total_emplacements) * 100, 2)
            
            # Détails d'utilisation par zone
            zones_utilisation = {}
            emplacements_par_zone = Emplacement.objects.filter(statut_emplacement='ACTIVER').values('zone__zone_name').annotate(
                total=Count('id')
            )
            stocks_par_zone = Stock.objects.values('reference_emplacement__zone__zone_name').annotate(
                utilises=Count('reference_emplacement', distinct=True)
            )
            
            for zone in emplacements_par_zone:
                zone_name = zone['zone__zone_name']
                if not zone_name:
                    zone_name = 'Sans zone'
                zones_utilisation[zone_name] = {
                    'total': zone['total'],
                    'utilises': 0
                }
            
            for stock_zone in stocks_par_zone:
                zone_name = stock_zone['reference_emplacement__zone__zone_name']
                if not zone_name:
                    zone_name = 'Sans zone'
                if zone_name in zones_utilisation:
                    zones_utilisation[zone_name]['utilises'] = stock_zone['utilises']
            
            # Préparer les données pour le graphique
            zone_labels = []
            zone_taux = []
            zone_utilises = []
            zone_totaux = []
            
            for zone_name, data in zones_utilisation.items():
                zone_labels.append(zone_name)
                total = data['total']
                utilises = data['utilises']
                taux = (utilises / total * 100) if total > 0 else 0
                zone_taux.append(round(taux, 1))
                zone_utilises.append(utilises)
                zone_totaux.append(total)
            
            # Fournisseurs actifs
            fournisseurs_actifs = Fournisseur.objects.filter(statut_fournisseur="Actif").count()
            
            # Magasins actifs
            magasins_actifs = Magasin.objects.filter(statut_magasin="ACTIVER").count()
            # Préparateurs actifs
            preparateurs_actifs = Preparateur.objects.filter(statut_transporteur="ACTIVER").count()
            
            # KPI de tendance (comparaison avec hier)
            receptions_hier = Reception.objects.filter(
                category_reception='Reception',
                date_created_reception__date=yesterday
            ).exclude(statut_reception='Suprimer').count()
            
            commandes_hier = Commande.objects.filter(
                date_created_commande__date=yesterday
            ).exclude(statut_commande='Suprimer').count()
            
            # Calcul des tendances
            tendance_receptions = 0
            if receptions_hier > 0:
                tendance_receptions = round(((receptions_aujourd_hui - receptions_hier) / receptions_hier) * 100, 2)
            
            tendance_commandes = 0
            if commandes_hier > 0:
                tendance_commandes = round(((commandes_aujourd_hui - commandes_hier) / commandes_hier) * 100, 2)
            
            data = {
                'total_receptions': total_receptions,
                'total_commandes': total_commandes,
                'total_retours': total_retours,
                'receptions_aujourd_hui': receptions_aujourd_hui,
                'commandes_aujourd_hui': commandes_aujourd_hui,
                'receptions_semaine': receptions_semaine,
                'commandes_semaine': commandes_semaine,
                'receptions_mois': receptions_mois,
                'commandes_mois': commandes_mois,
                'receptions_creer': receptions_creer,
                'receptions_en_cours': receptions_en_cours,
                'receptions_cloturer': receptions_cloturer,
                'receptions_suprimer': receptions_suprimer,
                'receptions_archiver': receptions_archiver,
                'commandes_creer': commandes_creer,
                'commandes_en_cours': commandes_en_cours,
                'commandes_a_preparer': commandes_a_preparer,
                'commandes_en_preparation': commandes_en_preparation,
                'commandes_preparer': commandes_preparer,
                'commandes_livraison': commandes_livraison,
                'commandes_livrer': commandes_livrer,
                'commandes_suprimer': commandes_suprimer,
                'taux_reception': taux_reception,
                'taux_preparation': taux_preparation,
                'quantite_totale_receptionnee': quantite_totale_receptionnee,
                'quantite_totale_preparee': quantite_totale_preparee,
                'articles_en_stock': articles_en_stock,
                'articles_rupture_stock': articles_rupture_stock,
                'articles_stock_critique': articles_stock_critique,
                'articles_trace': articles_trace,
                'articles_sous_min': articles_sous_min,
                'valeur_stock': round(float(valeur_stock) if valeur_stock else 0, 2),
                'taux_utilisation_emplacements': taux_utilisation_emplacements,
                'total_emplacements': total_emplacements,
                'emplacements_utilises': emplacements_utilises,
                'zone_labels': zone_labels,
                'zone_taux': zone_taux,
                'zone_utilises': zone_utilises,
                'zone_totaux': zone_totaux,
                'fournisseurs_actifs': fournisseurs_actifs,
                'magasins_actifs': magasins_actifs,
                'preparateurs_actifs': preparateurs_actifs,
                'tendance_receptions': tendance_receptions,
                'tendance_commandes': tendance_commandes,
            }
            
            return JsonResponse(data)
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)






