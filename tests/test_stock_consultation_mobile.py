"""
Script de test pour l'API Consultation Stock Mobile
Teste les différents types de scan : Article, LPN, Lot
"""

import requests
import json

# Configuration
BASE_URL = "http://localhost:8000/mobile"
USERNAME = "userpda"
PASSWORD = "Adminadmin@2026"

def get_token():
    """Obtenir un token JWT"""
    url = f"{BASE_URL}/api/token/"
    data = {"username": USERNAME, "password": PASSWORD}
    
    response = requests.post(url, json=data)
    if response.status_code == 200:
        tokens = response.json()
        return tokens.get('access')
    else:
        print(f"❌ Erreur authentification: {response.status_code}")
        print(response.json())
        return None

def test_consultation_stock(token, scan_value, scan_type="AUTO", description=""):
    """
    Test consultation stock
    
    Args:
        token: JWT token
        scan_value: Valeur à scanner (article, LPN, lot)
        scan_type: Type de scan (AUTO, ARTICLE, LPN, LOT)
        description: Description du test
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
    
    print(f"\n{'='*60}")
    print(f"TEST: {description}")
    print(f"Scan Value: {scan_value}")
    print(f"Scan Type: {scan_type}")
    print(f"{'='*60}")
    
    response = requests.post(url, json=data, headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print("✅ Succès")
        print(f"\n📊 Résultats:")
        print(f"   Type scan détecté: {result.get('scan_type')}")
        
        if result.get('article'):
            article = result['article']
            print(f"\n📦 Article:")
            print(f"   Référence: {article.get('reference_article')}")
            print(f"   Désignation: {article.get('designation')}")
            print(f"   Code-barres: {article.get('cod_barre')}")
        
        if result.get('stock_global'):
            stock = result['stock_global']
            print(f"\n📊 Stock Global:")
            print(f"   Total: {stock.get('quantite_totale')}")
            print(f"   Disponible: {stock.get('quantite_disponible')}")
            print(f"   Réservé (Cmd): {stock.get('quantite_reservee')}")
            print(f"   Réservé (Trf): {stock.get('quantite_reservee_transfert')}")
            print(f"   Bloqué: {stock.get('quantite_bloquee')}")
            print(f"   ATP: {stock.get('quantite_atp')}")
        
        if result.get('stock_par_zone'):
            print(f"\n📍 Stock par Zone ({len(result['stock_par_zone'])} zone(s)):")
            for zone in result['stock_par_zone'][:3]:  # Afficher max 3 zones
                zone_info = zone.get('zone', {})
                print(f"   • {zone_info.get('code')} ({zone_info.get('nom')}):")
                print(f"     Total: {zone.get('quantite_totale')}, Disponible: {zone.get('quantite_disponible')}")
        
        if result.get('stock_par_emplacement'):
            print(f"\n📍 Stock par Emplacement ({len(result['stock_par_emplacement'])} emplacement(s)):")
            for emp in result['stock_par_emplacement']:  # Afficher tous les emplacements
                emp_info = emp.get('emplacement', {})
                zone_info = emp.get('zone', {})
                print(f"   • {emp_info.get('reference')} (Zone: {zone_info.get('code')}, Statut: {emp_info.get('statut')}):")
                print(f"     Total: {emp.get('quantite_totale')}, Disponible: {emp.get('quantite_disponible')}, Réservé (Cmd): {emp.get('quantite_reservee')}, Réservé (Trf): {emp.get('quantite_reservee_transfert')}")
                if emp.get('lpn_list'):
                    print(f"     LPN: {', '.join(emp['lpn_list'])}")
                if emp.get('lot_list'):
                    print(f"     Lot: {', '.join(emp['lot_list'])}")
                if emp.get('dlc_list'):
                    print(f"     DLC: {', '.join(emp['dlc_list'][:3])}")  # Max 3 DLC
        
        if result.get('alertes'):
            print(f"\n⚠️  Alertes ({len(result['alertes'])}):")
            for alerte in result['alertes']:
                print(f"   • [{alerte.get('severite')}] {alerte.get('message')}")
        else:
            print(f"\n✅ Aucune alerte")
        
        return True
    else:
        error_data = response.json()
        print(f"❌ Erreur {response.status_code}")
        print(f"   Error: {error_data.get('error')}")
        print(f"   Message: {error_data.get('message')}")
        return False

def main():
    """Tests principaux"""
    print("="*60)
    print("TESTS - MODULE CONSULTATION STOCK MOBILE")
    print("="*60)
    
    # 1. Authentification
    print("\n1. Authentification...")
    token = get_token()
    if not token:
        print("❌ Impossible d'obtenir le token")
        return
    print("✅ Token obtenu")
    
    # 2. Test avec scan AUTO (détection automatique) - Article T0156-0522
    print("\n" + "="*60)
    print("2. TESTS AVEC AUTO-DÉTECTION - Article T0156-0522")
    print("="*60)
    
    test_consultation_stock(
        token, 
        "T0156-0522",
        "AUTO",
        "Scan AUTO - Article T0156-0522 (PASTEL NUDE LIPSTICK)"
    )
    
    # 3. Test avec scan ARTICLE explicite - T0156-0522
    print("\n" + "="*60)
    print("3. TESTS AVEC TYPE ARTICLE - T0156-0522")
    print("="*60)
    
    test_consultation_stock(
        token,
        "T0156-0522",
        "ARTICLE",
        "Scan ARTICLE explicite - T0156-0522"
    )
    
    # 4. Test avec scan CODE-BARRES - 123456789
    print("\n" + "="*60)
    print("4. TESTS AVEC CODE-BARRES - 123456789")
    print("="*60)
    
    test_consultation_stock(
        token,
        "123456789",
        "AUTO",
        "Scan CODE-BARRES - 123456789 (T0156-0522)"
    )
    
    # 5. Test avec scan LOT - 787878787
    print("\n" + "="*60)
    print("5. TESTS AVEC TYPE LOT - 787878787")
    print("="*60)
    
    test_consultation_stock(
        token,
        "787878787",
        "LOT",
        "Scan LOT - 787878787 (T0156-0522)"
    )
    
    # 6. Test avec autre article - T0156-0528
    print("\n" + "="*60)
    print("6. TESTS AVEC AUTRE ARTICLE - T0156-0528")
    print("="*60)
    
    test_consultation_stock(
        token,
        "T0156-0528",
        "ARTICLE",
        "Scan ARTICLE - T0156-0528"
    )
    
    # 7. Test avec article avec transferts - T0392-0085
    print("\n" + "="*60)
    print("7. TESTS AVEC ARTICLE EN TRANSFERT - T0392-0085")
    print("="*60)
    
    test_consultation_stock(
        token,
        "T0392-0085",
        "ARTICLE",
        "Scan ARTICLE - T0392-0085 (avec transferts)"
    )
    
    # 8. Test avec scan LPN - LPN-20251212-00001
    print("\n" + "="*60)
    print("8. TESTS AVEC TYPE LPN - LPN-20251212-00001")
    print("="*60)
    
    test_consultation_stock(
        token,
        "LPN-20251212-00001",
        "LPN",
        "Scan LPN - LPN-20251212-00001"
    )
    
    # 9. Test avec scan LPN - LPN-20251212-00002 (en transfert)
    print("\n" + "="*60)
    print("9. TESTS AVEC TYPE LPN - LPN-20251212-00002 (en transfert)")
    print("="*60)
    
    test_consultation_stock(
        token,
        "LPN-20251212-00002",
        "LPN",
        "Scan LPN - LPN-20251212-00002 (en transfert)"
    )
    
    # 10. Test avec scan LPN AUTO (détection automatique)
    print("\n" + "="*60)
    print("10. TESTS AVEC SCAN LPN AUTO - LPN-20251212-00003")
    print("="*60)
    
    test_consultation_stock(
        token,
        "LPN-20251212-00003",
        "AUTO",
        "Scan LPN AUTO - LPN-20251212-00003 (détection automatique)"
    )
    
    # 11. Test avec valeur inexistante
    print("\n" + "="*60)
    print("11. TESTS ERREURS")
    print("="*60)
    
    test_consultation_stock(
        token,
        "ARTICLE_INEXISTANT_999",
        "ARTICLE",
        "Test Article inexistant (doit retourner erreur)"
    )
    
    print("\n" + "="*60)
    print("FIN DES TESTS")
    print("="*60)

if __name__ == "__main__":
    main()

