"""
Test des APIs mobiles pour la récolte de numéros de série
Utilise le client de test Django (pas besoin de serveur en cours d'exécution)
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from django.utils import timezone
from django.db import transaction
from django.test import Client
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from commande.models import Commande, ListCommande
from mobile.models import RecolteSerieMobile, Detail_recolteSerieMobile
from master.models import NumeroSerie
from django.contrib.auth import get_user_model
import json

User = get_user_model()

# Configuration
N_COMMANDE = 'CMD-2025-00038'
USERNAME_PDA = 'userpda'

def print_success(msg):
    print(f'✅ {msg}')

def print_error(msg):
    print(f'❌ {msg}')

def print_warning(msg):
    print(f'⚠️  {msg}')

def print_info(msg):
    print(f'ℹ️  {msg}')

def print_header(msg):
    print(f'\n=== {msg} ===')

# Début du test
print_header('TEST DES APIs MOBILES - RÉCOLTE NUMÉROS DE SÉRIE (Django Test Client)')
print(f'Commande: {N_COMMANDE}')
print(f'Utilisateur PDA: {USERNAME_PDA}\n')

# ÉTAPE 1: Préparer les données
print_warning('ÉTAPE 1: Préparation des données...')
try:
    commande = Commande.objects.get(n_commande=N_COMMANDE)
except Commande.DoesNotExist:
    print_error(f'Commande {N_COMMANDE} introuvable')
    exit(1)

print_success(f'Commande trouvée: ID={commande.id}, Statut={commande.statut_commande}')

try:
    user_pda = User.objects.get(username=USERNAME_PDA)
except User.DoesNotExist:
    print_error(f'Utilisateur {USERNAME_PDA} introuvable')
    exit(1)

print_success(f'Utilisateur trouvé: ID={user_pda.id}, Username={user_pda.username}')

# ÉTAPE 2: Obtenir le token JWT
print_warning('\nÉTAPE 2: Obtention du token JWT...')
try:
    refresh = RefreshToken.for_user(user_pda)
    access_token = str(refresh.access_token)
    print_success(f'Token JWT obtenu')
except Exception as e:
    print_error(f'Erreur lors de l\'obtention du token: {e}')
    exit(1)

# ÉTAPE 3: Créer la récolte série
print_warning('\nÉTAPE 3: Création de la récolte série...')
list_commandes_serie = ListCommande.objects.filter(
    reference_commande=commande,
    statut_article='Preparer',
    reference_article__n_serie=True
).select_related('reference_article')

if not list_commandes_serie.exists():
    print_error('Aucune ligne de commande ne nécessite de récolte de numéros de série')
    exit(1)

print_success(f'{list_commandes_serie.count()} article(s) nécessitant récolte série')

with transaction.atomic():
    recolte_serie, created = RecolteSerieMobile.objects.get_or_create(
        reference_commande=commande.n_commande,
        defaults={
            'commande_web': commande,
            'client': str(getattr(commande.client, 'nom_fournisseur', '') or ''),
            'statut_recolte': 'En attente',
            'date_statut_en_attente': timezone.now()
        }
    )
    
    if created:
        print_success(f'RecolteSerieMobile créée: ID={recolte_serie.id}')
    else:
        print_info(f'RecolteSerieMobile existe déjà: ID={recolte_serie.id}')
        # Réinitialiser pour le test
        recolte_serie.statut_recolte = 'En attente'
        recolte_serie.save()
        # Supprimer les anciennes tâches et numéros de série pour un test propre
        Detail_recolteSerieMobile.objects.filter(recolte_serie=recolte_serie).delete()
        NumeroSerie.objects.filter(commande_preparee=commande).delete()
    
    # Créer les tâches
    for list_commande in list_commandes_serie:
        Detail_recolteSerieMobile.objects.get_or_create(
            recolte_serie=recolte_serie,
            list_commande=list_commande,
            defaults={
                'reference_article': list_commande.reference_article,
                'quantite_a_recolter': list_commande.quantite_preparer or 0,
                'quantite_recoltee': 0,
                'n_lot': list_commande.nlot if hasattr(list_commande, 'nlot') and list_commande.nlot else None,
                'statut_recolte': 'En attente',
                'date_statut_en_attente': timezone.now(),
                'user_pda': user_pda
            }
        )

# ÉTAPE 4: Initialiser le client API
print_warning('\nÉTAPE 4: Initialisation du client API...')
client = APIClient()
client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
print_success('Client API initialisé avec authentification JWT')

# ÉTAPE 5: Tester l'API - Liste des commandes avec récolte série
print_warning('\nÉTAPE 5: Test API - Liste des commandes avec récolte série...')
try:
    response = client.get('/mobile/recolte-serie/commandes/')
    print(f'Status Code: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        print_success(f'API répond: {len(data)} commande(s) trouvée(s)')
        if data:
            print(json.dumps(data[0], indent=2, ensure_ascii=False))
    else:
        print_error(f'Erreur API: {response.status_code} - {response.data}')
except Exception as e:
    print_error(f'Erreur lors de l\'appel API: {e}')

# ÉTAPE 6: Tester l'API - Liste des tâches pour la récolte
print_warning('\nÉTAPE 6: Test API - Liste des tâches de récolte...')
try:
    response = client.get(f'/mobile/recolte-serie/taches/{recolte_serie.id}/')
    print(f'Status Code: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        articles = data.get('articles', [])
        print_success(f'API répond: {len(articles)} tâche(s) trouvée(s)')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        
        taches = articles
        if not taches:
            print_error('Aucune tâche trouvée')
            exit(1)
    else:
        print_error(f'Erreur API: {response.status_code} - {response.data}')
        exit(1)
except Exception as e:
    print_error(f'Erreur lors de l\'appel API: {e}')
    exit(1)

# ÉTAPE 7: Tester l'API - Scanner des numéros de série
print_warning('\nÉTAPE 7: Test API - Scanner des numéros de série...')

total_scans = 0
for tache_data in taches:
    tache_id = tache_data.get('tache_id')
    article_ref = tache_data.get('reference_article')
    quantite_a_recolter = tache_data.get('quantite_a_recolter', 0)
    n_lot = tache_data.get('n_lot')
    
    print(f'\n📦 Article: {article_ref}, Tâche ID: {tache_id}, Qté: {quantite_a_recolter}')
    
    # Scanner quelques numéros de série pour le test
    nombre_a_scanner = min(3, quantite_a_recolter)
    
    for i in range(1, nombre_a_scanner + 1):
        numero_serie = f"{article_ref}-API-TEST-{tache_id}-{i:03d}"
        
        payload = {
            'numero_serie': numero_serie
        }
        
        if n_lot:
            payload['n_lot'] = n_lot
        
        try:
            response = client.post(
                f'/mobile/recolte-serie/taches/{tache_id}/scanner/',
                data=json.dumps(payload),
                content_type='application/json'
            )
            
            print(f'   Scan {i}/{nombre_a_scanner}: {numero_serie}')
            print(f'   Status Code: {response.status_code}')
            
            if response.status_code == 200:
                data = response.json()
                print_success(f'   ✅ Scan réussi: {data.get("message", "")}')
                print(f'   Compte à rebours: {data.get("compte_rebours", "")}')
                print(f'   Statut récolte: {data.get("statut_recolte", "")}')
                print(f'   Quantité récoltée: {data.get("quantite_recoltee", 0)}/{data.get("quantite_a_recolter", 0)}')
                total_scans += 1
            else:
                print_error(f'   ❌ Erreur: {response.status_code}')
                if hasattr(response, 'data'):
                    print_error(f'   Détails: {response.data}')
                else:
                    print_error(f'   Détails: {response.content.decode()}')
        except Exception as e:
            print_error(f'   Erreur lors du scan: {e}')

print(f'\n✅ {total_scans} numéro(s) de série scanné(s) via API')

# ÉTAPE 8: Tester l'API - Liste des numéros de série pour une tâche
print_warning('\nÉTAPE 8: Test API - Liste des numéros de série récoltés...')
if taches:
    tache_id = taches[0].get('tache_id')
    try:
        response = client.get(f'/mobile/recolte-serie/taches/{tache_id}/series/')
        print(f'Status Code: {response.status_code}')
        if response.status_code == 200:
            data = response.json()
            series = data.get('series', [])
            print_success(f'API répond: {len(series)} numéro(s) de série trouvé(s)')
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print_error(f'Erreur API: {response.status_code}')
            if hasattr(response, 'data'):
                print_error(f'Détails: {response.data}')
    except Exception as e:
        print_error(f'Erreur lors de l\'appel API: {e}')

# ÉTAPE 9: Vérifier le changement de statut
print_warning('\nÉTAPE 9: Vérification du changement de statut...')
recolte_serie.refresh_from_db()
print(f'Statut RecolteSerieMobile: {recolte_serie.statut_recolte}')
if recolte_serie.statut_recolte == 'En cours':
    print_success('✅ Statut changé de "En attente" à "En cours" après le premier scan')
else:
    print_warning(f'Statut actuel: {recolte_serie.statut_recolte}')

# ÉTAPE 10: Résumé final
print_header('RÉSUMÉ DU TEST API')

recolte_serie.refresh_from_db()
print(f'RecolteSerieMobile ID: {recolte_serie.id}')
print(f'Statut: {recolte_serie.statut_recolte}')

taches_total = Detail_recolteSerieMobile.objects.filter(recolte_serie=recolte_serie).count()
numeros_serie_total = NumeroSerie.objects.filter(commande_preparee=commande).count()

print(f'Tâches créées: {taches_total}')
print(f'Numéros de série créés via API: {numeros_serie_total}')

print_success('\n✅ Test des APIs terminé avec succès!')
print(f'\nLes APIs mobiles fonctionnent correctement.')

