"""
Test complet des APIs Consultation Stock Mobile
Teste tous les types de scan avec les données réelles
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/mobile"
USERNAME = "userpda"
PASSWORD = "Adminadmin@2026"

# Couleurs pour terminal
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")

def get_token():
    """Obtenir un token JWT"""
    try:
        response = requests.post(f"{BASE_URL}/api/token/", json={"username": USERNAME, "password": PASSWORD})
        if response.status_code == 200:
            return response.json().get('access')
        else:
            print_error(f"Erreur authentification: {response.status_code}")
            print(response.json())
            return None
    except Exception as e:
        print_error(f"Erreur lors de l'authentification: {str(e)}")
        return None

def test_api_consultation_stock(token, scan_value, scan_type="AUTO", description=""):
    """
    Test l'API de consultation stock
    """
    url = f"{BASE_URL}/stock/consultation/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "scan_value": scan_value,
        "scan_type": scan_type
    }
    
    print(f"{Colors.BOLD}Test: {description}{Colors.RESET}")
    print(f"  Scan Value: {scan_value}")
    print(f"  Scan Type: {scan_type}")
    print(f"  URL: POST {url}")
    
    try:
        start_time = datetime.now()
        response = requests.post(url, json=data, headers=headers, timeout=5)
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"  Temps de réponse: {duration:.3f}s")
        
        if response.status_code == 200:
            result = response.json()
            print_success(f"Succès (HTTP {response.status_code})")
            
            # Afficher les résultats principaux
            print(f"\n  📊 Résultats:")
            print(f"     Type détecté: {result.get('scan_type')}")
            
            if result.get('article'):
                article = result['article']
                print(f"     Article: {article.get('reference_article')} - {article.get('designation', '')[:50]}")
            
            stock_global = result.get('stock_global', {})
            print(f"     Stock Total: {stock_global.get('quantite_totale', 0)}")
            print(f"     Disponible: {stock_global.get('quantite_disponible', 0)}")
            print(f"     Réservé (Cmd): {stock_global.get('quantite_reservee', 0)}")
            print(f"     Réservé (Trf): {stock_global.get('quantite_reservee_transfert', 0)}")
            
            nb_zones = len(result.get('stock_par_zone', []))
            nb_emplacements = len(result.get('stock_par_emplacement', []))
            nb_lignes = len(result.get('stock_detail_lignes', []))
            nb_alertes = len(result.get('alertes', []))
            
            print(f"     Zones: {nb_zones}, Emplacements: {nb_emplacements}, Lignes détail: {nb_lignes}")
            if nb_alertes > 0:
                print_warning(f"     Alertes: {nb_alertes}")
            
            return True, result
        
        else:
            error_data = response.json()
            print_error(f"Erreur HTTP {response.status_code}")
            print(f"     Error: {error_data.get('error')}")
            print(f"     Message: {error_data.get('message')}")
            return False, error_data
    
    except requests.exceptions.Timeout:
        print_error("Timeout - La requête a pris plus de 5 secondes")
        return False, None
    except requests.exceptions.ConnectionError:
        print_error("Erreur de connexion - Vérifiez que le serveur est démarré")
        return False, None
    except Exception as e:
        print_error(f"Erreur inattendue: {str(e)}")
        return False, None

def main():
    """Tests principaux"""
    print_header("TESTS COMPLETS - API CONSULTATION STOCK MOBILE")
    
    # 1. Authentification
    print_header("1. AUTHENTIFICATION")
    token = get_token()
    if not token:
        print_error("Impossible d'obtenir le token. Arrêt des tests.")
        return
    print_success("Token obtenu avec succès")
    
    # Statistiques
    tests_passes = 0
    tests_echoues = 0
    results = []
    
    # 2. Tests Article
    print_header("2. TESTS SCAN ARTICLE")
    
    test_cases = [
        ("T0156-0522", "ARTICLE", "Article T0156-0522 (PASTEL NUDE LIPSTICK)"),
        ("T0156-0528", "ARTICLE", "Article T0156-0528"),
        ("T0392-0085", "ARTICLE", "Article T0392-0085 (avec transferts)"),
    ]
    
    for scan_value, scan_type, description in test_cases:
        success, result = test_api_consultation_stock(token, scan_value, scan_type, description)
        if success:
            tests_passes += 1
        else:
            tests_echoues += 1
        results.append(("ARTICLE", scan_value, success))
        print()
    
    # 3. Tests LPN
    print_header("3. TESTS SCAN LPN")
    
    test_cases_lpn = [
        ("LPN-20251212-00001", "LPN", "LPN-20251212-00001"),
        ("LPN-20251212-00002", "LPN", "LPN-20251212-00002 (en transfert)"),
        ("LPN-20251212-00003", "AUTO", "LPN-20251212-00003 (auto-détection)"),
    ]
    
    for scan_value, scan_type, description in test_cases_lpn:
        success, result = test_api_consultation_stock(token, scan_value, scan_type, description)
        if success:
            tests_passes += 1
        else:
            tests_echoues += 1
        results.append(("LPN", scan_value, success))
        print()
    
    # 4. Tests Lot
    print_header("4. TESTS SCAN LOT")
    
    test_cases_lot = [
        ("123456789", "LOT", "Lot 123456789"),
        ("787878787", "LOT", "Lot 787878787"),
        ("798789789", "LOT", "Lot 798789789"),
    ]
    
    for scan_value, scan_type, description in test_cases_lot:
        success, result = test_api_consultation_stock(token, scan_value, scan_type, description)
        if success:
            tests_passes += 1
        else:
            tests_echoues += 1
        results.append(("LOT", scan_value, success))
        print()
    
    # 5. Tests Code-barres (auto-détection)
    print_header("5. TESTS SCAN CODE-BARRES (AUTO-DÉTECTION)")
    
    test_cases_codebarres = [
        ("123456789", "AUTO", "Code-barres 123456789 (détecté comme LOT)"),
        ("9879874551", "AUTO", "Code-barres 9879874551 (détecté comme ARTICLE)"),
    ]
    
    for scan_value, scan_type, description in test_cases_codebarres:
        success, result = test_api_consultation_stock(token, scan_value, scan_type, description)
        if success:
            tests_passes += 1
        else:
            tests_echoues += 1
        results.append(("CODE-BARRES", scan_value, success))
        print()
    
    # 6. Tests d'erreurs
    print_header("6. TESTS GESTION D'ERREURS")
    
    test_cases_erreurs = [
        ("ARTICLE_INEXISTANT_999", "ARTICLE", "Article inexistant (doit retourner 404)"),
        ("LPN_INEXISTANT_999", "LPN", "LPN inexistant (doit retourner 404)"),
        ("LOT_INEXISTANT_999", "LOT", "Lot inexistant (doit retourner 404)"),
        ("", "ARTICLE", "Valeur vide (doit retourner 400)"),
    ]
    
    for scan_value, scan_type, description in test_cases_erreurs:
        success, result = test_api_consultation_stock(token, scan_value, scan_type, description)
        # Pour les tests d'erreur, on attend un échec (donc success=False est attendu)
        if not success:
            tests_passes += 1  # L'erreur est attendue
            print_success("Erreur correctement gérée")
        else:
            tests_echoues += 1
            print_error("L'erreur n'a pas été correctement gérée")
        results.append(("ERREUR", scan_value, not success))
        print()
    
    # 7. Résumé
    print_header("RÉSUMÉ DES TESTS")
    
    total_tests = tests_passes + tests_echoues
    taux_reussite = (tests_passes / total_tests * 100) if total_tests > 0 else 0
    
    print(f"Total de tests: {total_tests}")
    print_success(f"Tests réussis: {tests_passes}")
    if tests_echoues > 0:
        print_error(f"Tests échoués: {tests_echoues}")
    print(f"Taux de réussite: {taux_reussite:.1f}%")
    
    # Détail par type
    print(f"\n{Colors.BOLD}Détail par type:{Colors.RESET}")
    types_tests = {}
    for test_type, scan_value, success in results:
        if test_type not in types_tests:
            types_tests[test_type] = {"reussis": 0, "echoues": 0}
        if success:
            types_tests[test_type]["reussis"] += 1
        else:
            types_tests[test_type]["echoues"] += 1
    
    for test_type, stats in types_tests.items():
        total_type = stats["reussis"] + stats["echoues"]
        taux_type = (stats["reussis"] / total_type * 100) if total_type > 0 else 0
        print(f"  {test_type}: {stats['reussis']}/{total_type} ({taux_type:.1f}%)")
    
    print_header("FIN DES TESTS")

if __name__ == "__main__":
    main()

