# Guide pour exécuter le test de transfert mobile PDA

## Méthode 1 : Dans le shell Django (Recommandé)

1. **Ouvrir un terminal PowerShell** dans le répertoire du projet

2. **Activer l'environnement virtuel** (si vous en avez un) :
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

3. **Lancer le shell Django** :
   ```powershell
   python manage.py shell
   ```

4. **Dans le shell Python qui s'ouvre**, exécuter :
   ```python
   exec(open('test_transfert_mobile_pda.py', encoding='utf-8').read())
   ```

## Méthode 2 : Exécution directe (si jazzmin est installé)

Si vous avez tous les modules installés, vous pouvez exécuter directement :

```powershell
python run_test_transfert_mobile.py
```

## Configuration du test

Avant d'exécuter le test, vous devez configurer les paramètres dans le script :

### Paramètres à modifier dans `test_transfert_mobile_pda.py` ou `run_test_transfert_mobile.py` :

```python
# Configuration basée sur les données réelles de stock
ARTICLE_CODEBARRE = "3700100000049"  # Code-barres de PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # Emplacement source (ACTIVER)
EMPLACEMENT_DEST = "EMP002"  # Emplacement destination (ACTIVER)
QUANTITE = 50  # Quantité à transférer (disponible: 990)
USERNAME = 'userpda'  # Nom d'utilisateur PDA
PASSWORD = 'Adminadmin@2025'  # Mot de passe
```

### Données de stock disponibles pour les tests :

| Article | Code-barres | Qte dispo | Emplacement | LPN | Statut Emplacement |
|---------|-------------|-----------|-------------|-----|-------------------|
| PDATesting-04 | 3700100000049 | 990 | EMP003 | LPN-20251212-00002 | ACTIVER ✅ |
| PDATesting-03 | 3700100000032 | 983 | EMP003 | LPN-20251212-00002 | ACTIVER ✅ |
| PDATesting-02 | 3700100000025 | 980 | EMP006 | LPN-20251212-00001 | ACTIVER ✅ |
| PDATesting-01 | 3700100000018 | 970 | EMP001 | - | BLOQUER ❌ |

**⚠️ Note** : Ne pas utiliser EMP001 car il est BLOQUER.

### Prérequis

1. **Article** : Un article avec le code-barres spécifié doit exister
2. **Emplacements** : Les emplacements source et destination doivent exister
3. **Stock** : Un stock avec quantité disponible > 0 doit exister à l'emplacement source
4. **Utilisateur** : Un utilisateur avec profil MOBILE doit exister

## Note importante

Si vous obtenez l'erreur `ModuleNotFoundError: No module named 'jazzmin'`, vous devez :
1. Activer votre environnement virtuel
2. Installer les dépendances : `pip install -r requirements.txt` (si vous avez un fichier requirements.txt)

## Alternative : Exécuter ligne par ligne

Si le script complet ne fonctionne pas, vous pouvez copier-coller les commandes une par une dans le shell Django :

```python
from mobile.models import TransfertMobile
from master.models import Article, Emplacement, Stock
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

# Configuration basée sur les données réelles
ARTICLE_CODEBARRE = "3700100000049"  # PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # Emplacement source (ACTIVER)
EMPLACEMENT_DEST = "EMP002"  # Emplacement destination (ACTIVER)
QUANTITE = 50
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

## Vérification des résultats

Le script teste automatiquement :

1. ✅ **Authentification JWT** : Génération et configuration du token
2. ✅ **GET Article** : Récupération des détails article et emplacements
3. ✅ **POST Créer Transfert** : Création du transfert avec réservation
4. ✅ **Vérification réservation** : La quantité est bien réservée (`quantite_reserver_transfert`)
5. ✅ **POST Finaliser Transfert** : Finalisation du transfert
6. ✅ **Vérification stock source** : Le stock source est diminué
7. ✅ **Vérification stock destination** : Le stock destination est créé/augmenté
8. ✅ **Vérification réservation libérée** : La réservation est libérée après finalisation
9. ✅ **Cohérence globale** : Le total du stock est conservé

## Cas de test supplémentaires

### Test d'annulation

Pour tester l'annulation d'un transfert :

```python
# Après avoir créé un transfert (transfert_id)
response = client.post(
    f'/mobile/transfert/annuler-mobile/{transfert_id}/',
    format='json'
)
print(f"POST Annuler Transfert - Status: {response.status_code}")
print(response.json())
```

### Test de transfert LPN

Pour tester un transfert par LPN, utilisez les endpoints `/mobile/transfert/lpn/` :

```python
# GET - Détails LPN
response = client.get(
    '/mobile/transfert/lpn/',
    {'lpn': 'LPN-001'},
    format='json'
)

# POST - Créer transfert LPN
response = client.post(
    '/mobile/transfert/lpn/',
    {
        'action': 'creer',
        'lpn': 'LPN-001',
        'emplacement_source': 'A-01-01'
    },
    format='json'
)

# POST - Finaliser transfert LPN
transfert_id = response.json().get('transfert', {}).get('id')
response = client.post(
    '/mobile/transfert/lpn/',
    {
        'action': 'finaliser',
        'transfert_id': transfert_id,
        'emplacement_destination': 'B-02-03'
    },
    format='json'
)
```

## Dépannage

### Erreur : "Article non trouvé"
- Vérifiez que l'article existe avec le code-barres spécifié
- Vérifiez que `cod_bar1` est bien renseigné dans la base de données

### Erreur : "Emplacement non trouvé"
- Vérifiez que les emplacements existent
- Vérifiez que `reference_emplacement` correspond exactement

### Erreur : "Stock insuffisant"
- Vérifiez qu'il y a assez de stock disponible
- Vérifiez que le stock n'est pas entièrement réservé par des commandes

### Erreur : "Transfert expiré"
- Le timeout par défaut est de 30 minutes
- Créez un nouveau transfert si l'ancien a expiré

---

**Document généré le** : 2024  
**Version** : 1.0  
**Contact** : Équipe Backend WMS-V2

