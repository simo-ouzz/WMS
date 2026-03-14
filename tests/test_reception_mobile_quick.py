"""
Script de test rapide pour les APIs du module Réception Mobile
Version simplifiée pour des tests rapides
Utilise les articles réels du stock SANTOY
"""

import requests
from articles_test_reception import (
    ARTICLES_TEST, 
    get_article_by_reference,
    get_articles_with_lot
)

# Configuration (identique aux tests numéro de série)
BASE_URL = "http://localhost:8000/mobile"
USERNAME = "userpda"
PASSWORD = "Adminadmin@2026"

# Variables de test
RECEPTION_ID = None  # None = première réception disponible
# Utiliser un article de la liste réelle
ARTICLE_TEST = ARTICLES_TEST[0]  # Premier article de la liste
REFERENCE_ARTICLE = ARTICLE_TEST["reference_article"]
QUANTITE = 10
N_LOT = ARTICLE_TEST.get("n_lot")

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

def test_list_receptions(token):
    """Lister les réceptions"""
    url = f"{BASE_URL}/reception-mobile/receptions/"
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        receptions = response.json()
        print(f"✅ {len(receptions)} réception(s) trouvée(s)")
        return receptions
    else:
        print(f"❌ Erreur: {response.status_code}")
        return []

def test_list_articles(token, reception_id):
    """Lister les articles"""
    url = f"{BASE_URL}/reception-mobile/articles/{reception_id}/"
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        articles = response.json()
        print(f"✅ {len(articles)} article(s) trouvé(s)")
        return articles
    else:
        print(f"❌ Erreur: {response.status_code}")
        return []

def test_enregistrer_transaction(token, reception_id, reference_article, quantite, statut_qualite, n_lot=None):
    """Enregistrer une transaction"""
    url = f"{BASE_URL}/reception-mobile/enregistrer/"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    data = {
        "reception_id": reception_id,
        "reference_article": reference_article,
        "quantite": quantite,
        "statut_qualite": statut_qualite
    }
    
    if n_lot:
        data["n_lot"] = n_lot
    
    response = requests.post(url, json=data, headers=headers)
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Transaction enregistrée: {result.get('message', 'OK')}")
        return True
    else:
        print(f"❌ Erreur: {response.status_code}")
        print(response.json())
        return False

def main():
    """Test rapide"""
    print("="*60)
    print("TEST RAPIDE - MODULE RÉCEPTION MOBILE")
    print("="*60)
    
    # 1. Authentification
    print("\n1. Authentification...")
    token = get_token()
    if not token:
        return
    print("✅ Token obtenu")
    
    # 2. Liste des réceptions
    print("\n2. Liste des réceptions...")
    receptions = test_list_receptions(token)
    if not receptions:
        print("⚠️  Aucune réception disponible")
        return
    
    # Utiliser la première réception ou celle spécifiée
    reception_id = RECEPTION_ID or receptions[0]['id']
    print(f"📋 Réception ID: {reception_id}")
    
    # 3. Liste des articles
    print("\n3. Liste des articles...")
    articles = test_list_articles(token, reception_id)
    if not articles:
        print("⚠️  Aucun article disponible")
        return
    
    # Utiliser le premier article de la liste API ou un article de test
    first_article = articles[0] if articles else None
    article_ref = None
    n_lot_requis = False
    n_lot_article = None
    
    if first_article:
        article_ref = first_article.get('referenceArticle', {}).get('reference_article', REFERENCE_ARTICLE)
        n_lot_requis = first_article.get('nLotRequis', False)
        n_lot_article = first_article.get('nLot')
    else:
        # Utiliser un article de la liste de test
        article_ref = REFERENCE_ARTICLE
        n_lot_article = N_LOT
        print("⚠️  Aucun article dans la réception, utilisation d'un article de test")
    
    print(f"📦 Article: {article_ref}")
    print(f"   N° Lot requis: {n_lot_requis}")
    print(f"   N° Lot: {n_lot_article}")
    
    # Afficher les articles disponibles pour test
    print("\n📋 Articles disponibles pour test:")
    for i, art in enumerate(ARTICLES_TEST[:5], 1):  # Afficher les 5 premiers
        print(f"   {i}. {art['reference_article']} - Lot: {art.get('n_lot', 'N/A')} - Code-barres: {art['cod_barre']}")
    
    # 4. Test avec différents articles de la liste
    print("\n4. Tests de transactions avec articles réels...")
    
    # Test 1: Article avec n° lot (T0156-0522)
    article_avec_lot = get_articles_with_lot()[0] if get_articles_with_lot() else None
    if article_avec_lot:
        print(f"\n   Test 1: {article_avec_lot['reference_article']} avec lot {article_avec_lot['n_lot']}")
        test_enregistrer_transaction(
            token, reception_id, article_avec_lot['reference_article'], 
            QUANTITE, "Conforme", article_avec_lot['n_lot']
        )
    
    # Test 2: Transaction conforme avec article de la réception
    print(f"\n   Test 2: Transaction conforme - {article_ref}")
    n_lot_to_use = n_lot_article if n_lot_requis else N_LOT
    test_enregistrer_transaction(
        token, reception_id, article_ref, QUANTITE, "Conforme", n_lot_to_use
    )
    
    # Test 3: Transaction non conforme
    print(f"\n   Test 3: Transaction non conforme - {article_ref}")
    test_enregistrer_transaction(
        token, reception_id, article_ref, QUANTITE, "Non Conforme", n_lot_to_use
    )
    
    # Test 4: Article non prévu (T0392-0085)
    article_non_prevu = get_article_by_reference("T0392-0085")
    if article_non_prevu:
        print(f"\n   Test 4: Article non prévu - {article_non_prevu['reference_article']}")
        test_enregistrer_transaction(
            token, reception_id, article_non_prevu['reference_article'], 
            QUANTITE, "Conforme", article_non_prevu.get('n_lot')
        )
    
    print("\n" + "="*60)
    print("FIN DU TEST")
    print("="*60)

if __name__ == "__main__":
    main()

