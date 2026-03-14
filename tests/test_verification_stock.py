"""Test de vérification avec les données réelles"""
import requests
import json

BASE_URL = "http://localhost:8000/mobile"
USERNAME = "userpda"
PASSWORD = "Adminadmin@2026"

# Authentification
token = requests.post(f"{BASE_URL}/api/token/", json={"username": USERNAME, "password": PASSWORD}).json().get('access')

# Test T0156-0522
print("="*80)
print("TEST ARTICLE T0156-0522")
print("="*80)
result = requests.post(
    f"{BASE_URL}/stock/consultation/",
    json={"scan_value": "T0156-0522", "scan_type": "ARTICLE"},
    headers={"Authorization": f"Bearer {token}"}
).json()

print(f"\nArticle: {result.get('article', {}).get('reference_article')}")
print(f"Désignation: {result.get('article', {}).get('designation')}")

stock_global = result.get('stock_global', {})
print(f"\n📊 STOCK GLOBAL:")
print(f"  Total: {stock_global.get('quantite_totale')}")
print(f"  Disponible: {stock_global.get('quantite_disponible')}")
print(f"  Réservé (Cmd): {stock_global.get('quantite_reservee')}")
print(f"  Réservé (Trf): {stock_global.get('quantite_reservee_transfert')}")
print(f"  Bloqué: {stock_global.get('quantite_bloquee')}")
print(f"  ATP: {stock_global.get('quantite_atp')}")

print(f"\n📍 DÉTAIL PAR EMPLACEMENT ({len(result.get('stock_par_emplacement', []))} emplacement(s)):")
print("-" * 80)
print(f"{'Emplacement':<20} {'Total':<10} {'Dispo':<10} {'Réservé Cmd':<15} {'Réservé Trf':<15} {'LPN':<25} {'Lot':<15}")
print("-" * 80)

for emp in result.get('stock_par_emplacement', []):
    emp_ref = emp.get('emplacement', {}).get('reference', 'N/A')
    total = emp.get('quantite_totale', 0)
    dispo = emp.get('quantite_disponible', 0)
    reserve_cmd = emp.get('quantite_reservee', 0)
    reserve_trf = emp.get('quantite_reservee_transfert', 0)
    lpn = ', '.join(emp.get('lpn_list', [])) or '-'
    lot = ', '.join(emp.get('lot_list', [])) or '-'
    
    print(f"{emp_ref:<20} {total:<10} {dispo:<10} {reserve_cmd:<15} {reserve_trf:<15} {lpn:<25} {lot:<15}")

# Détail ligne par ligne (format état stock)
if result.get('stock_detail_lignes'):
    print(f"\n📋 DÉTAIL LIGNE PAR LIGNE ({len(result.get('stock_detail_lignes', []))} ligne(s)):")
    print("-" * 120)
    print(f"{'Article':<15} {'Lot':<12} {'DLC':<12} {'Emplacement':<20} {'Dispo':<8} {'Réservé Cmd':<12} {'Réservé Trf':<12} {'Total':<8} {'LPN':<25}")
    print("-" * 120)
    
    for ligne in result.get('stock_detail_lignes', []):
        article = ligne.get('reference_article', 'N/A')[:14]
        lot = (ligne.get('n_lot') or '-')[:11]
        dlc = (ligne.get('dlc') or '-')[:11] if ligne.get('dlc') else '-'
        emp = (ligne.get('emplacement') or 'N/A')[:19]
        dispo = ligne.get('quantite_disponible', 0)
        reserve_cmd = ligne.get('quantite_reservee', 0)
        reserve_trf = ligne.get('quantite_reservee_transfert', 0)
        total = ligne.get('quantite_totale', 0)
        lpn = (ligne.get('lpn') or '-')[:24]
        
        print(f"{article:<15} {lot:<12} {dlc:<12} {emp:<20} {dispo:<8} {reserve_cmd:<12} {reserve_trf:<12} {total:<8} {lpn:<25}")

# Comparaison avec données attendues
print("\n" + "="*80)
print("COMPARAISON AVEC DONNÉES ATTENDUES:")
print("="*80)
print("Attendu selon votre exemple:")
print("  D-03-03-04: 200 (lot 123456789)")
print("  D-05-03-04: 450 (lot 1234567899, LPN-20251212-00001)")
print("  D-05-03-04: 300 (lot 787878787)")
print("  D-05-03-04: 50 (lot 787878787, LPN-20251212-00002)")
print(f"  TOTAL ATTENDU: 200 + 450 + 300 + 50 = 1000")
print(f"  TOTAL OBTENU: {stock_global.get('quantite_totale')}")

