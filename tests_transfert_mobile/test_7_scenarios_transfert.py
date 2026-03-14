# -*- coding: utf-8 -*-
"""
Script de test complet pour exécuter 7 scénarios de transfert mobile
Agit comme un mobile et communique avec le serveur backend

Usage: python test_7_scenarios_transfert.py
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

def executer_scenario(numero, nom, config, description):
    """Exécute un scénario de test de transfert article"""
    print("\n" + "=" * 70)
    print(f"SCENARIO {numero} : {nom}")
    print("=" * 70)
    print(f"Description: {description}")
    print(f"Configuration: {config}")
    
    try:
        article_codebarre = config.get('article_codebarre')
        emplacement_source = config.get('emplacement_source')
        emplacement_dest = config.get('emplacement_dest')
        quantite = config.get('quantite')
        
        # ÉTAPE 1 : GET - Récupérer détails article
        print(f"\n   [ETAPE 1] Consultation de l'article...")
        response = make_request('GET', '/mobile/transfert/article/', 
                              params={'cod_barre': article_codebarre})
        
        if response.status_code != 200:
            print(f"   [ERREUR] GET article échoué: {response.status_code}")
            if response.status_code == 404:
                print(f"      Article {article_codebarre} non trouvé")
            else:
                print(f"      Réponse: {response.text[:200]}")
            return False
        
        data = response.json()
        print(f"   [OK] Article trouvé: {data.get('article', {}).get('reference', 'N/A')}")
        
        # ÉTAPE 2 : POST - Créer le transfert
        print(f"\n   [ETAPE 2] Création du transfert...")
        response = make_request('POST', '/mobile/transfert/article/', {
            'action': 'creer',
            'cod_barre': article_codebarre,
            'emplacement_source': emplacement_source,
            'quantite': quantite,
            'generer_nouveau_lpn': config.get('generer_nouveau_lpn', False),
            'observation': f'Test automatique - Scénario {numero}'
        })
        
        if response.status_code != 201:
            print(f"   [ERREUR] Échec création transfert: {response.status_code}")
            if response.status_code == 400:
                try:
                    error_data = response.json().get('error', {})
                    print(f"      Code: {error_data.get('code', 'N/A')}")
                    print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
                except:
                    print(f"      Réponse: {response.text[:200]}")
            return False
        
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"   [OK] Transfert créé - ID: {transfert_id}")
        print(f"      Statut: {transfert_data.get('transfert', {}).get('statut_transfert', 'N/A')}")
        
        # ÉTAPE 3 : POST - Finaliser le transfert
        print(f"\n   [ETAPE 3] Finalisation du transfert...")
        response = make_request('POST', '/mobile/transfert/article/', {
            'action': 'finaliser',
            'transfert_id': transfert_id,
            'emplacement_dest': emplacement_dest,
            'generer_nouveau_lpn': config.get('generer_nouveau_lpn', False)
        })
        
        if response.status_code != 200:
            print(f"   [ERREUR] Échec finalisation transfert: {response.status_code}")
            if response.status_code == 400:
                try:
                    error_data = response.json().get('error', {})
                    print(f"      Code: {error_data.get('code', 'N/A')}")
                    print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
                except:
                    print(f"      Réponse: {response.text[:200]}")
            return False
        
        final_data = response.json()
        print(f"   [OK] Transfert finalisé avec succès")
        print(f"      Statut final: {final_data.get('transfert', {}).get('statut_transfert', 'N/A')}")
        
        print(f"\n   ✅ SCENARIO {numero} REUSSI")
        return True
        
    except Exception as e:
        print(f"   [ERREUR] Exception lors de l'exécution: {str(e)}")
        traceback.print_exc()
        return False

def executer_scenario_erreur(numero, nom, config, description):
    """Exécute un scénario de test d'erreur (doit échouer)"""
    print("\n" + "=" * 70)
    print(f"SCENARIO {numero} : {nom} (TEST D'ERREUR)")
    print("=" * 70)
    print(f"Description: {description}")
    print(f"Configuration: {config}")
    
    try:
        article_codebarre = config.get('article_codebarre')
        emplacement_source = config.get('emplacement_source')
        quantite = config.get('quantite')
        
        # Tenter de créer le transfert (doit échouer)
        print(f"\n   [ETAPE] Tentative de création transfert (doit échouer)...")
        response = make_request('POST', '/mobile/transfert/article/', {
            'action': 'creer',
            'cod_barre': article_codebarre,
            'emplacement_source': emplacement_source,
            'quantite': quantite
        })
        
        if response.status_code == 400:
            error_data = response.json().get('error', {})
            error_code = error_data.get('code')
            expected_code = config.get('expected_error_code')
            
            if error_code == expected_code:
                print(f"   [OK] Erreur attendue reçue: {error_code}")
                print(f"      Message: {error_data.get('message', 'N/A')}")
                print(f"\n   ✅ SCENARIO {numero} REUSSI (erreur correcte)")
                return True
            else:
                print(f"   [ERREUR] Code d'erreur incorrect")
                print(f"      Attendu: {expected_code}")
                print(f"      Obtenu: {error_code}")
                return False
        else:
            print(f"   [ERREUR] Le scénario devrait échouer mais a réussi (status: {response.status_code})")
            return False
            
    except Exception as e:
        print(f"   [ERREUR] Exception lors de l'exécution: {str(e)}")
        traceback.print_exc()
        return False

def executer_scenario_lpn(numero, nom, config, description):
    """Exécute un scénario de test de transfert LPN complet"""
    print("\n" + "=" * 70)
    print(f"SCENARIO {numero} : {nom} (TRANSFERT LPN)")
    print("=" * 70)
    print(f"Description: {description}")
    print(f"Configuration: {config}")
    
    try:
        lpn = config.get('lpn')
        emplacement_source = config.get('emplacement_source')
        emplacement_dest = config.get('emplacement_dest')
        
        # ÉTAPE 1 : GET - Détails LPN
        print(f"\n   [ETAPE 1] Consultation du LPN...")
        response = make_request('GET', '/mobile/transfert/lpn/', params={'lpn': lpn})
        
        if response.status_code != 200:
            print(f"   [ERREUR] GET LPN échoué: {response.status_code}")
            print(f"      Réponse: {response.text[:200]}")
            return False
        
        print(f"   [OK] Détails LPN récupérés")
        lpn_data = response.json()
        articles_count = len(lpn_data.get('articles', []))
        print(f"      Nombre d'articles dans le LPN: {articles_count}")
        
        # ÉTAPE 2 : POST - Créer transfert LPN
        print(f"\n   [ETAPE 2] Création du transfert LPN...")
        response = make_request('POST', '/mobile/transfert/lpn/', {
            'action': 'creer',
            'lpn': lpn,
            'emplacement_source': emplacement_source
        })
        
        if response.status_code != 201:
            print(f"   [ERREUR] Création transfert LPN échouée: {response.status_code}")
            if response.status_code == 400:
                try:
                    error_data = response.json().get('error', {})
                    print(f"      Code: {error_data.get('code', 'N/A')}")
                    print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
                except:
                    print(f"      Réponse: {response.text[:200]}")
            return False
        
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"   [OK] Transfert LPN créé - ID: {transfert_id}")
        
        # ÉTAPE 3 : POST - Finaliser transfert LPN
        print(f"\n   [ETAPE 3] Finalisation du transfert LPN...")
        response = make_request('POST', '/mobile/transfert/lpn/', {
            'action': 'finaliser',
            'transfert_id': transfert_id,
            'emplacement_dest': emplacement_dest
        })
        
        if response.status_code != 200:
            print(f"   [ERREUR] Finalisation transfert LPN échouée: {response.status_code}")
            if response.status_code == 400:
                try:
                    error_data = response.json().get('error', {})
                    print(f"      Code: {error_data.get('code', 'N/A')}")
                    print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
                except:
                    print(f"      Réponse: {response.text[:200]}")
            return False
        
        print(f"   [OK] Transfert LPN finalisé avec succès")
        print(f"\n   ✅ SCENARIO {numero} REUSSI")
        return True
            
    except Exception as e:
        print(f"   [ERREUR] Exception lors de l'exécution: {str(e)}")
        traceback.print_exc()
        return False

def executer_scenario_annulation(numero, nom, config, description):
    """Exécute un scénario de test d'annulation"""
    print("\n" + "=" * 70)
    print(f"SCENARIO {numero} : {nom} (TEST D'ANNULATION)")
    print("=" * 70)
    print(f"Description: {description}")
    print(f"Configuration: {config}")
    
    try:
        article_codebarre = config.get('article_codebarre')
        emplacement_source = config.get('emplacement_source')
        quantite = config.get('quantite')
        
        # ÉTAPE 1 : Créer le transfert
        print(f"\n   [ETAPE 1] Création du transfert...")
        response = make_request('POST', '/mobile/transfert/article/', {
            'action': 'creer',
            'cod_barre': article_codebarre,
            'emplacement_source': emplacement_source,
            'quantite': quantite,
            'observation': f'Test automatique - Scénario {numero} (annulation)'
        })
        
        if response.status_code != 201:
            print(f"   [ERREUR] Échec création transfert: {response.status_code}")
            if response.status_code == 400:
                try:
                    error_data = response.json().get('error', {})
                    print(f"      Message: {error_data.get('message', 'Erreur inconnue')}")
                except:
                    print(f"      Réponse: {response.text[:200]}")
            return False
        
        transfert_data = response.json()
        transfert_id = transfert_data.get('transfert', {}).get('id')
        print(f"   [OK] Transfert créé - ID: {transfert_id}")
        
        # ÉTAPE 2 : Annuler le transfert
        print(f"\n   [ETAPE 2] Annulation du transfert...")
        response = make_request('POST', f'/mobile/transfert/annuler-mobile/{transfert_id}/')
        
        if response.status_code != 200:
            print(f"   [ERREUR] Échec annulation transfert: {response.status_code}")
            print(f"      Réponse: {response.text[:200]}")
            return False
        
        print(f"   [OK] Transfert annulé avec succès")
        print(f"\n   ✅ SCENARIO {numero} REUSSI")
        return True
        
    except Exception as e:
        print(f"   [ERREUR] Exception lors de l'exécution: {str(e)}")
        traceback.print_exc()
        return False

# ============================================================================
# DÉFINITION DES 7 SCÉNARIOS
# ============================================================================

SCENARIOS = [
    {
        'numero': 1,
        'nom': 'Transfert Article Simple (PDATesting-04 avec LPN)',
        'type': 'normal',
        'config': {
            'article_codebarre': '3700100000049',  # PDATesting-04
            'emplacement_source': 'EMP010',        # 800 unités avec LPN-20251212-00003
            'emplacement_dest': 'EMP003',          # Emplacement destination
            'quantite': 100,                       # Transférer 100 unités (transfert partiel)
            'generer_nouveau_lpn': False           # Conserver le LPN existant
        },
        'description': 'Transfert de 100 unités de PDATesting-04 (avec LPN-20251212-00003) de EMP010 vers EMP003'
    },
    {
        'numero': 2,
        'nom': 'Transfert Article avec LPN (PDATesting-02)',
        'type': 'normal',
        'config': {
            'article_codebarre': '3700100000025',  # PDATesting-02
            'emplacement_source': 'EMP006',        # 600 unités avec LPN-20251212-00005
            'emplacement_dest': 'EMP005',          # Emplacement destination (100 unités avec LPN-20251212-00006)
            'quantite': 200,                       # Transférer 200 unités (transfert partiel)
            'generer_nouveau_lpn': False           # Conserver le LPN existant
        },
        'description': 'Transfert de 200 unités de PDATesting-02 (avec LPN-20251212-00005) de EMP006 vers EMP005'
    },
    {
        'numero': 3,
        'nom': 'Transfert LPN Complet (LPN-20251212-00004)',
        'type': 'lpn',
        'config': {
            'lpn': 'LPN-20251212-00004',           # LPN contenant PDATesting-04 (190 unités) + PDATesting-03 (733 unités)
            'emplacement_source': 'EMP010',        # Stock actuel : LPN-20251212-00004 à EMP010
            'emplacement_dest': 'EMP003'           # Emplacement destination
        },
        'description': 'Transfert complet du LPN-20251212-00004 (PDATesting-04: 190 unités + PDATesting-03: 733 unités) de EMP010 vers EMP003'
    },
    {
        'numero': 4,
        'nom': 'Transfert Article avec LPN (PDATesting-03)',
        'type': 'normal',
        'config': {
            'article_codebarre': '3700100000032',  # PDATesting-03
            'emplacement_source': 'EMP007',        # 50 unités avec LPN-20251212-00007
            'emplacement_dest': 'EMP009',           # Emplacement destination (100 unités sans LPN)
            'quantite': 50,                        # Transférer 50 unités (transfert complet du stock avec LPN)
            'generer_nouveau_lpn': False           # Conserver le LPN existant
        },
        'description': 'Transfert de 50 unités de PDATesting-03 (avec LPN-20251212-00007) de EMP007 vers EMP009'
    },
    {
        'numero': 5,
        'nom': 'Transfert Article sans LPN (PDATesting-01)',
        'type': 'normal',
        'config': {
            'article_codebarre': '3700100000018',  # PDATesting-01
            'emplacement_source': 'I-06-P1-09',    # Stock actuel : 100 unités sans LPN
            'emplacement_dest': 'I-06-P1-08',      # Emplacement destination (50 unités sans LPN)
            'quantite': 50,                        # Transférer 50 unités
            'generer_nouveau_lpn': False           # Pas de LPN
        },
        'description': 'Transfert de 50 unités de PDATesting-01 (sans LPN) de I-06-P1-09 vers I-06-P1-08'
    },
    {
        'numero': 6,
        'nom': 'Test d\'Erreur - Stock Insuffisant (PDATesting-01)',
        'type': 'erreur',
        'config': {
            'article_codebarre': '3700100000018',  # PDATesting-01
            'emplacement_source': 'I-06-P1-11',    # Stock actuel : 10 unités disponibles sans LPN
            'quantite': 50,                        # Plus que les 10 disponibles
            'expected_error_code': 'STOCK_INSUFFISANT'
        },
        'description': 'Tentative de transfert de 50 unités de PDATesting-01 alors que seulement 10 sont disponibles à I-06-P1-11'
    },
    {
        'numero': 7,
        'nom': 'Test d\'Annulation (PDATesting-02)',
        'type': 'annulation',
        'config': {
            'article_codebarre': '3700100000025',  # PDATesting-02
            'emplacement_source': 'EMP008',         # Stock actuel : 180 unités sans LPN
            'quantite': 50                         # Transférer puis annuler 50 unités
        },
        'description': 'Création puis annulation d\'un transfert de 50 unités de PDATesting-02 (sans LPN) de EMP008'
    },
]

# ============================================================================
# EXÉCUTION PRINCIPALE
# ============================================================================

def main():
    """Fonction principale d'exécution"""
    print("=" * 70)
    print("TEST COMPLET - 7 SCENARIOS TRANSFERT MOBILE")
    print("=" * 70)
    print(f"Serveur: {BASE_URL}")
    print(f"Utilisateur: {USERNAME}")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialisation
    if not init_client():
        print("\n[ERREUR] Impossible d'initialiser le client API")
        return
    
    # Statistiques
    total_scenarios = len(SCENARIOS)
    scenarios_reussis = 0
    scenarios_echoues = 0
    
    # Exécuter chaque scénario
    for scenario in SCENARIOS:
        try:
            if scenario['type'] == 'normal':
                resultat = executer_scenario(
                    scenario['numero'],
                    scenario['nom'],
                    scenario['config'],
                    scenario['description']
                )
            elif scenario['type'] == 'erreur':
                resultat = executer_scenario_erreur(
                    scenario['numero'],
                    scenario['nom'],
                    scenario['config'],
                    scenario['description']
                )
            elif scenario['type'] == 'annulation':
                resultat = executer_scenario_annulation(
                    scenario['numero'],
                    scenario['nom'],
                    scenario['config'],
                    scenario['description']
                )
            elif scenario['type'] == 'lpn':
                resultat = executer_scenario_lpn(
                    scenario['numero'],
                    scenario['nom'],
                    scenario['config'],
                    scenario['description']
                )
            else:
                print(f"\n[SCENARIO {scenario['numero']}] Type inconnu: {scenario['type']}")
                resultat = False
            
            if resultat:
                scenarios_reussis += 1
            else:
                scenarios_echoues += 1
                
        except Exception as e:
            print(f"\n[ERREUR] Scénario {scenario['numero']} a levé une exception: {str(e)}")
            scenarios_echoues += 1
    
    # Résumé final
    print("\n" + "=" * 70)
    print("RESUME FINAL")
    print("=" * 70)
    print(f"Total scénarios: {total_scenarios}")
    print(f"✅ Réussis: {scenarios_reussis}")
    print(f"❌ Échoués: {scenarios_echoues}")
    print(f"Taux de réussite: {(scenarios_reussis/total_scenarios*100):.1f}%")
    print("=" * 70)
    
    if scenarios_echoues == 0:
        print("\n🎉 TOUS LES SCENARIOS ONT REUSSI!")
    else:
        print(f"\n⚠️  {scenarios_echoues} scénario(s) ont échoué")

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

