# Guide pour exécuter le test de préparation PDA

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
   exec(open('test_preparation_pda.py').read())
   ```

## Méthode 2 : Exécution directe (si jazzmin est installé)

Si vous avez tous les modules installés, vous pouvez exécuter directement :

```powershell
python run_test_preparation.py
```

## Note importante

Si vous obtenez l'erreur `ModuleNotFoundError: No module named 'jazzmin'`, vous devez :
1. Activer votre environnement virtuel
2. Installer les dépendances : `pip install -r requirements.txt` (si vous avez un fichier requirements.txt)

## Alternative : Exécuter ligne par ligne

Si le script complet ne fonctionne pas, vous pouvez copier-coller les commandes une par une dans le shell Django :

```python
from mobile.models import Detail_commandeMobile
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

# Vérifier la tâche
detail = Detail_commandeMobile.objects.get(id=52)
print(f"Tâche trouvée: {detail.id}")

# Créer le client API avec JWT
user = User.objects.get(username='userpda')
refresh = RefreshToken.for_user(user)
client = APIClient()
client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

# Tester l'API de clôture
response = client.post(
    '/mobile/cloture_commande/52/',
    data={'quantite_preparer': 10},
    format='json'
)
print(f"Réponse: {response.status_code} - {response.json()}")
```

