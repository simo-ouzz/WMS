# Scénarios de Test - Transfert Mobile (SANTOY)

**Basé sur les données réelles de stock SANTOY**

---

## 📊 Données de Stock Disponibles

| Reference Article | Désignation | Code-barres | Qte dispo | Qte reserver | Total | Emplacement | STATUT | LPN | Transfert Possible |
|-------------------|-------------|-------------|-----------|--------------|-------|-------------|--------|-----|---------------------|
| MESP08 | EYESHADOW BOOK PALETTE Moonlig... | 6647581811113 | 100 | 0 | 100 | E-01-03-00 | ACTIVER | LPN-20251209-00001 | ✅ Oui |
| 705328 | MONOI & YLANG YLANG OIL IN CRE... | 0676800124424 | 200 | 0 | 200 | A-02-02-02 | ACTIVER | LPN-20251211-00001 | ✅ Oui |
| T0392-0085 | SHOW BY PASTEL MULTI-MATTE EYE... | 45665465445564646 | 130 | 0 | 130 | E-01-03-00 | ACTIVER | LPN-20251209-00001 | ✅ Oui |
| T0392-0085 | SHOW BY PASTEL MULTI-MATTE EYE... | 45665465445564646 | 100 | 0 | 100 | E-01-03-01 | ACTIVER | LPN-20251209-00002 | ✅ Oui |
| MLGL06 | GLASSY POUT LIP OIL SAVORY | 2654048970748 | 4 | 0 | 4 | D-04-02-02 | ACTIVER | - | ✅ Oui |

---

## 🎯 Scénarios de Test Recommandés

### Scénario 1 : Transfert Article Simple (MESP08)

**Configuration** :
```python
ARTICLE_CODEBARRE = "6647581811113"  # MESP08
EMPLACEMENT_SOURCE = "E-01-03-00"  # 100 unités disponibles
EMPLACEMENT_DEST = "A-02-02-02"  # Emplacement destination (ACTIVER)
QUANTITE = 20  # Quantité à transférer
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ 20 unités réservées (`quantite_reserver_transfert = 20`)
- ✅ Stock source : 100 → 80 après finalisation
- ✅ Stock destination : créé avec 20 unités
- ✅ LPN conservé : LPN-20251209-00001

---

### Scénario 2 : Transfert Article avec LPN (705328)

**Configuration** :
```python
ARTICLE_CODEBARRE = "0676800124424"  # 705328
EMPLACEMENT_SOURCE = "A-02-02-02"  # 200 unités disponibles (LPN-20251211-00001)
EMPLACEMENT_DEST = "E-01-03-00"  # Emplacement destination
QUANTITE = 50  # Quantité à transférer
GENERER_NOUVEAU_LPN = False  # Conserver le même LPN
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ LPN conservé : LPN-20251211-00001
- ✅ Stock source : 200 → 150 après finalisation
- ✅ Stock destination : créé avec 50 unités et LPN-20251211-00001

---

### Scénario 3 : Transfert LPN Complet (LPN-20251209-00001)

**Configuration** :
```python
LPN = "LPN-20251209-00001"  # Contient MESP08 et T0392-0085
EMPLACEMENT_SOURCE = "E-01-03-00"
EMPLACEMENT_DEST = "A-02-02-02"
```

**Résultat attendu** :
- ✅ Transfert LPN créé avec succès
- ✅ Tous les articles de la LPN transférés (MESP08 + T0392-0085)
- ✅ LPN déplacé vers A-02-02-02
- ✅ Stock source vidé (quantiter_dispo = 0)
- ✅ Stock destination créé pour chaque article

---

### Scénario 4 : Transfert Article avec Plusieurs Lots (T0392-0085)

**Configuration** :
```python
ARTICLE_CODEBARRE = "45665465445564646"  # T0392-0085
EMPLACEMENT_SOURCE = "E-01-03-00"  # 130 unités (LPN-20251209-00001)
EMPLACEMENT_DEST = "E-01-03-01"  # Même article à cet emplacement (100 unités)
QUANTITE = 30  # Quantité à transférer
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ Stock source : 130 → 100 après finalisation
- ✅ Stock destination : 100 → 130 après finalisation (même article, même LPN)
- ✅ LPN conservé : LPN-20251209-00001

---

### Scénario 5 : Transfert Article sans LPN (MLGL06)

**Configuration** :
```python
ARTICLE_CODEBARRE = "2654048970748"  # MLGL06
EMPLACEMENT_SOURCE = "D-04-02-02"  # 4 unités disponibles (sans LPN)
EMPLACEMENT_DEST = "A-02-02-02"  # Emplacement destination
QUANTITE = 2  # Quantité à transférer
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ Stock source : 4 → 2 après finalisation
- ✅ Stock destination : créé avec 2 unités (sans LPN)
- ✅ Pas de LPN généré (stock sans LPN)

---

### Scénario 6 : Test d'Erreur - Stock Insuffisant (MLGL06)

**Configuration** :
```python
ARTICLE_CODEBARRE = "2654048970748"  # MLGL06
EMPLACEMENT_SOURCE = "D-04-02-02"  # 4 unités disponibles
QUANTITE = 10  # ⚠️ Quantité supérieure au stock disponible
```

**Résultat attendu** :
- ❌ Erreur 400 : `STOCK_INSUFFISANT`
- ❌ Message : "Quantité disponible insuffisante pour transfert"
- ❌ Détails : quantite_disponible_pour_transfert = 4
- ❌ Suggestion : "Quantité maximale transférable : 4"

---

### Scénario 7 : Test d'Annulation

**Configuration** :
```python
ARTICLE_CODEBARRE = "6647581811113"  # MESP08
EMPLACEMENT_SOURCE = "E-01-03-00"  # 100 unités disponibles
QUANTITE = 30
# Créer le transfert puis l'annuler
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ 30 unités réservées
- ✅ Annulation réussie
- ✅ Réservation libérée (`quantite_reserver_transfert` revient à 0)
- ✅ Statut transfert : "Annuler"

---

## 🔄 Workflow Complet de Test

### Étape 1 : Préparation
```python
# Vérifier que les données existent
article = Article.objects.get(cod_bar1="6647581811113")
emp_source = Emplacement.objects.get(reference_emplacement="E-01-03-00")
emp_dest = Emplacement.objects.get(reference_emplacement="A-02-02-02")
stock = Stock.objects.get(
    reference_article=article,
    reference_emplacement=emp_source,
    quantiter_dispo__gt=0
)
```

### Étape 2 : Authentification
```python
user = User.objects.get(username='userpda')
refresh = RefreshToken.for_user(user)
client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
```

### Étape 3 : GET - Détails Article
```python
response = client.get(
    '/mobile/transfert/article/',
    {'cod_barre': '6647581811113'},
    format='json'
)
# Vérifier : response.status_code == 200
# Vérifier : E-01-03-00 dans la liste des emplacements
```

### Étape 4 : POST - Créer Transfert
```python
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'creer',
        'cod_barre': '6647581811113',
        'emplacement_source': 'E-01-03-00',
        'quantite': 20
    },
    format='json'
)
# Vérifier : response.status_code == 201
# Vérifier : quantite_reserver_transfert augmenté de 20
```

### Étape 5 : POST - Finaliser Transfert
```python
transfert_id = response.json()['transfert']['id']
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'finaliser',
        'transfert_id': transfert_id,
        'emplacement_destination': 'A-02-02-02'
    },
    format='json'
)
# Vérifier : response.status_code == 200
# Vérifier : stock source diminué de 20
# Vérifier : stock destination créé/augmenté de 20
```

---

## 📝 Checklist de Tests

### Tests Fonctionnels
- [ ] Transfert article simple (Scénario 1 - MESP08)
- [ ] Transfert article avec LPN (Scénario 2 - 705328)
- [ ] Transfert LPN complet (Scénario 3)
- [ ] Transfert article avec plusieurs lots (Scénario 4 - T0392-0085)
- [ ] Transfert article sans LPN (Scénario 5 - MLGL06)
- [ ] Annulation de transfert (Scénario 7)

### Tests d'Erreurs
- [ ] Stock insuffisant (Scénario 6 - MLGL06)
- [ ] Article inexistant
- [ ] Emplacement destination bloqué
- [ ] Zone incompatible
- [ ] Capacité insuffisante
- [ ] Transfert expiré (attendre 30 minutes)

### Tests de Validation
- [ ] Réservation correcte lors de la création
- [ ] Libération de réservation lors de la finalisation
- [ ] Libération de réservation lors de l'annulation
- [ ] Cohérence des stocks (total conservé)
- [ ] MouvementStock créé et lié
- [ ] Traçabilité utilisateur
- [ ] Gestion des LPN (conservation ou génération)

---

## 🚀 Exécution Rapide

### Test Rapide (Scénario 1)
```python
# Dans le shell Django
exec(open('tests_transfert_mobile/run_test_transfert_mobile_santoy.py', encoding='utf-8').read())
```

### Test Direct
```powershell
python tests_transfert_mobile/run_test_transfert_mobile_santoy.py
```

---

## 📌 Notes Spécifiques SANTOY

- **Articles avec LPN** : MESP08, 705328, T0392-0085 (2 emplacements)
- **Article sans LPN** : MLGL06
- **Emplacements utilisés** : E-01-03-00, E-01-03-01, A-02-02-02, D-04-02-02
- **LPN partagés** : LPN-20251209-00001 contient MESP08 et T0392-0085 à E-01-03-00
- **Stock faible** : MLGL06 n'a que 4 unités (test de limite)

---

**Document généré le** : 2024  
**Version** : 1.0  
**Basé sur** : Données réelles de stock SANTOY du système

