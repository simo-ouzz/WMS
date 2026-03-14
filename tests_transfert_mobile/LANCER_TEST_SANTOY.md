# 🚀 Guide pour Lancer le Test SANTOY

## ⚠️ Problème d'Environnement

Si vous obtenez l'erreur `ModuleNotFoundError: No module named 'jazzmin'`, vous devez activer votre environnement virtuel.

---

## ✅ Méthode 1 : Avec Environnement Virtuel (Recommandé)

### Étape 1 : Activer l'environnement virtuel

```powershell
# Depuis la racine du projet
.\venv\Scripts\Activate.ps1
```

### Étape 2 : Lancer le test

```powershell
# Option A : Via le shell Django (Recommandé)
python manage.py shell
exec(open('tests_transfert_mobile/test_transfert_mobile_santoy_pda.py', encoding='utf-8').read())

# Option B : Exécution directe
python tests_transfert_mobile/run_test_transfert_mobile_santoy.py
```

---

## ✅ Méthode 2 : Installer les Dépendances

Si l'environnement virtuel n'existe pas ou si les dépendances ne sont pas installées :

```powershell
# Créer un environnement virtuel (si nécessaire)
python -m venv venv

# Activer l'environnement virtuel
.\venv\Scripts\Activate.ps1

# Installer les dépendances
pip install -r requirements.txt
```

---

## ✅ Méthode 3 : Test Manuel Ligne par Ligne

Si les méthodes précédentes ne fonctionnent pas, vous pouvez exécuter le test ligne par ligne dans le shell Django :

```python
# 1. Ouvrir le shell Django (après activation de l'environnement virtuel)
python manage.py shell

# 2. Copier-coller ces commandes une par une :

from mobile.models import TransfertMobile
from master.models import Article, Emplacement, Stock
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

# Configuration
ARTICLE_CODEBARRE = "6647581811113"  # MESP08
EMPLACEMENT_SOURCE = "E-01-03-00"
EMPLACEMENT_DEST = "A-02-02-02"
QUANTITE = 20
USERNAME = 'userpda'

# Authentification
user = User.objects.get(username=USERNAME)
refresh = RefreshToken.for_user(user)
client = APIClient()
client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

# Test GET - Récupérer détails article
response = client.get(
    '/mobile/transfert/article/',
    {'cod_barre': ARTICLE_CODEBARRE},
    format='json'
)
print(f"GET Article - Status: {response.status_code}")
print(response.json())

# Test POST - Créer transfert
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'creer',
        'cod_barre': ARTICLE_CODEBARRE,
        'emplacement_source': EMPLACEMENT_SOURCE,
        'quantite': QUANTITE
    },
    format='json'
)
print(f"POST Créer Transfert - Status: {response.status_code}")
print(response.json())

# Récupérer l'ID du transfert créé
transfert_id = response.json().get('transfert', {}).get('id')

# Test POST - Finaliser transfert
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'finaliser',
        'transfert_id': transfert_id,
        'emplacement_destination': EMPLACEMENT_DEST
    },
    format='json'
)
print(f"POST Finaliser Transfert - Status: {response.status_code}")
print(response.json())
```

---

## 📋 Checklist de Vérification

Avant de lancer le test, vérifiez que :

- [ ] L'environnement virtuel est activé
- [ ] Les dépendances sont installées (`pip install -r requirements.txt`)
- [ ] L'article MESP08 existe avec le code-barres `6647581811113`
- [ ] Les emplacements `E-01-03-00` et `A-02-02-02` existent
- [ ] Le stock existe à l'emplacement source avec quantité > 0
- [ ] L'utilisateur `userpda` existe

---

## 🔍 Dépannage

### Erreur : "ModuleNotFoundError: No module named 'jazzmin'"
**Solution** : Activez l'environnement virtuel et installez les dépendances

### Erreur : "Article non trouvé"
**Solution** : Vérifiez que l'article MESP08 existe avec le code-barres `6647581811113`

### Erreur : "Emplacement non trouvé"
**Solution** : Vérifiez que les emplacements `E-01-03-00` et `A-02-02-02` existent

### Erreur : "Stock insuffisant"
**Solution** : Vérifiez qu'il y a assez de stock disponible à l'emplacement source

---

**Document généré le** : 2024  
**Version** : 1.0

