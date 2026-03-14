# Guide de Test - Module Réception Mobile

## 📋 Description

Ce script de test (`test_reception_mobile_api.py`) permet de tester toutes les APIs du module Réception Mobile avec différents scénarios.

**Articles de test** : Le script utilise les articles réels du stock SANTOY définis dans `articles_test_reception.py`.

## 🚀 Installation

### Prérequis

```bash
pip install requests
```

### Configuration

1. Modifier les variables dans la fonction `main()` :
   ```python
   BASE_URL = "http://localhost:8000/api/mobile"
   USERNAME = "userpda"  # Votre utilisateur MOBILE
   PASSWORD = "Adminadmin@2026"   # Votre mot de passe
   ```

2. **Créer une réception de test** (recommandé) :
   ```bash
   # Depuis la racine du projet
   python scripts/create_reception_test.py
   ```
   
   Ce script crée automatiquement :
   - Une réception avec statut "En cours"
   - Les articles de la liste (T0156-0522, T0156-0528, T0392-0085)
   - La réception mobile (ReceptionMobileReception)
   - Les lignes de réception mobile (ReceptionPdaMobileReception)
   
   La réception sera prête pour les tests PDA.

## 📝 Utilisation

### Exécution simple

```bash
# Test complet avec tous les scénarios
python tests/test_reception_mobile_api.py

# Test rapide avec articles réels SANTOY
python tests/test_reception_mobile_quick.py
```

### Articles de test

Le script utilise les articles réels définis dans `articles_test_reception.py` :
- **T0156-0522** : PASTEL NUDE LIPSTICK TESTER (avec n° lot)
- **T0156-0528** : PASTEL NUDE LIPSTICK TESTER (avec n° lot)
- **T0392-0085** : SHOW BY PASTEL MULTI-MATTE EYE (avec/sans n° lot)

Ces articles sont basés sur le stock réel SANTOY et incluent les codes-barres, n° lots, et emplacements.

### Utilisation programmatique

```python
from tests.test_reception_mobile_api import ReceptionMobileAPITester

# Créer le testeur
tester = ReceptionMobileAPITester(
    base_url="http://localhost:8000/api/mobile",
    username="operateur_pda",
    password="mot_de_passe"
)

# Exécuter un scénario complet
tester.run_scenario_complet(
    reception_id=10,  # ID de la réception à tester
    reference_article="ART-0001",
    quantite_test=10,
    n_lot_test="LOT-TEST-001"
)
```

## 🧪 Scénarios de Test

### 1. Authentification
- ✅ Obtenir un token JWT
- ✅ Rafraîchir le token

### 2. Gestion des Réceptions
- ✅ Lister les réceptions disponibles
- ✅ Lancer une réception
- ✅ Clôturer une réception

### 3. Gestion des Articles
- ✅ Lister les articles d'une réception
- ✅ Vérifier les quantités (prévue, reçue, conforme, non conforme)
- ✅ Vérifier le statut des articles

### 4. Transactions de Réception

#### Transactions normales
- ✅ Enregistrer une transaction conforme
- ✅ Enregistrer une transaction non conforme
- ✅ Enregistrer plusieurs transactions pour le même article

#### Articles non prévus
- ✅ Ajouter un article non prévu (doit exister dans le catalogue)
- ✅ Vérifier la création automatique de la ligne

#### Validation N° Lot
- ✅ Transaction avec n° lot (article avec traçabilité)
- ✅ Transaction sans n° lot (article sans traçabilité)
- ✅ Transaction avec n° lot manquant (devrait échouer)
- ✅ Transaction avec n° lot invalide (devrait échouer)

### 5. Historique et Traçabilité
- ✅ Consulter l'historique des transactions d'une ligne
- ✅ Vérifier les informations (date, utilisateur, observation)

### 6. Clôture
- ✅ Clôturer une ligne individuelle
- ✅ Clôturer une réception complète

## 📊 Structure des Tests

Le script teste les endpoints suivants :

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/mobile/api/token/` | POST | Authentification |
| `/mobile/api/token/refresh/` | POST | Rafraîchir token |
| `/mobile/reception-mobile/receptions/` | GET | Liste réceptions |
| `/mobile/reception-mobile/lancer/{id}/` | POST | Lancer réception |
| `/mobile/reception-mobile/articles/{reception_id}/` | GET | Liste articles |
| `/mobile/reception-mobile/enregistrer/` | POST | Enregistrer transaction |
| `/mobile/reception-mobile/transactions/{ligne_id}/` | GET | Historique transactions |
| `/mobile/reception-mobile/cloturer_ligne/{ligne_id}/` | POST | Clôturer ligne |
| `/mobile/reception-mobile/cloturer/{reception_id}/` | POST | Clôturer réception |

## 🎯 Exemples de Tests

### Test d'une transaction conforme

```python
tester.test_transaction_conforme(
    reception_id=10,
    reference_article="ART-0001",
    quantite=20,
    n_lot="LOT-ABC-123"
)
```

### Test d'un article non prévu

```python
tester.test_article_non_prevu(
    reception_id=10,
    reference_article="ART-NOUVEAU-001",
    quantite=5,
    n_lot="LOT-NEW-001"
)
```

### Test de validation n° lot (devrait échouer)

```python
tester.test_transaction_lot_manquant(
    reception_id=10,
    reference_article="ART-REQUIS-LOT",
    quantite=10
)
```

## ⚠️ Cas d'Erreur Testés

Le script teste également les cas d'erreur :

1. **Authentification invalide** : Mauvais username/password
2. **Token expiré** : Token invalide ou expiré
3. **Réception introuvable** : ID de réception inexistant
4. **Article introuvable** : Article non prévu qui n'existe pas dans le catalogue
5. **N° lot manquant** : Article avec traçabilité mais sans n° lot
6. **N° lot invalide** : N° lot qui ne correspond pas à celui attendu
7. **Quantité invalide** : Quantité <= 0 ou non paire (si validation)
8. **Statut qualité invalide** : Statut autre que "Conforme" ou "Non Conforme"

## 📈 Résultats

Le script affiche :
- ✅ Succès : Test réussi
- ❌ Échec : Test échoué avec détails de l'erreur
- ⚠️  Avertissement : Situation non bloquante

Chaque test affiche :
- Le nom du test
- Le code de statut HTTP
- La réponse JSON (si disponible)
- Les messages d'erreur (si applicable)

## 🔧 Personnalisation

### Ajouter un nouveau test

```python
def test_mon_nouveau_scenario(self, param1, param2):
    """Test personnalisé"""
    self.print_section("TEST PERSONNALISÉ")
    
    url = f"{self.base_url}/mon-endpoint/"
    data = {"param1": param1, "param2": param2}
    
    response = self.session.post(url, json=data, headers=self.get_headers())
    self.print_result("Mon Test", response.status_code == 200, response)
    
    return response.status_code == 200
```

### Modifier les paramètres par défaut

Dans la fonction `main()`, modifier :

```python
tester.run_scenario_complet(
    reception_id=10,              # ID spécifique
    reference_article="ART-001",  # Article spécifique
    quantite_test=15,             # Quantité de test
    n_lot_test="LOT-CUSTOM"      # N° lot de test
)
```

## 🐛 Dépannage

### Erreur d'authentification

```
❌ Échec de l'authentification
```

**Solution** :
- Vérifier que l'utilisateur existe
- Vérifier que l'utilisateur a le profil MOBILE
- Vérifier le mot de passe

### Aucune réception disponible

```
⚠️  Aucune réception disponible
```

**Solution** :
- Créer une réception via l'interface web
- Lancer la réception (statut "En cours")
- Vérifier que `ReceptionMobileReception` existe avec statut "En cours"

### Article introuvable

```
❌ Article introuvable dans le catalogue
```

**Solution** :
- Vérifier que l'article existe dans la table `Article`
- Vérifier la référence de l'article (case-sensitive)
- Pour les articles non prévus, s'assurer qu'ils existent dans le catalogue

### N° lot requis

```
❌ Numéro de lot requis pour cet article
```

**Solution** :
- Vérifier que l'article a `tracabilite = 'LOT'` ou `'LOT_DLC'`
- Fournir le n° lot dans la requête
- Pour les articles prévus, vérifier que le n° lot correspond à `ListProduct.n_lot`

## 📚 Documentation Complémentaire

- `RAPPORT_MODULE_RECEPTION_MOBILE_WMS.md` : Documentation complète du module
- `GUIDE_TEST_RECEPTION_MOBILE.md` : Guide de test utilisateur
- `RAPPORT_DEVELOPPEMENT_MOBILE_RECEPTION.md` : Documentation technique

## 📝 Notes

- Les tests modifient les données en base de données
- Utiliser un environnement de test/developpement
- Les transactions sont créées en base (pas de rollback automatique)
- Pour nettoyer, clôturer les réceptions testées ou supprimer manuellement les transactions

