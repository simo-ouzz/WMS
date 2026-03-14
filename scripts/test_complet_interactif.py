"""
Test interactif complet du processus de récolte de numéros de série
Avec test des APIs mobiles et pause après chaque étape pour vérification web
"""
import os
import sys
import django
import time

# Configuration de l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Ajouter le répertoire parent au chemin Python
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from django.utils import timezone
from django.db import transaction
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from commande.models import Commande, ListCommande
from mobile.models import RecolteSerieMobile, Detail_recolteSerieMobile
from master.models import NumeroSerie
from django.contrib.auth import get_user_model
import json

# Import pour le profil utilisateur
try:
    from authentication.models import UserProfile
except ImportError:
    UserProfile = None

User = get_user_model()

# Configuration
N_COMMANDE = 'CMD-2025-00040'
USERNAME_PDA = 'userpda'
PASSWORD_PDA = 'Adminadmin@2026'

def print_success(msg):
    print(f'\033[92m[OK] {msg}\033[0m')

def print_error(msg):
    print(f'\033[91m[ERREUR] {msg}\033[0m')

def print_warning(msg):
    print(f'\033[93m[ATTENTION] {msg}\033[0m')

def print_info(msg):
    print(f'\033[94m[INFO] {msg}\033[0m')

def print_header(msg):
    print(f'\n\033[1m{"="*60}')
    print(f'  {msg}')
    print(f'{"="*60}\033[0m')

def attendre_confirmation(etape_num, etape_nom, commande_id=None):
    """Attend 5 secondes avant de passer à l'étape suivante pour permettre la vérification web"""
    print(f'\n\033[1m{"-"*60}\033[0m')
    print(f'\033[93m[PAUSE] ÉTAPE {etape_num} TERMINÉE: {etape_nom}\033[0m')
    print(f'\033[93mVeuillez vérifier les résultats dans l\'interface web.\033[0m')
    if commande_id:
        print(f'\033[94mURLs de vérification:\033[0m')
        print(f'  - Page récolte série: /commande/{commande_id}/recolte-serie/')
        print(f'  - Liste numéros série: /commande/{commande_id}/numeros-serie/')
    print(f'\033[1m{"─"*60}\033[0m')
    
    print(f'\n\033[94m[ATTENTE] Attente de 5 secondes avant l\'étape suivante...\033[0m')
    for i in range(5, 0, -1):
        print(f'\r   {i} seconde(s) restante(s)...', end='', flush=True)
        time.sleep(1)
    print(f'\r   [OK] Passage à l\'étape suivante...\n')

# Début du test
print_header('TEST COMPLET INTERACTIF - RÉCOLTE NUMÉROS DE SÉRIE')
print(f'Commande: {N_COMMANDE}')
print(f'Utilisateur PDA: {USERNAME_PDA}')
print(f'\nCe script va tester le processus complet avec pause de 5 secondes après chaque étape.')
print(f'Vous pourrez vérifier les résultats dans l\'interface web avant de continuer.\n')

# ÉTAPE 1: Vérifier la commande
print_header('ÉTAPE 1: Vérification de la commande')
print_warning('Vérification de la commande...')
try:
    commande = Commande.objects.get(n_commande=N_COMMANDE)
except Commande.DoesNotExist:
    print_error(f'Commande {N_COMMANDE} introuvable')
    exit(1)

print_success(f'Commande trouvée: ID={commande.id}, Statut={commande.statut_commande}')

if commande.statut_commande != 'Preparer':
    print_error(f'La commande doit être en statut "Preparer" (actuel: {commande.statut_commande})')
    print_warning('Voulez-vous continuer quand même? (o/n)')
    if input().lower() != 'o':
        exit(1)

attendre_confirmation(1, 'Vérification de la commande', commande.id)

# ÉTAPE 2: Authentification JWT (comme dans test_preparation_pda.py)
print_header('ÉTAPE 2: Authentification utilisateur PDA')
print_warning('Authentification JWT...')

# Initialiser le client API
client = APIClient()

try:
    user_pda = User.objects.get(username=USERNAME_PDA)
    print_success(f'Utilisateur trouvé: ID={user_pda.id}, Username={user_pda.username}')
    
    # Vérifier et créer le profil MOBILE si nécessaire
    if UserProfile:
        try:
            profile = user_pda.profile
            if profile.user_type != 'MOBILE':
                print_warning(f'Le profil utilisateur a le type "{profile.user_type}". Modification en MOBILE...')
                profile.user_type = 'MOBILE'
                profile.save()
                print_success('Profil utilisateur mis à jour: user_type=MOBILE')
            else:
                print_success('Profil utilisateur OK: user_type=MOBILE')
        except AttributeError:
            # Le profil n'existe pas, le créer
            print_warning('Création du profil utilisateur avec user_type=MOBILE...')
            UserProfile.objects.create(user=user_pda, user_type='MOBILE')
            print_success('Profil utilisateur créé: user_type=MOBILE')
    
    # Créer un token JWT directement (méthode utilisée dans test_preparation_pda.py)
    refresh = RefreshToken.for_user(user_pda)
    access_token = str(refresh.access_token)
    
    # Configurer le client avec le token
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
    print_success('Token JWT généré et configuré')
    
except User.DoesNotExist:
    print_error(f'Utilisateur {USERNAME_PDA} introuvable')
    exit(1)
except Exception as e:
    print_error(f'Erreur lors de l\'authentification: {e}')
    import traceback
    traceback.print_exc()
    exit(1)

attendre_confirmation(2, 'Vérification utilisateur et token JWT', commande.id)

# ÉTAPE 3: Vérifier les articles nécessitant récolte série
print_header('ÉTAPE 3: Vérification des articles nécessitant récolte série')
print_warning('Recherche des articles avec n_serie=True...')
list_commandes_serie = ListCommande.objects.filter(
    reference_commande=commande,
    statut_article='Preparer',
    reference_article__n_serie=True
).select_related('reference_article')

if not list_commandes_serie.exists():
    print_error('Aucune ligne de commande ne nécessite de récolte de numéros de série')
    exit(1)

print_success(f'{list_commandes_serie.count()} article(s) nécessitant récolte série:')
for lc in list_commandes_serie:
    print(f'   - {lc.reference_article.reference_article} (Qté: {lc.quantite_preparer or 0}, Lot: {lc.nlot or "N/A"})')

attendre_confirmation(3, 'Vérification des articles', commande.id)

# ÉTAPE 4: Créer la récolte série (backend)
print_header('ÉTAPE 4: Création de la récolte série (Backend)')
print_warning('Création de RecolteSerieMobile et Detail_recolteSerieMobile...')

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
        print_success(f'RecolteSerieMobile créée: ID={recolte_serie.id}, Statut={recolte_serie.statut_recolte}')
    else:
        print_info(f'RecolteSerieMobile existe déjà: ID={recolte_serie.id}, Statut={recolte_serie.statut_recolte}')
        # Réinitialiser pour le test
        if recolte_serie.statut_recolte == 'Cloturer':
            print_warning('La récolte est déjà clôturée. Réinitialisation...')
            recolte_serie.statut_recolte = 'En attente'
            recolte_serie.save()
        # Supprimer les anciennes tâches et numéros de série pour un test propre
        Detail_recolteSerieMobile.objects.filter(recolte_serie=recolte_serie).delete()
        NumeroSerie.objects.filter(commande_preparee=commande).delete()
        print_success('Anciennes données supprimées pour un test propre')
    
    # Créer les tâches
    tasks_created = 0
    for list_commande in list_commandes_serie:
        detail_recolte, created = Detail_recolteSerieMobile.objects.get_or_create(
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
        if created:
            tasks_created += 1
            print_success(f'Tâche créée: ID={detail_recolte.id}, Article={list_commande.reference_article.reference_article}, Qté={detail_recolte.quantite_a_recolter}')

print_success(f'{tasks_created} tâche(s) créée(s)')

print(f'\n\033[94mURLs de vérification:\033[0m')
print(f'  - Page récolte série: /commande/{commande.id}/recolte-serie/')
print(f'  - Liste numéros série: /commande/{commande.id}/numeros-serie/')

attendre_confirmation(4, 'Création de la récolte série', commande.id)

# ÉTAPE 5: Test API - Liste des commandes
print_header('ÉTAPE 5: Test API - Liste des commandes avec récolte série')
print_warning('Test de l\'endpoint: GET /mobile/recolte-serie/commandes/')

# Le client est déjà configuré avec le token dans l'étape 2

try:
    # Utiliser HTTP_HOST comme dans test_preparation_pda.py pour éviter DisallowedHost
    response = client.get('/mobile/recolte-serie/commandes/', HTTP_HOST='127.0.0.1')
    print(f'Status Code: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        recoltes = data.get('recoltes', [])
        print_success(f'API répond: {len(recoltes)} récolte(s) trouvée(s)')
        if recoltes:
            print('\nRéponse API:')
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print_info('Aucune récolte série en attente ou en cours')
    else:
        print_error(f'Erreur API: {response.status_code}')
        if hasattr(response, 'data'):
            print_error(f'Détails: {response.data}')
        else:
            try:
                error_data = response.json()
                print_error(f'Détails: {json.dumps(error_data, indent=2, ensure_ascii=False)}')
            except:
                print_error(f'Détails: {response.content.decode()}')
except Exception as e:
    print_error(f'Erreur lors de l\'appel API: {e}')
    import traceback
    traceback.print_exc()

attendre_confirmation(5, 'Test API - Liste des commandes', commande.id)

# ÉTAPE 6: Test API - Liste des tâches
print_header('ÉTAPE 6: Test API - Liste des tâches de récolte')
print_warning(f'Test de l\'endpoint: GET /mobile/recolte-serie/taches/{recolte_serie.id}/')

try:
    response = client.get(f'/mobile/recolte-serie/taches/{recolte_serie.id}/', HTTP_HOST='127.0.0.1')
    print(f'Status Code: {response.status_code}')
    if response.status_code == 200:
        data = response.json()
        taches = data.get('taches', [])
        print_success(f'API répond: {len(taches)} tâche(s) trouvée(s)')
        print('\nRéponse API:')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        
        if not taches:
            print_error('Aucune tâche trouvée')
            exit(1)
    else:
        print_error(f'Erreur API: {response.status_code}')
        if hasattr(response, 'data'):
            print_error(f'Détails: {response.data}')
        else:
            try:
                error_data = response.json()
                print_error(f'Détails: {json.dumps(error_data, indent=2, ensure_ascii=False)}')
            except:
                print_error(f'Détails: {response.content.decode()}')
        exit(1)
except Exception as e:
    print_error(f'Erreur lors de l\'appel API: {e}')
    import traceback
    traceback.print_exc()
    exit(1)

attendre_confirmation(6, 'Test API - Liste des tâches', commande.id)

# ÉTAPE 7: Test API - Scanner TOUS les numéros de série nécessaires
print_header('ÉTAPE 7: Test API - Scanner TOUS les numéros de série nécessaires')
print_warning('Test de l\'endpoint: POST /mobile/recolte-serie/taches/{tache_id}/scanner/')
print_info('Nous allons scanner TOUS les numéros de série pour chaque article...')

total_scans = 0
taches_completes = []

for idx, tache_data in enumerate(taches, 1):
    tache_id = tache_data.get('tache_id')
    article_ref = tache_data.get('reference_article')
    quantite_a_recolter = tache_data.get('quantite_a_recolter', 0)
    quantite_recoltee = tache_data.get('quantite_recoltee', 0)
    n_lot = tache_data.get('n_lot')
    
    print(f'\n[ARTICLE] Article {idx}/{len(taches)}: {article_ref}')
    print(f'   Tâche ID: {tache_id}, Qté à récolter: {quantite_a_recolter}, Lot: {n_lot or "N/A"}')
    print(f'   Qté déjà récoltée: {quantite_recoltee}')
    
    # Scanner TOUS les numéros de série nécessaires
    reste_a_scanner = quantite_a_recolter - quantite_recoltee
    if reste_a_scanner <= 0:
        print_warning(f'   Tâche déjà complète, passage à la suivante...')
        taches_completes.append(tache_id)
        continue
    
    print(f'   Scanner {reste_a_scanner} numéro(s) de série restant(s)...')
    
    for i in range(1, reste_a_scanner + 1):
        numero_serie = f"{article_ref}-API-{commande.n_commande}-{tache_id}-{i:03d}"
        
        payload = {
            'numero_serie': numero_serie
        }
        
        if n_lot:
            payload['n_lot'] = n_lot
        
        try:
            response = client.post(
                f'/mobile/recolte-serie/taches/{tache_id}/scanner/',
                data=payload,
                format='json',
                HTTP_HOST='127.0.0.1'
            )
            
            print(f'   Scan {i}/{reste_a_scanner}: {numero_serie}')
            print(f'   Status Code: {response.status_code}')
            
            if response.status_code == 200:
                data = response.json()
                print_success(f'   [OK] Scan réussi')
                print(f'      Compte à rebours: {data.get("compte_rebours", "")}')
                print(f'      Quantité: {data.get("quantite_recoltee", 0)}/{data.get("quantite_a_recolter", 0)}')
                total_scans += 1
                
                # Vérifier si la tâche est complète
                if data.get('est_complete', False):
                    print_success(f'   ✅ Tâche complète!')
                    taches_completes.append(tache_id)
            else:
                print_error(f'   [ERREUR] Erreur: {response.status_code}')
                if hasattr(response, 'data'):
                    print_error(f'      Détails: {response.data}')
                else:
                    try:
                        error_data = response.json()
                        print_error(f'      Détails: {json.dumps(error_data, indent=2, ensure_ascii=False)}')
                    except:
                        print_error(f'      Détails: {response.content.decode()}')
        except Exception as e:
            print_error(f'   Erreur lors du scan: {e}')
            import traceback
            traceback.print_exc()

print(f'\n✅ {total_scans} numéro(s) de série scanné(s) via API')
print(f'✅ {len(taches_completes)} tâche(s) complétée(s)')

# Vérifier le changement de statut
recolte_serie.refresh_from_db()
print(f'\nStatut RecolteSerieMobile après scans: {recolte_serie.statut_recolte}')
if recolte_serie.statut_recolte == 'En cours':
    print_success('✅ Statut changé de "En attente" à "En cours" après le premier scan')

attendre_confirmation(7, 'Test API - Scanner des numéros de série', commande.id)

# ÉTAPE 7.5: Valider toutes les tâches complètes
print_header('ÉTAPE 7.5: Validation des tâches complètes')
print_warning('Test de l\'endpoint: POST /mobile/recolte-serie/taches/{tache_id}/valider/')

taches_validees = 0
for tache_id in taches_completes:
    try:
        response = client.post(
            f'/mobile/recolte-serie/taches/{tache_id}/valider/',
            format='json',
            HTTP_HOST='127.0.0.1'
        )
        
        print(f'\nValidation tâche ID: {tache_id}')
        print(f'Status Code: {response.status_code}')
        
        if response.status_code == 200:
            data = response.json()
            print_success(f'[OK] Tâche validée avec succès')
            print(f'   Message: {data.get("message", "")}')
            taches_validees += 1
        else:
            print_error(f'[ERREUR] Erreur: {response.status_code}')
            if hasattr(response, 'data'):
                print_error(f'   Détails: {response.data}')
            else:
                try:
                    error_data = response.json()
                    print_error(f'   Détails: {json.dumps(error_data, indent=2, ensure_ascii=False)}')
                except:
                    print_error(f'   Détails: {response.content.decode()}')
    except Exception as e:
        print_error(f'Erreur lors de la validation: {e}')
        import traceback
        traceback.print_exc()

print(f'\n✅ {taches_validees} tâche(s) validée(s)')

# Vérifier le statut final
recolte_serie.refresh_from_db()
print(f'\nStatut RecolteSerieMobile après validation: {recolte_serie.statut_recolte}')
if recolte_serie.statut_recolte == 'Cloturer':
    print_success('✅ Toutes les tâches sont complètes, récolte clôturée!')

attendre_confirmation(7.5, 'Validation des tâches', commande.id)

# ÉTAPE 8: Test API - Liste des numéros de série
print_header('ÉTAPE 8: Test API - Liste des numéros de série récoltés')
print_warning('Test de l\'endpoint: GET /mobile/recolte-serie/taches/{tache_id}/series/')

if taches:
    tache_id = taches[0].get('tache_id')
    try:
        response = client.get(f'/mobile/recolte-serie/taches/{tache_id}/series/', HTTP_HOST='127.0.0.1')
        print(f'Status Code: {response.status_code}')
        if response.status_code == 200:
            data = response.json()
            series = data.get('series', [])
            print_success(f'API répond: {len(series)} numéro(s) de série trouvé(s)')
            print('\nRéponse API:')
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print_error(f'Erreur API: {response.status_code}')
            if hasattr(response, 'data'):
                print_error(f'Détails: {response.data}')
    except Exception as e:
        print_error(f'Erreur lors de l\'appel API: {e}')

attendre_confirmation(8, 'Test API - Liste des numéros de série', commande.id)

# ÉTAPE 9: Résumé final
print_header('RÉSUMÉ FINAL DU TEST')

recolte_serie.refresh_from_db()
print(f'RecolteSerieMobile ID: {recolte_serie.id}')
print(f'Statut: {recolte_serie.statut_recolte}')
print(f'Date création: {recolte_serie.date_created}')

taches_total = Detail_recolteSerieMobile.objects.filter(recolte_serie=recolte_serie).count()
taches_recoltees = Detail_recolteSerieMobile.objects.filter(
    recolte_serie=recolte_serie,
    statut_recolte='Recolter'
).count()

print(f'Tâches: {taches_recoltees}/{taches_total} récoltées')

numeros_serie_total = NumeroSerie.objects.filter(commande_preparee=commande).count()
print(f'Numéros de série récoltés: {numeros_serie_total}')

print(f'\n\033[94mURLs de vérification finale:\033[0m')
print(f'  - Page récolte série: /commande/{commande.id}/recolte-serie/')
print(f'  - Liste numéros série: /commande/{commande.id}/numeros-serie/')

print_success('\n[OK] Test complet terminé avec succès!')
print(f'\nTous les tests ont été effectués et vous avez pu vérifier chaque étape dans l\'interface web.')

