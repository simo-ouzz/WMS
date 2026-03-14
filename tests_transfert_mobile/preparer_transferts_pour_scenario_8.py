# -*- coding: utf-8 -*-
"""
Script pour préparer des transferts en cours pour tester le Scénario 8
Crée plusieurs transferts en cours (sans les finaliser) basés sur les scénarios précédents

Usage: python preparer_transferts_pour_scenario_8.py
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

def nettoyer_transferts_existants():
    """Nettoie les transferts en cours existants pour éviter les conflits"""
    print("\n[NETTOYAGE] Vérification des transferts en cours existants...")
    
    response = make_request('GET', '/mobile/transfert/List')
    
    if response.status_code == 200:
        data = response.json()
        transferts = data.get('results', [])
        
        if transferts:
            print(f"   [INFO] {len(transferts)} transfert(s) en cours trouvé(s)")
            print(f"   [INFO] Annulation des transferts existants...")
            
            for transfert in transferts:
                transfert_id = transfert.get('id')
                try:
                    response_annuler = make_request('POST', f'/mobile/transfert/annuler-mobile/{transfert_id}/')
                    if response_annuler.status_code == 200:
                        print(f"      [OK] Transfert {transfert_id} annulé")
                    else:
                        print(f"      [ATTENTION] Impossible d'annuler le transfert {transfert_id}")
                except Exception as e:
                    print(f"      [ERREUR] Exception lors de l'annulation du transfert {transfert_id}: {str(e)}")
        else:
            print(f"   [OK] Aucun transfert en cours existant")
    elif response.status_code == 204:
        print(f"   [OK] Aucun transfert en cours")
    else:
        print(f"   [ATTENTION] Impossible de récupérer la liste des transferts: {response.status_code}")

# ============================================================================
# DÉFINITION DES TRANSFERTS À CRÉER
# Basés sur les scénarios précédents et le stock actuel
# ============================================================================

TRANSFERTS_A_CREER = [
    {
        'numero': 1,
        'nom': 'Transfert Article Simple (PDATesting-04 avec LPN)',
        'type': 'article',
        'config': {
            'cod_barre': '3700100000049',  # PDATesting-04
            'emplacement_source': 'EMP010',  # 700 unités avec LPN-20251212-00003
            'quantite': 100,
            'generer_nouveau_lpn': False,
            'observation': 'Transfert préparé pour Scénario 8 - Test 1'
        }
    },
    {
        'numero': 2,
        'nom': 'Transfert Article avec LPN (PDATesting-02)',
        'type': 'article',
        'config': {
            'cod_barre': '3700100000025',  # PDATesting-02
            'emplacement_source': 'EMP006',  # 400 unités avec LPN-20251212-00005
            'quantite': 150,
            'generer_nouveau_lpn': False,
            'observation': 'Transfert préparé pour Scénario 8 - Test 2'
        }
    },
    {
        'numero': 3,
        'nom': 'Transfert Article sans LPN (PDATesting-01)',
        'type': 'article',
        'config': {
            'cod_barre': '3700100000018',  # PDATesting-01
            'emplacement_source': 'I-06-P1-09',  # 50 unités sans LPN
            'quantite': 30,
            'generer_nouveau_lpn': False,
            'observation': 'Transfert préparé pour Scénario 8 - Test 3'
        }
    },
    {
        'numero': 4,
        'nom': 'Transfert Article avec LPN (PDATesting-03)',
        'type': 'article',
        'config': {
            'cod_barre': '3700100000032',  # PDATesting-03
            'emplacement_source': 'EMP009',  # 50 unités avec LPN-20251212-00007
            'quantite': 40,
            'generer_nouveau_lpn': False,
            'observation': 'Transfert préparé pour Scénario 8 - Test 4'
        }
    },
    {
        'numero': 5,
        'nom': 'Transfert Article (PDATesting-02 EMP008)',
        'type': 'article',
        'config': {
            'cod_barre': '3700100000025',  # PDATesting-02
            'emplacement_source': 'EMP008',  # 180 unités sans LPN
            'quantite': 50,
            'generer_nouveau_lpn': False,
            'observation': 'Transfert préparé pour Scénario 8 - Test 5'
        }
    },
    {
        'numero': 6,
        'nom': 'Transfert LPN Complet (LPN-20251212-00004)',
        'type': 'lpn',
        'config': {
            'lpn': 'LPN-20251212-00004',  # Contient PDATesting-04 (190) + PDATesting-03 (733)
            'emplacement_source': 'EMP003',
            'observation': 'Transfert LPN préparé pour Scénario 8 - Test 6'
        }
    },
]

# ============================================================================
# FONCTIONS DE CRÉATION
# ============================================================================

def creer_transfert_article(config, numero):
    """Crée un transfert article en cours"""
    print(f"\n   [CRÉATION {numero}] {config.get('nom', 'Transfert article')}...")
    
    response = make_request('POST', '/mobile/transfert/article/', {
        'action': 'creer',
        'cod_barre': config['cod_barre'],
        'emplacement_source': config['emplacement_source'],
        'quantite': config['quantite'],
        'generer_nouveau_lpn': config.get('generer_nouveau_lpn', False),
        'observation': config.get('observation', f'Transfert préparé pour Scénario 8 - Test {numero}')
    })
    
    if response.status_code == 201:
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"      [OK] Transfert créé - ID: {transfert_id}")
        return transfert_id
    else:
        print(f"      [ERREUR] Échec création: {response.status_code}")
        if response.status_code == 400:
            try:
                error_data = response.json().get('error', {})
                print(f"         Message: {error_data.get('message', 'Erreur inconnue')}")
                print(f"         Code: {error_data.get('code', 'N/A')}")
            except:
                print(f"         Réponse: {response.text[:200]}")
        return None

def creer_transfert_lpn(config, numero):
    """Crée un transfert LPN en cours"""
    print(f"\n   [CRÉATION {numero}] {config.get('nom', 'Transfert LPN')}...")
    
    response = make_request('POST', '/mobile/transfert/lpn/', {
        'action': 'creer',
        'lpn': config['lpn'],
        'emplacement_source': config['emplacement_source'],
        'observation': config.get('observation', f'Transfert LPN préparé pour Scénario 8 - Test {numero}')
    })
    
    if response.status_code == 201:
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"      [OK] Transfert LPN créé - ID: {transfert_id}")
        return transfert_id
    else:
        print(f"      [ERREUR] Échec création: {response.status_code}")
        if response.status_code == 400:
            try:
                error_data = response.json().get('error', {})
                print(f"         Message: {error_data.get('message', 'Erreur inconnue')}")
                print(f"         Code: {error_data.get('code', 'N/A')}")
            except:
                print(f"         Réponse: {response.text[:200]}")
        return None

# ============================================================================
# EXÉCUTION PRINCIPALE
# ============================================================================

def main():
    """Fonction principale d'exécution"""
    print("=" * 70)
    print("PRÉPARATION DES TRANSFERTS POUR SCENARIO 8")
    print("=" * 70)
    print(f"Serveur: {BASE_URL}")
    print(f"Utilisateur: {USERNAME}")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialisation
    if not init_client():
        print("\n[ERREUR] Impossible d'initialiser le client API")
        return
    
    # Nettoyer les transferts existants
    nettoyer_transferts_existants()
    
    # Statistiques
    transferts_crees = []
    transferts_reussis = 0
    transferts_echoues = 0
    
    print("\n" + "=" * 70)
    print("CRÉATION DES TRANSFERTS EN COURS")
    print("=" * 70)
    
    # Créer chaque transfert
    for transfert_config in TRANSFERTS_A_CREER:
        try:
            numero = transfert_config['numero']
            type_transfert = transfert_config['type']
            
            if type_transfert == 'article':
                transfert_id = creer_transfert_article(transfert_config['config'], numero)
            elif type_transfert == 'lpn':
                transfert_id = creer_transfert_lpn(transfert_config['config'], numero)
            else:
                print(f"\n   [ERREUR {numero}] Type de transfert inconnu: {type_transfert}")
                transfert_id = None
            
            if transfert_id:
                transferts_crees.append({
                    'id': transfert_id,
                    'numero': numero,
                    'nom': transfert_config['nom'],
                    'type': type_transfert
                })
                transferts_reussis += 1
            else:
                transferts_echoues += 1
                
        except Exception as e:
            print(f"\n   [ERREUR] Exception lors de la création du transfert {transfert_config['numero']}: {str(e)}")
            traceback.print_exc()
            transferts_echoues += 1
    
    # Vérifier la liste des transferts créés
    print("\n" + "=" * 70)
    print("VÉRIFICATION DE LA LISTE DES TRANSFERTS")
    print("=" * 70)
    
    response = make_request('GET', '/mobile/transfert/List')
    
    if response.status_code == 200:
        data = response.json()
        count = data.get('count', 0)
        results = data.get('results', [])
        
        print(f"\n[OK] Liste des transferts en cours récupérée")
        print(f"   Nombre total de transferts en cours: {count}")
        print(f"   Nombre de résultats retournés: {len(results)}")
        
        if results:
            print(f"\n   Détails des transferts créés:")
            for transfert in results:
                print(f"   - ID: {transfert.get('id')}")
                print(f"     Type: {transfert.get('type')}")
                print(f"     Statut: {transfert.get('statut')}")
                print(f"     Emplacement source: {transfert.get('emplacement_source')}")
                if transfert.get('article'):
                    print(f"     Article: {transfert.get('article', {}).get('reference')}")
                if transfert.get('lpn'):
                    print(f"     LPN: {transfert.get('lpn')}")
                print()
    elif response.status_code == 204:
        print(f"\n[ATTENTION] Aucun transfert en cours trouvé")
    else:
        print(f"\n[ERREUR] Impossible de récupérer la liste: {response.status_code}")
    
    # Résumé final
    print("\n" + "=" * 70)
    print("RESUME FINAL")
    print("=" * 70)
    print(f"Total transferts à créer: {len(TRANSFERTS_A_CREER)}")
    print(f"✅ Créés avec succès: {transferts_reussis}")
    print(f"❌ Échoués: {transferts_echoues}")
    print("=" * 70)
    
    if transferts_reussis > 0:
        print(f"\n✅ {transferts_reussis} transfert(s) en cours créé(s) avec succès!")
        print(f"   Vous pouvez maintenant exécuter le Scénario 8 pour tester la liste:")
        print(f"   python tests_transfert_mobile\\test_scenario_8_liste_transferts.py")
    else:
        print(f"\n⚠️  Aucun transfert n'a pu être créé")
    
    # Afficher les IDs des transferts créés
    if transferts_crees:
        print(f"\n   IDs des transferts créés:")
        for t in transferts_crees:
            print(f"   - Transfert {t['numero']} ({t['type']}): ID {t['id']}")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[INFO] Script interrompu par l'utilisateur")
    except Exception as e:
        print("\n" + "=" * 70)
        print("ERREUR LORS DE L'EXECUTION")
        print("=" * 70)
        print(f"Erreur: {str(e)}")
        traceback.print_exc()

