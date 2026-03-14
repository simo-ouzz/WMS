# Scénarios de Test - Transfert Mobile

**Basé sur les données réelles de stock**

---

## 📊 Données de Stock Disponibles

| Reference Article | Désignation | Code-barres | Qte dispo | Qte reserver | Total | Emplacement | STATUT | LPN | Transfert Possible |
|-------------------|-------------|-------------|-----------|--------------|-------|-------------|--------|-----|---------------------|
| PDATesting-04 | Test Article 4 - Spare Part | 3700100000049 | 990 | 0 | 990 | EMP003 | ACTIVER | LPN-20251212-00002 | ✅ Oui |
| PDATesting-03 | Test Article 3 - Traceable | 3700100000032 | 983 | 0 | 983 | EMP003 | LPN-20251212-00002 | ACTIVER | ✅ Oui |
| PDATesting-02 | Test Article 2 - Heavy | 3700100000025 | 980 | 0 | 980 | EMP006 | LPN-20251212-00001 | ACTIVER | ✅ Oui |
| PDATesting-01 | Test Article 1 for PDA | 3700100000018 | 970 | 30 | 1000 | EMP001 | - | BLOQUER | ❌ Non (emplacement bloqué) |
| PDATesting-04 | Test Article 4 - Spare Part | 3700100000049 | 0 | 10 | 10 | EMP003 | - | ACTIVER | ⚠️ Stock réservé |
| PDATesting-02 | Test Article 2 - Heavy | 3700100000025 | 0 | 10 | 10 | EMP002 | - | ACTIVER | ⚠️ Stock réservé |
| PDATesting-03 | Test Article 3 - Traceable | 3700100000032 | 0 | 17 | 17 | EMP003 | - | ACTIVER | ⚠️ Stock réservé |

---

## 🎯 Scénarios de Test Recommandés

### Scénario 1 : Transfert Article Simple (Recommandé pour débuter)

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000049"  # PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # 990 unités disponibles
EMPLACEMENT_DEST = "EMP002"  # Emplacement destination (ACTIVER)
QUANTITE = 50  # Quantité à transférer
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ 50 unités réservées (`quantite_reserver_transfert = 50`)
- ✅ Stock source : 990 → 940 après finalisation
- ✅ Stock destination : créé avec 50 unités
- ✅ MouvementStock créé et lié au transfert

---

### Scénario 2 : Transfert Article avec LPN

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000032"  # PDATesting-03
EMPLACEMENT_SOURCE = "EMP003"  # 983 unités disponibles (LPN-20251212-00002)
EMPLACEMENT_DEST = "EMP002"  # Emplacement destination
QUANTITE = 100  # Quantité à transférer
GENERER_NOUVEAU_LPN = False  # Conserver le même LPN
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ LPN conservé : LPN-20251212-00002
- ✅ Stock source : 983 → 883 après finalisation
- ✅ Stock destination : créé avec 100 unités et LPN-20251212-00002

---

### Scénario 3 : Transfert LPN Complet

**Configuration** :
```python
LPN = "LPN-20251212-00002"  # Contient PDATesting-04 et PDATesting-03
EMPLACEMENT_SOURCE = "EMP003"
EMPLACEMENT_DEST = "EMP002"
```

**Résultat attendu** :
- ✅ Transfert LPN créé avec succès
- ✅ Tous les articles de la LPN transférés
- ✅ LPN déplacé vers EMP002
- ✅ Stock source vidé (quantiter_dispo = 0)
- ✅ Stock destination créé pour chaque article

---

### Scénario 4 : Test d'Erreur - Emplacement Bloqué

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000018"  # PDATesting-01
EMPLACEMENT_SOURCE = "EMP001"  # ⚠️ BLOQUER
EMPLACEMENT_DEST = "EMP002"
QUANTITE = 50
```

**Résultat attendu** :
- ❌ Erreur 400 : `EMPLACEMENT_BLOQUE`
- ❌ Message : "Emplacement source bloqué"
- ❌ Aucun transfert créé

---

### Scénario 5 : Test d'Erreur - Stock Insuffisant

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000049"  # PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # 990 unités disponibles
QUANTITE = 1000  # ⚠️ Quantité supérieure au stock disponible
```

**Résultat attendu** :
- ❌ Erreur 400 : `STOCK_INSUFFISANT`
- ❌ Message : "Quantité disponible insuffisante pour transfert"
- ❌ Détails : quantite_disponible_pour_transfert = 990
- ❌ Suggestion : "Quantité maximale transférable : 990"

---

### Scénario 6 : Test d'Annulation

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000025"  # PDATesting-02
EMPLACEMENT_SOURCE = "EMP006"  # 980 unités disponibles
QUANTITE = 100
# Créer le transfert puis l'annuler
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ 100 unités réservées
- ✅ Annulation réussie
- ✅ Réservation libérée (`quantite_reserver_transfert` revient à 0)
- ✅ Statut transfert : "Annuler"

---

### Scénario 7 : Test de Transfert Partiel avec Nouveau LPN

**Configuration** :
```python
ARTICLE_CODEBARRE = "3700100000049"  # PDATesting-04
EMPLACEMENT_SOURCE = "EMP003"  # 990 unités disponibles (LPN-20251212-00002)
EMPLACEMENT_DEST = "EMP002"
QUANTITE = 200  # Transfert partiel
GENERER_NOUVEAU_LPN = True  # Générer un nouveau LPN
```

**Résultat attendu** :
- ✅ Transfert créé avec succès
- ✅ Nouveau LPN généré pour la partie transférée
- ✅ Stock source : 990 → 790 (LPN-20251212-00002 conservé)
- ✅ Stock destination : 200 unités avec nouveau LPN

---

## 🔄 Workflow Complet de Test

### Étape 1 : Préparation
```python
# Vérifier que les données existent
article = Article.objects.get(cod_bar1="3700100000049")
emp_source = Emplacement.objects.get(reference_emplacement="EMP003")
emp_dest = Emplacement.objects.get(reference_emplacement="EMP002")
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
    {'cod_barre': '3700100000049'},
    format='json'
)
# Vérifier : response.status_code == 200
# Vérifier : EMP003 dans la liste des emplacements
```

### Étape 4 : POST - Créer Transfert
```python
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'creer',
        'cod_barre': '3700100000049',
        'emplacement_source': 'EMP003',
        'quantite': 50
    },
    format='json'
)
# Vérifier : response.status_code == 201
# Vérifier : quantite_reserver_transfert augmenté de 50
```

### Étape 5 : POST - Finaliser Transfert
```python
transfert_id = response.json()['transfert']['id']
response = client.post(
    '/mobile/transfert/article/',
    {
        'action': 'finaliser',
        'transfert_id': transfert_id,
        'emplacement_destination': 'EMP002'
    },
    format='json'
)
# Vérifier : response.status_code == 200
# Vérifier : stock source diminué de 50
# Vérifier : stock destination créé/augmenté de 50
```

---

## 📝 Checklist de Tests

### Tests Fonctionnels
- [ ] Transfert article simple (Scénario 1)
- [ ] Transfert article avec LPN (Scénario 2)
- [ ] Transfert LPN complet (Scénario 3)
- [ ] Transfert partiel avec nouveau LPN (Scénario 7)
- [ ] Annulation de transfert (Scénario 6)

### Tests d'Erreurs
- [ ] Emplacement source bloqué (Scénario 4)
- [ ] Stock insuffisant (Scénario 5)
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

---

## 🚀 Exécution Rapide

### Test Rapide (Scénario 1)
```python
# Dans le shell Django
exec(open('test_transfert_mobile_pda.py', encoding='utf-8').read())
```

### Test Direct
```powershell
python run_test_transfert_mobile.py
```

---

**Document généré le** : 2024  
**Version** : 1.0  
**Basé sur** : Données réelles de stock du système

