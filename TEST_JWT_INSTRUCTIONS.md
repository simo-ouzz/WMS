# Instructions pour tester l'authentification JWT sur `/mobile/receptions/`

## Prérequis

1. Le serveur Django doit être en cours d'exécution :
   ```bash
   python manage.py runserver
   ```

2. Un utilisateur avec le type `MOBILE` doit exister dans la base de données.

## Tests à effectuer

### Test 1: Appel sans token (devrait retourner 401)

```bash
curl -X GET http://localhost:8000/mobile/receptions/
```

**Résultat attendu:** Status code 401 (Unauthorized)

### Test 2: Obtenir un token JWT

```bash
curl -X POST http://localhost:8000/mobile/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "userpda", "password": "Adminadmin2025"}'
```

**Résultat attendu:** Status code 200 avec un JSON contenant `access` et `refresh` tokens.

Exemple de réponse:
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Test 3: Appel avec token JWT valide (devrait fonctionner)

Remplacez `<ACCESS_TOKEN>` par le token obtenu dans le test 2:

```bash
curl -X GET http://localhost:8000/mobile/receptions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json"
```

**Résultat attendu:** 
- Status code 200 avec une liste de réceptions (si des réceptions existent)
- Status code 204 (No Content) si aucune réception n'est disponible

### Test 4: Appel avec token invalide (devrait retourner 401)

```bash
curl -X GET http://localhost:8000/mobile/receptions/ \
  -H "Authorization: Bearer invalid_token_12345" \
  -H "Content-Type: application/json"
```

**Résultat attendu:** Status code 401 (Unauthorized)

## Test avec Postman

1. **Obtenir un token:**
   - Méthode: POST
   - URL: `http://localhost:8000/mobile/api/token/`
   - Headers: `Content-Type: application/json`
   - Body (raw JSON):
     ```json
     {
       "username": "userpda",
       "password": "Adminadmin2025"
     }
     ```

2. **Tester l'endpoint avec le token:**
   - Méthode: GET
   - URL: `http://localhost:8000/mobile/receptions/`
   - Headers:
     - `Authorization: Bearer <ACCESS_TOKEN>`
     - `Content-Type: application/json`

## Vérification du code

Le code a été modifié dans `mobile/views.py` pour ajouter:

```python
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication

class ReceptionsListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    # ...
```

Ces modifications garantissent que:
1. L'authentification JWT est requise (`JWTAuthentication`)
2. L'utilisateur doit être authentifié (`IsAuthenticated`)
3. Le type d'utilisateur doit être `MOBILE` (via le décorateur `user_type_required`)

## Résolution de problèmes

Si vous obtenez une erreur 500:
- Vérifiez que la base de données est accessible
- Vérifiez que les migrations sont appliquées: `python manage.py migrate`
- Vérifiez les logs Django pour plus de détails

Si vous obtenez une erreur 403:
- Vérifiez que l'utilisateur a bien le type `MOBILE` dans son profil
- Vérifiez que le décorateur `user_type_required('MOBILE')` est bien appliqué

