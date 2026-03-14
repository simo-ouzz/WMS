# 📁 Tests Transfert Mobile

Ce dossier contient tous les fichiers nécessaires pour tester le module **Transfert Mobile** du système WMS-V2.

---

## 📋 Contenu du Dossier

### 🧪 Scripts de Test

1. **`test_transfert_mobile_pda.py`**
   - Script de test pour le shell Django (données PDATesting)
   - Usage : `python manage.py shell` puis `exec(open('test_transfert_mobile_pda.py', encoding='utf-8').read())`
   - Test complet du workflow de transfert (création → finalisation)

2. **`run_test_transfert_mobile.py`**
   - Script exécutable directement (données PDATesting)
   - Usage : `python run_test_transfert_mobile.py`
   - Même logique que le script shell mais avec `django.setup()`

3. **`run_test_transfert_mobile_santoy.py`** ⭐ NOUVEAU
   - Script exécutable directement (données SANTOY)
   - Usage : `python run_test_transfert_mobile_santoy.py`
   - Basé sur les données réelles de stock SANTOY

### 📚 Documentation

3. **`GUIDE_TEST_TRANSFERT_MOBILE.md`**
   - Guide complet d'utilisation des tests
   - Instructions d'exécution (2 méthodes)
   - Configuration des paramètres
   - Prérequis et dépannage
   - Exemples d'exécution ligne par ligne

4. **`SCENARIOS_TEST_TRANSFERT_MOBILE.md`**
   - 7 scénarios de test détaillés basés sur les données réelles (PDATesting)
   - Scénarios fonctionnels (transfert simple, LPN, etc.)
   - Scénarios d'erreurs (emplacement bloqué, stock insuffisant, etc.)
   - Checklist de tests
   - Workflow complet

5. **`SCENARIOS_TEST_SANTOY.md`** ⭐ NOUVEAU
   - 7 scénarios de test détaillés basés sur les données réelles (SANTOY)
   - Articles : MESP08, 705328, T0392-0085, MLGL06
   - Tests spécifiques pour LPN partagés et stocks faibles

5. **`TESTS_API_TRANSFERT_MOBILE.md`**
   - Documentation complète des appels API
   - Exemples cURL et JavaScript (Fetch)
   - Codes d'erreur et réponses
   - Collection Postman (format texte)

### 🔧 Outils

6. **`TransfertMobile.postman_collection.json`**
   - Collection Postman prête à l'import
   - Tous les endpoints configurés
   - Variables de collection automatiques
   - Scripts de test intégrés

---

## 🚀 Démarrage Rapide

### Méthode 1 : Shell Django (Recommandé)

```powershell
# Depuis la racine du projet
cd tests_transfert_mobile
python ../manage.py shell
exec(open('test_transfert_mobile_pda.py', encoding='utf-8').read())
```

### Méthode 2 : Exécution Directe

```powershell
# Depuis la racine du projet
cd tests_transfert_mobile

# Test avec données PDATesting
python run_test_transfert_mobile.py

# Test avec données SANTOY
python run_test_transfert_mobile_santoy.py
```

### Méthode 3 : Postman

1. Ouvrir Postman
2. Cliquer sur **Import**
3. Sélectionner `TransfertMobile.postman_collection.json`
4. Configurer la variable `base_url` si nécessaire
5. Exécuter d'abord "Obtenir Token JWT" pour remplir automatiquement le token

---

## ⚙️ Configuration

Avant d'exécuter les tests, configurez les paramètres dans les scripts :

```python
# Configuration basée sur les données réelles de stock
ARTICLE_CODEBARRE = "3700100000049"  # Code-barres de PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # Emplacement source (ACTIVER)
EMPLACEMENT_DEST = "EMP002"  # Emplacement destination (ACTIVER)
QUANTITE = 50  # Quantité à transférer (disponible: 990)
USERNAME = 'userpda'  # Nom d'utilisateur PDA
PASSWORD = 'Adminadmin@2025'  # Mot de passe
```

### Données de Stock Disponibles

#### Données PDATesting (pour `run_test_transfert_mobile.py`)

| Article | Code-barres | Qte dispo | Emplacement | LPN | Statut |
|---------|-------------|-----------|-------------|-----|--------|
| PDATesting-04 | 3700100000049 | 990 | EMP003 | LPN-20251212-00002 | ACTIVER ✅ |
| PDATesting-03 | 3700100000032 | 983 | EMP003 | LPN-20251212-00002 | ACTIVER ✅ |
| PDATesting-02 | 3700100000025 | 980 | EMP006 | LPN-20251212-00001 | ACTIVER ✅ |
| PDATesting-01 | 3700100000018 | 970 | EMP001 | - | BLOQUER ❌ |

**⚠️ Note** : Ne pas utiliser EMP001 car il est BLOQUER.

#### Données SANTOY (pour `run_test_transfert_mobile_santoy.py`)

| Article | Code-barres | Qte dispo | Emplacement | LPN | Statut |
|---------|-------------|-----------|-------------|-----|--------|
| MESP08 | 6647581811113 | 100 | E-01-03-00 | LPN-20251209-00001 | ACTIVER ✅ |
| 705328 | 0676800124424 | 200 | A-02-02-02 | LPN-20251211-00001 | ACTIVER ✅ |
| T0392-0085 | 45665465445564646 | 130 | E-01-03-00 | LPN-20251209-00001 | ACTIVER ✅ |
| T0392-0085 | 45665465445564646 | 100 | E-01-03-01 | LPN-20251209-00002 | ACTIVER ✅ |
| MLGL06 | 2654048970748 | 4 | D-04-02-02 | - | ACTIVER ✅ |

---

## 📖 Documentation Complète

- **Guide d'utilisation** : `GUIDE_TEST_TRANSFERT_MOBILE.md`
- **Scénarios de test PDATesting** : `SCENARIOS_TEST_TRANSFERT_MOBILE.md`
- **Scénarios de test SANTOY** : `SCENARIOS_TEST_SANTOY.md` ⭐ NOUVEAU
- **Documentation API** : `TESTS_API_TRANSFERT_MOBILE.md`
- **Cahier des charges** : `../CAHIER_CHARGES_TRANSFERT_MOBILE.md` (à la racine du projet)

---

## 🔍 Tests Inclus

### Tests Fonctionnels
- ✅ Transfert article simple
- ✅ Transfert article avec LPN
- ✅ Transfert LPN complet
- ✅ Transfert partiel avec nouveau LPN
- ✅ Annulation de transfert

### Tests d'Erreurs
- ✅ Emplacement source bloqué
- ✅ Stock insuffisant
- ✅ Article inexistant
- ✅ Emplacement destination bloqué
- ✅ Zone incompatible
- ✅ Capacité insuffisante
- ✅ Transfert expiré

### Tests de Validation
- ✅ Réservation correcte lors de la création
- ✅ Libération de réservation lors de la finalisation
- ✅ Libération de réservation lors de l'annulation
- ✅ Cohérence des stocks (total conservé)
- ✅ MouvementStock créé et lié
- ✅ Traçabilité utilisateur

---

## 🛠️ Prérequis

1. **Article** : Un article avec le code-barres spécifié doit exister
2. **Emplacements** : Les emplacements source et destination doivent exister
3. **Stock** : Un stock avec quantité disponible > 0 doit exister à l'emplacement source
4. **Utilisateur** : Un utilisateur avec profil MOBILE doit exister
5. **Django** : Environnement Django configuré et fonctionnel

---

## 🐛 Dépannage

### Erreur : "Article non trouvé"
- Vérifiez que l'article existe avec le code-barres spécifié
- Vérifiez que `cod_bar1` est bien renseigné dans la base de données

### Erreur : "Emplacement non trouvé"
- Vérifiez que les emplacements existent
- Vérifiez que `reference_emplacement` correspond exactement

### Erreur : "Stock insuffisant"
- Vérifiez qu'il y a assez de stock disponible
- Vérifiez que le stock n'est pas entièrement réservé par des commandes

### Erreur : "ModuleNotFoundError: No module named 'jazzmin'"
- Activez votre environnement virtuel
- Installez les dépendances : `pip install -r requirements.txt`

---

## 📝 Notes

- Les tests utilisent les données réelles de votre système
- Les quantités et emplacements sont basés sur votre stock actuel
- Les tests peuvent être exécutés plusieurs fois (ils utilisent des données réelles)
- Pour réinitialiser un test, annulez le transfert créé ou attendez son expiration (30 min)

---

**Document généré le** : 2024  
**Version** : 1.0  
**Contact** : Équipe Backend WMS-V2

