"""
Articles de test pour le module Réception Mobile
Données réelles basées sur le stock SANTOY
"""

# Liste des articles disponibles pour les tests
ARTICLES_TEST = [
    {
        "reference_article": "T0156-0522",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "9879874551",
        "n_lot": "123456789",
        "dlc": "2025-05-31",
        "quantite_stock": 200,
        "emplacement": "D-03-03-04",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0156-0522",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "9879874551",
        "n_lot": "1234567899",
        "dlc": "2025-05-31",
        "quantite_stock": 450,
        "emplacement": "D-05-03-04",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0156-0528",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "8056813289009",
        "n_lot": "1487977",
        "dlc": "2025-10-31",
        "quantite_stock": 20,
        "emplacement": "J-05-01-03",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0156-0522",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "9879874551",
        "n_lot": "787878787",
        "dlc": "2025-05-31",
        "quantite_stock": 300,
        "emplacement": "D-05-03-04",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0156-0522",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "9879874551",
        "n_lot": "787878787",
        "dlc": "2025-05-31",
        "quantite_stock": 50,
        "emplacement": "D-05-03-04",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0392-0085",
        "designation": "SHOW BY PASTEL MULTI-MATTE EYE...",
        "cod_barre": "45665465445564646",
        "n_lot": "787887",
        "dlc": None,
        "quantite_stock": 50,
        "emplacement": "A-02-02-02",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0156-0528",
        "designation": "PASTEL NUDE LIPSTICK TESTER 52...",
        "cod_barre": "8056813289009",
        "n_lot": "78987",
        "dlc": "2025-10-30",
        "quantite_stock": 20,
        "emplacement": "I-05-P4-16",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0392-0085",
        "designation": "SHOW BY PASTEL MULTI-MATTE EYE...",
        "cod_barre": "45665465445564646",
        "n_lot": "798789789",
        "dlc": None,
        "quantite_stock": 100,
        "emplacement": "A-02-02-02",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0392-0085",
        "designation": "SHOW BY PASTEL MULTI-MATTE EYE...",
        "cod_barre": "45665465445564646",
        "n_lot": "798789789",
        "dlc": None,
        "quantite_stock": 40,
        "emplacement": "E-01-03-00",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    },
    {
        "reference_article": "T0392-0085",
        "designation": "SHOW BY PASTEL MULTI-MATTE EYE...",
        "cod_barre": "45665465445564646",
        "n_lot": "798789789",
        "dlc": None,
        "quantite_stock": 90,
        "emplacement": "E-01-03-01",
        "famille": "PASTEL",
        "fournisseur": "SANTOY"
    }
]

def get_article_by_reference(reference: str):
    """Retourne le premier article trouvé avec cette référence"""
    for article in ARTICLES_TEST:
        if article["reference_article"] == reference:
            return article
    return None

def get_article_by_cod_barre(cod_barre: str):
    """Retourne le premier article trouvé avec ce code-barres"""
    for article in ARTICLES_TEST:
        if article["cod_barre"] == cod_barre:
            return article
    return None

def get_articles_with_lot():
    """Retourne les articles qui ont un n° lot"""
    return [a for a in ARTICLES_TEST if a["n_lot"]]

def get_articles_without_lot():
    """Retourne les articles sans n° lot"""
    return [a for a in ARTICLES_TEST if not a["n_lot"] or a["n_lot"] == ""]

