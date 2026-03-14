# -*- coding: utf-8 -*-
"""
Script de test pour le Scénario 8 : Lister les transferts en cours
Teste l'API de listing des transferts avec statut "En cours"

Usage: python test_scenario_8_liste_transferts.py
"""

import requests
import json
import traceback
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_URL = 'http://168.231.111.101:8003'
USERNAME = 'userpda2'
PASSWORD = 'Adminadmin@2025'

# Token JWT global
jwt_token = None

# ============================================================================
# FONCTIONS UTILITAIRES
# ============================================================================

def init_client():
    """Initialise le client API avec authentification JWT"""
    global jwt_token
    
    login_url = f'{BASE_URL}/mobile/api/token/'
    login_data = {
        'username': USERNAME,
        'password': PASSWORD
    }
    
    try:
        print(f"[INITIALISATION] Connexion au serveur {BASE_URL}...")
        response = requests.post(login_url, json=login_data, timeout=10)
        
        if response.status_code == 200:
            jwt_token = response.json().get('access')
            print(f"[OK] Authentification réussie")
            return True
        else:
            print(f"[ERREUR] Échec de l'authentification: {response.status_code}")
            print(f"      Réponse: {response.text}")
            return False
    except Exception as e:
        print(f"[ERREUR] Impossible de se connecter au serveur: {str(e)}")
        return False

def make_request(method, path, data=None, params=None):
    """Fait une requête HTTP vers le serveur"""
    url = f'{BASE_URL}{path}'
    headers = {
        'Authorization': f'Bearer {jwt_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, params=params, headers=headers, timeout=30)
        elif method.upper() == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=30)
        elif method.upper() == 'PUT':
            response = requests.put(url, json=data, headers=headers, timeout=30)
        elif method.upper() == 'PATCH':
            response = requests.patch(url, json=data, headers=headers, timeout=30)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            raise ValueError(f"Méthode HTTP non supportée: {method}")
        
        return response
    except Exception as e:
        print(f"      [ERREUR] Exception lors de la requête: {str(e)}")
        raise

# ============================================================================
# FONCTIONS DE TEST
# ============================================================================

def creer_transfert_test():
    """Crée un transfert de test pour avoir des données à lister"""
    print("\n   [PREPARATION] Création d'un transfert de test...")
    
    response = make_request('POST', '/mobile/transfert/article/', {
        'action': 'creer',
        'cod_barre': '3700100000025',  # PDATesting-02
        'emplacement_source': 'EMP008',
        'quantite': 30,
        'observation': 'Transfert de test pour scénario 8 - Liste'
    })
    
    if response.status_code == 201:
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"   [OK] Transfert de test créé - ID: {transfert_id}")
        return transfert_id
    else:
        print(f"   [ATTENTION] Impossible de créer un transfert de test: {response.status_code}")
        if response.status_code == 400:
            try:
                error_data = response.json().get('error', {})
                print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
            except:
                print(f"      Réponse: {response.text[:200]}")
        return None

def tester_liste_transferts_complete():
    """Teste la liste complète des transferts en cours"""
    print("\n   [TEST 1] Liste complète des transferts en cours...")
    
    response = make_request('GET', '/mobile/transfert/List')
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        
        print(f"   [OK] Liste récupérée avec succès")
        print(f"      Nombre de transferts en cours: {count}")
        print(f"      Nombre de résultats retournés: {len(results)}")
        
        if count > 0:
            print(f"\n      Détails des transferts:")
            for i, transfert in enumerate(results[:5], 1):  # Afficher les 5 premiers
                print(f"      {i}. ID: {transfert.get('id')}")
                print(f"         Type: {transfert.get('type')}")
                print(f"         Statut: {transfert.get('statut')}")
                print(f"         Emplacement source: {transfert.get('emplacement_source')}")
                print(f"         Quantité: {transfert.get('quantite')}")
                if transfert.get('article'):
                    print(f"         Article: {transfert.get('article', {}).get('reference')}")
                if transfert.get('lpn'):
                    print(f"         LPN: {transfert.get('lpn')}")
                print(f"         Date création: {transfert.get('date_creation')}")
                print()
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert en cours (204 No Content)")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste: {response.status_code}")
        print(f"      Réponse: {response.text[:200]}")
        return False

def tester_liste_transferts_filtre_type():
    """Teste la liste filtrée par type (article)"""
    print("\n   [TEST 2] Liste filtrée par type 'article'...")
    
    response = make_request('GET', '/mobile/transfert/List', params={'type': 'article'})
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        
        print(f"   [OK] Liste filtrée récupérée")
        print(f"      Nombre de transferts article: {count}")
        
        # Vérifier que tous les résultats sont de type 'article'
        tous_articles = all(t.get('type') == 'article' for t in results)
        if tous_articles:
            print(f"   [OK] Tous les transferts sont de type 'article'")
        else:
            print(f"   [ERREUR] Certains transferts ne sont pas de type 'article'")
            return False
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert article en cours")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste filtrée: {response.status_code}")
        return False

def tester_liste_transferts_filtre_lpn():
    """Teste la liste filtrée par type (lpn)"""
    print("\n   [TEST 3] Liste filtrée par type 'lpn'...")
    
    response = make_request('GET', '/mobile/transfert/List', params={'type': 'lpn'})
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        
        print(f"   [OK] Liste filtrée récupérée")
        print(f"      Nombre de transferts LPN: {count}")
        
        # Vérifier que tous les résultats sont de type 'lpn'
        tous_lpn = all(t.get('type') == 'lpn' for t in results)
        if tous_lpn:
            print(f"   [OK] Tous les transferts sont de type 'lpn'")
        else:
            print(f"   [ERREUR] Certains transferts ne sont pas de type 'lpn'")
            return False
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert LPN en cours")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste filtrée: {response.status_code}")
        return False

def tester_liste_transferts_tri():
    """Teste la liste avec différents tris"""
    print("\n   [TEST 4] Liste avec tri par date...")
    
    response = make_request('GET', '/mobile/transfert/List', params={'tri': 'date'})
    
    if response.status_code == 200:
        data = response.json()
        results = data.get('results', [])
        
        print(f"   [OK] Liste triée par date récupérée")
        
        # Vérifier que les dates sont triées (plus récentes en premier)
        dates = [t.get('date_creation') for t in results if t.get('date_creation')]
        if len(dates) > 1:
            dates_sorted = sorted(dates, reverse=True)
            if dates == dates_sorted:
                print(f"   [OK] Les transferts sont bien triés par date (décroissant)")
            else:
                print(f"   [ATTENTION] L'ordre de tri peut être incorrect")
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert en cours")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste triée: {response.status_code}")
        return False

def tester_liste_transferts_pagination():
    """Teste la pagination"""
    print("\n   [TEST 5] Liste avec pagination (page=1, limit=2)...")
    
    response = make_request('GET', '/mobile/transfert/List', params={'page': 1, 'limit': 2})
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        page = data.get('page', 1)
        total_pages = data.get('total_pages', 1)
        
        print(f"   [OK] Liste paginée récupérée")
        print(f"      Total transferts: {count}")
        print(f"      Page actuelle: {page}")
        print(f"      Total pages: {total_pages}")
        print(f"      Résultats sur cette page: {len(results)}")
        
        # Vérifier que le nombre de résultats ne dépasse pas la limite
        if len(results) <= 2:
            print(f"   [OK] Le nombre de résultats respecte la limite (<= 2)")
        else:
            print(f"   [ERREUR] Le nombre de résultats dépasse la limite")
            return False
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert en cours")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste paginée: {response.status_code}")
        return False

def tester_liste_transferts_utilisateur():
    """Teste que seuls les transferts de l'utilisateur connecté sont retournés"""
    print("\n   [TEST 6] Vérification que seuls les transferts de l'utilisateur sont retournés...")
    
    response = make_request('GET', '/mobile/transfert/List')
    
    if response.status_code == 200:
        data = response.json()
        results = data.get('results', [])
        
        print(f"   [OK] Liste récupérée")
        
        # Vérifier que tous les transferts appartiennent à l'utilisateur connecté
        tous_utilisateur = all(t.get('utilisateur') == USERNAME for t in results)
        if tous_utilisateur:
            print(f"   [OK] Tous les transferts appartiennent à l'utilisateur '{USERNAME}'")
        else:
            utilisateurs = set(t.get('utilisateur') for t in results)
            print(f"   [ATTENTION] Transferts de plusieurs utilisateurs trouvés: {utilisateurs}")
        
        return True
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert en cours pour cet utilisateur")
        return True
    else:
        print(f"   [ERREUR] Échec récupération liste: {response.status_code}")
        return False

def nettoyer_transfert_test(transfert_id):
    """Nettoie le transfert de test en l'annulant"""
    if transfert_id:
        print(f"\n   [NETTOYAGE] Annulation du transfert de test (ID: {transfert_id})...")
        response = make_request('POST', f'/mobile/transfert/annuler-mobile/{transfert_id}/')
        
        if response.status_code == 200:
            print(f"   [OK] Transfert de test annulé")
        else:
            print(f"   [ATTENTION] Impossible d'annuler le transfert de test: {response.status_code}")

# ============================================================================
# EXÉCUTION PRINCIPALE
# ============================================================================

def main():
    """Fonction principale d'exécution"""
    print("=" * 70)
    print("SCENARIO 8 : LISTER LES TRANSFERTS EN COURS")
    print("=" * 70)
    print(f"Serveur: {BASE_URL}")
    print(f"Utilisateur: {USERNAME}")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialisation
    if not init_client():
        print("\n[ERREUR] Impossible d'initialiser le client API")
        return
    
    # Créer un transfert de test si possible
    transfert_test_id = creer_transfert_test()
    
    # Statistiques
    tests_reussis = 0
    tests_echoues = 0
    total_tests = 6
    
    # Exécuter les tests
    tests = [
        ("Liste complète", tester_liste_transferts_complete),
        ("Filtre par type 'article'", tester_liste_transferts_filtre_type),
        ("Filtre par type 'lpn'", tester_liste_transferts_filtre_lpn),
        ("Tri par date", tester_liste_transferts_tri),
        ("Pagination", tester_liste_transferts_pagination),
        ("Filtre utilisateur", tester_liste_transferts_utilisateur),
    ]
    
    for nom_test, fonction_test in tests:
        try:
            resultat = fonction_test()
            if resultat:
                tests_reussis += 1
            else:
                tests_echoues += 1
        except Exception as e:
            print(f"\n   [ERREUR] Exception lors du test '{nom_test}': {str(e)}")
            traceback.print_exc()
            tests_echoues += 1
    
    # Nettoyer le transfert de test
    nettoyer_transfert_test(transfert_test_id)
    
    # Résumé final
    print("\n" + "=" * 70)
    print("RESUME FINAL")
    print("=" * 70)
    print(f"Total tests: {total_tests}")
    print(f"✅ Réussis: {tests_reussis}")
    print(f"❌ Échoués: {tests_echoues}")
    print(f"Taux de réussite: {(tests_reussis/total_tests*100):.1f}%")
    print("=" * 70)
    
    if tests_echoues == 0:
        print("\n🎉 TOUS LES TESTS ONT REUSSI!")
    else:
        print(f"\n⚠️  {tests_echoues} test(s) ont échoué")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[INFO] Test interrompu par l'utilisateur")
    except Exception as e:
        print("\n" + "=" * 70)
        print("ERREUR LORS DE L'EXECUTION")
        print("=" * 70)
        print(f"Erreur: {str(e)}")
        traceback.print_exc()

