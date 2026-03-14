# 🔍 Erreurs Identifiées dans le Cahier des Charges - Transfert Mobile

## 📋 Résumé

Plusieurs incohérences ont été identifiées entre le cahier des charges et l'implémentation réelle du code. Voici la liste complète des erreurs à corriger.

---

## ❌ ERREUR 1 : Paramètre GET Article

### Dans le Cahier des Charges (Ligne 275-277)
```json
GET /api/mobile/transfert/article/
Query Parameters:
codebarres: string (required) - Code-barres de l'article
```

### Dans le Code Réel (mobile/views.py:1464)
```python
cod_barre = request.query_params.get('cod_barre')
```

**✅ CORRECTION** : Le paramètre doit être `cod_barre` et non `codebarres`

---

## ❌ ERREUR 2 : Paramètre POST Finaliser Article

### Dans le Cahier des Charges (Ligne 379-384)
```json
POST /api/mobile/transfert/article/
{
  "action": "finaliser",
  "transfert_id": 789,
  "emplacement_destination": "B-02-03",  ❌ ERREUR
  "generer_nouveau_lpn": false
}
```

### Dans le Code Réel (mobile/views.py:1762)
```python
emplacement_dest = request.data.get('emplacement_dest')
```

**✅ CORRECTION** : Le paramètre doit être `emplacement_dest` et non `emplacement_destination`

---

## ❌ ERREUR 3 : Paramètre GET LPN

### Dans le Cahier des Charges (Ligne 435-437)
```json
GET /api/mobile/transfert/lpn/
Query Parameters:
codebarres: string (required) - Code-barres de la LPN  ❌ ERREUR
```

### Dans le Code Réel (mobile/views.py:1957)
```python
lpn = request.query_params.get('lpn')
```

**✅ CORRECTION** : Le paramètre doit être `lpn` et non `codebarres`

---

## ❌ ERREUR 4 : Paramètre POST Créer LPN

### Dans le Cahier des Charges (Ligne 470-477)
```json
POST /api/mobile/transfert/lpn/
{
  "action": "creer",
  "codebarres_lpn": "LPN-001",  ❌ ERREUR
  "emplacement_source": "A-01-01",
  "observation": "Transfert LPN complet"
}
```

### Dans le Code Réel (mobile/views.py:2032)
```python
lpn = request.data.get('lpn')
```

**✅ CORRECTION** : Le paramètre doit être `lpn` et non `codebarres_lpn`

---

## ❌ ERREUR 5 : Paramètre POST Finaliser LPN

### Dans le Cahier des Charges (Ligne 502-508)
```json
POST /api/mobile/transfert/lpn/
{
  "action": "finaliser",
  "transfert_id": 790,
  "emplacement_destination": "B-02-03"  ❌ ERREUR
}
```

### Dans le Code Réel (mobile/views.py:2225)
```python
emplacement_dest = request.data.get('emplacement_dest')
```

**✅ CORRECTION** : Le paramètre doit être `emplacement_dest` et non `emplacement_destination`

---

## ❌ ERREUR 6 : Exemples d'Utilisation - Scénario 1

### Dans le Cahier des Charges (Ligne 636-639)
```http
GET /api/mobile/transfert/article/?codebarres=1234567890123  ❌ ERREUR
```

**✅ CORRECTION** : 
```http
GET /api/mobile/transfert/article/?cod_barre=1234567890123
```

---

## ❌ ERREUR 7 : Exemples d'Utilisation - Scénario 1 (Finalisation)

### Dans le Cahier des Charges (Ligne 684-694)
```json
{
  "action": "finaliser",
  "transfert_id": 789,
  "emplacement_destination": "B-02-03"  ❌ ERREUR
}
```

**✅ CORRECTION** :
```json
{
  "action": "finaliser",
  "transfert_id": 789,
  "emplacement_dest": "B-02-03"
}
```

---

## ❌ ERREUR 8 : Exemples d'Utilisation - Scénario 2 (LPN)

### Dans le Cahier des Charges (Ligne 712-721)
```json
{
  "action": "creer",
  "codebarres_lpn": "LPN-001",  ❌ ERREUR
  "emplacement_source": "A-01-01"
}
```

**✅ CORRECTION** :
```json
{
  "action": "creer",
  "lpn": "LPN-001",
  "emplacement_source": "A-01-01"
}
```

---

## ❌ ERREUR 9 : Exemples d'Utilisation - Scénario 2 (Finalisation LPN)

### Dans le Cahier des Charges (Ligne 725-734)
```json
{
  "action": "finaliser",
  "transfert_id": 790,
  "emplacement_destination": "B-02-03"  ❌ ERREUR
}
```

**✅ CORRECTION** :
```json
{
  "action": "finaliser",
  "transfert_id": 790,
  "emplacement_dest": "B-02-03"
}
```

---

## ❌ ERREUR 10 : Exemples d'Utilisation - Scénario 3 (Conflits)

### Dans le Cahier des Charges (Ligne 773-779)
```json
{
  "action": "creer",
  "codebarres": "1234567890123",  ❌ ERREUR
  "emplacement_source": "A-01-01",
  "quantite": 80
}
```

**✅ CORRECTION** :
```json
{
  "action": "creer",
  "cod_barre": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 80
}
```

---

## ❌ ERREUR 11 : Exemples d'Utilisation - Scénario 4 (Nouveau LPN)

### Dans le Cahier des Charges (Ligne 814-822)
```json
{
  "action": "creer",
  "codebarres": "1234567890123",  ❌ ERREUR
  "emplacement_source": "A-01-01",
  "quantite": 30,
  "generer_nouveau_lpn": true
}
```

**✅ CORRECTION** :
```json
{
  "action": "creer",
  "cod_barre": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 30,
  "generer_nouveau_lpn": true
}
```

---

## 📊 Tableau Récapitulatif des Corrections

| Section | Paramètre Incorrect | Paramètre Correct | Ligne du Cahier |
|---------|---------------------|------------------|-----------------|
| GET Article | `codebarres` | `cod_barre` | 275-277 |
| POST Finaliser Article | `emplacement_destination` | `emplacement_dest` | 379-384 |
| GET LPN | `codebarres` | `lpn` | 435-437 |
| POST Créer LPN | `codebarres_lpn` | `lpn` | 470-477 |
| POST Finaliser LPN | `emplacement_destination` | `emplacement_dest` | 502-508 |
| Exemple Scénario 1 GET | `codebarres` | `cod_barre` | 636-639 |
| Exemple Scénario 1 POST | `emplacement_destination` | `emplacement_dest` | 684-694 |
| Exemple Scénario 2 LPN | `codebarres_lpn` | `lpn` | 712-721 |
| Exemple Scénario 2 Finalisation | `emplacement_destination` | `emplacement_dest` | 725-734 |
| Exemple Scénario 3 | `codebarres` | `cod_barre` | 773-779 |
| Exemple Scénario 4 | `codebarres` | `cod_barre` | 814-822 |

---

## ✅ Recommandations

1. **Uniformiser la nomenclature** : Utiliser `cod_barre` pour les articles et `lpn` pour les LPN
2. **Uniformiser les emplacements** : Utiliser `emplacement_dest` partout (plus court et cohérent)
3. **Mettre à jour tous les exemples** : Corriger tous les exemples d'utilisation dans le document
4. **Vérifier la cohérence** : S'assurer que tous les paramètres correspondent au code réel

---

## 🔧 Actions à Prendre

1. ✅ Corriger toutes les occurrences de `codebarres` → `cod_barre` (pour articles)
2. ✅ Corriger toutes les occurrences de `codebarres_lpn` → `lpn` (pour LPN)
3. ✅ Corriger toutes les occurrences de `emplacement_destination` → `emplacement_dest`
4. ✅ Mettre à jour tous les exemples d'utilisation
5. ✅ Vérifier la cohérence avec le code source

---

**Date de vérification** : 2025-12-12  
**Fichier vérifié** : `CAHIER_CHARGES_TRANSFERT_MOBILE.md`  
**Code source de référence** : `mobile/views.py` (TransfertArticleMobileAPIView, TransfertLpnMobileAPIView)

