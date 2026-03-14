#!/usr/bin/env python
"""
Script de test pour vérifier l'authentification JWT sur l'endpoint /mobile/receptions/
"""
import os
import sys
import django
import json
import urllib.request
import urllib.parse
import urllib.error

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nazox.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile

# Configuration
BASE_URL = "http://192.168.11.111:8000"
TOKEN_URL = f"{BASE_URL}/mobile/api/token/"
RECEPTIONS_URL = f"{BASE_URL}/mobile/receptions/"

def print_test(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def make_request(url, method="GET", headers=None, data=None):
    """Fait une requête HTTP"""
    if headers is None:
        headers = {}
    
    req = urllib.request.Request(url, headers=headers)
    req.get_method = lambda: method
    
    if data:
        data_bytes = json.dumps(data).encode('utf-8')
        req.add_header('Content-Type', 'application/json')
        req.data = data_bytes
    
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            status_code = response.getcode()
            response_text = response.read().decode('utf-8')
            return status_code, response_text
    except urllib.error.HTTPError as e:
        status_code = e.code
        response_text = e.read().decode('utf-8') if e.fp else ""
        return status_code, response_text
    except urllib.error.URLError as e:
        raise ConnectionError(f"Impossible de se connecter: {str(e)}")

def test_without_token():
    """Test 1: Appel sans token JWT (devrait retourner 401)"""
    print_test("TEST 1: Appel sans token JWT")
    try:
        status_code, response_text = make_request(RECEPTIONS_URL)
        print(f"Status Code: {status_code}")
        print(f"Response: {response_text[:200]}")
        
        if status_code == 401:
            print("✅ SUCCÈS: L'endpoint rejette correctement les requêtes sans token")
            return True
        else:
            print(f"❌ ÉCHEC: Attendu 401, reçu {status_code}")
            return False
    except ConnectionError as e:
        print(f"❌ ERREUR: {str(e)}")
        print("   Assurez-vous que le serveur Django est en cours d'exécution:")
        print("   python manage.py runserver")
        return False
    except Exception as e:
        print(f"❌ ERREUR: {str(e)}")
        return False

def get_or_create_test_user():
    """Crée ou récupère un utilisateur de test avec type MOBILE"""
    username = "userpda"
    password = "Adminadmin2025"
    
    try:
        user = User.objects.get(username=username)
        print(f"✓ Utilisateur '{username}' existe déjà")
    except User.DoesNotExist:
        user = User.objects.create_user(
            username=username,
            password=password,
            email="test@example.com"
        )
        print(f"✓ Utilisateur '{username}' créé")
    
    # Vérifier/créer le profil MOBILE
    try:
        profile = user.profile
        if profile.user_type != 'MOBILE':
            profile.user_type = 'MOBILE'
            profile.save()
            print(f"✓ Profil mis à jour vers MOBILE")
        else:
            print(f"✓ Profil déjà configuré en MOBILE")
    except UserProfile.DoesNotExist:
        UserProfile.objects.create(user=user, user_type='MOBILE')
        print(f"✓ Profil MOBILE créé")
    
    return username, password

def test_get_token(username, password):
    """Test 2: Obtenir un token JWT"""
    print_test("TEST 2: Obtenir un token JWT")
    try:
        data = {"username": username, "password": password}
        status_code, response_text = make_request(TOKEN_URL, method="POST", data=data)
        print(f"Status Code: {status_code}")
        
        if status_code == 200:
            data = json.loads(response_text)
            access_token = data.get('access')
            refresh_token = data.get('refresh')
            print(f"✅ SUCCÈS: Token obtenu")
            print(f"   Access Token: {access_token[:50]}...")
            return access_token
        else:
            print(f"❌ ÉCHEC: Impossible d'obtenir le token")
            print(f"   Response: {response_text}")
            return None
    except Exception as e:
        print(f"❌ ERREUR: {str(e)}")
        return None

def test_with_token(access_token):
    """Test 3: Appel avec token JWT valide"""
    print_test("TEST 3: Appel avec token JWT valide")
    try:
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        status_code, response_text = make_request(RECEPTIONS_URL, headers=headers)
        print(f"Status Code: {status_code}")
        
        if status_code == 200:
            data = json.loads(response_text)
            print(f"✅ SUCCÈS: L'endpoint accepte le token JWT")
            print(f"   Nombre de réceptions: {len(data) if isinstance(data, list) else 'N/A'}")
            if isinstance(data, list) and len(data) > 0:
                print(f"   Exemple de réception: {json.dumps(data[0], indent=2, ensure_ascii=False)[:200]}...")
            return True
        elif status_code == 204:
            print(f"✅ SUCCÈS: L'endpoint accepte le token JWT (aucune réception disponible)")
            return True
        elif status_code == 401:
            print(f"❌ ÉCHEC: Token rejeté (401 Unauthorized)")
            print(f"   Response: {response_text}")
            return False
        elif status_code == 403:
            print(f"❌ ÉCHEC: Accès interdit (403 Forbidden)")
            print(f"   Response: {response_text}")
            return False
        else:
            print(f"❌ ÉCHEC: Status code inattendu: {status_code}")
            print(f"   Response: {response_text[:500]}")
            return False
    except Exception as e:
        print(f"❌ ERREUR: {str(e)}")
        return False

def test_with_invalid_token():
    """Test 4: Appel avec token JWT invalide"""
    print_test("TEST 4: Appel avec token JWT invalide")
    try:
        headers = {
            "Authorization": "Bearer invalid_token_12345",
            "Content-Type": "application/json"
        }
        status_code, response_text = make_request(RECEPTIONS_URL, headers=headers)
        print(f"Status Code: {status_code}")
        
        if status_code == 401:
            print("✅ SUCCÈS: L'endpoint rejette correctement les tokens invalides")
            return True
        else:
            print(f"❌ ÉCHEC: Attendu 401, reçu {status_code}")
            print(f"   Response: {response_text[:200]}")
            return False
    except Exception as e:
        print(f"❌ ERREUR: {str(e)}")
        return False

def main():
    print("\n" + "="*60)
    print("  TEST DE L'AUTHENTIFICATION JWT - /mobile/receptions/")
    print("="*60)
    
    results = []
    
    # Test 1: Sans token
    results.append(("Sans token", test_without_token()))
    
    # Créer/utiliser un utilisateur de test
    print_test("Configuration: Création utilisateur de test")
    username, password = get_or_create_test_user()
    
    # Test 2: Obtenir un token
    access_token = test_get_token(username, password)
    if access_token:
        results.append(("Obtenir token", True))
        
        # Test 3: Avec token valide
        results.append(("Avec token valide", test_with_token(access_token)))
    else:
        results.append(("Obtenir token", False))
        print("\n⚠️  Impossible de continuer les tests sans token valide")
    
    # Test 4: Avec token invalide
    results.append(("Avec token invalide", test_with_invalid_token()))
    
    # Résumé
    print_test("RÉSUMÉ DES TESTS")
    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSÉ" if passed else "❌ ÉCHOUÉ"
        print(f"  {test_name:30} {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("  ✅ TOUS LES TESTS SONT PASSÉS")
    else:
        print("  ❌ CERTAINS TESTS ONT ÉCHOUÉ")
    print("="*60 + "\n")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())

