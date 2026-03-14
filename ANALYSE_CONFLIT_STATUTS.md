# Analyse des Conflits entre "En attente" et "En cours"

## 🔍 Problèmes Identifiés

### 1. **ReceptionMobile - Incohérence dans LancerReceptionAPIView**

**Problème :**
```python
# Ligne 131-135 dans mobile/views.py
if reception.statut_reception_pda == "Creer" and not reception.date_statut_en_attente:
    reception.date_statut_en_attente = timezone.now()  # ❌ Met la date mais pas le statut

reception.statut_reception_pda = "En cours"  # ❌ Saute directement à "En cours"
reception.date_statut_en_cours = timezone.now()
```

**Conflit :**
- Le code met `date_statut_en_attente` mais ne passe jamais par le statut "En attente"
- Transition directe : `Creer` → `En cours` (saut du statut "En attente")
- La date `date_statut_en_attente` est mise à jour mais le statut ne correspond pas

**Impact :**
- Incohérence entre les dates et les statuts
- Le statut "En attente" existe dans le modèle mais n'est jamais utilisé
- Confusion pour le suivi et les rapports

---

### 2. **ReceptionMobile - Conflit entre Web et PDA**

**Dans `rangement/views.py` (lancer_rangement_pda) :**
```python
# Ligne 428-431
if rec_mobile.statut_reception_pda in (None, 'Creer'):
    rec_mobile.statut_reception_pda = 'En attente'  # ✅ Passe par "En attente"
    rec_mobile.date_statut_en_attente = timezone.now()
```

**Dans `mobile/views.py` (LancerReceptionAPIView) :**
```python
# Ligne 134
reception.statut_reception_pda = "En cours"  # ❌ Saute "En attente"
```

**Conflit :**
- **Web** : `Creer` → `En attente` → (opérateur lance) → `En cours`
- **PDA** : `Creer` → `En cours` (saut de "En attente")
- Deux workflows différents pour le même processus

**Impact :**
- Comportement différent selon l'origine (web vs PDA)
- Si une réception est créée depuis le web (statut "En attente"), puis lancée depuis PDA, elle passe directement à "En cours" sans logique claire

---

### 3. **ReceptionPdaMobile - Incohérence dans les transitions**

**Dans RangementSetSsccAPIView (ligne 316-318) :**
```python
if (tache.statut_rangement_pda or 'Creer') == 'Creer':
    tache.statut_rangement_pda = 'En attente'  # ✅ Passe par "En attente"
    tache.date_statut_en_attente = timezone.now()
```

**Dans RangementAffecterAPIView (ligne 257) :**
```python
tache.statut_rangement_pda = 'En cours'  # ❌ Saute "En attente"
tache.date_statut_en_cours = timezone.now()
```

**Conflit :**
- Affecter un **SSCC** : `Creer` → `En attente`
- Affecter un **emplacement** : `Creer` → `En cours` (ou `En attente` → `En cours` ?)
- Logique incohérente : pourquoi SSCC met "En attente" mais emplacement met "En cours" ?

**Impact :**
- Une ligne peut être en "En attente" (après SSCC) puis passer à "En cours" (après emplacement)
- Mais si on affecte directement un emplacement sans SSCC, on saute "En attente"
- Comportement imprévisible

---

### 4. **ReceptionPdaMobile - Date vs Statut**

**Problème :**
- Les dates `date_statut_en_attente` et `date_statut_en_cours` sont mises à jour
- Mais le statut peut ne pas correspondre à la date
- Exemple : `date_statut_en_attente` remplie mais `statut_rangement_pda = 'En cours'`

---

## 📊 Workflow Actuel (Problématique)

### ReceptionMobile :
```
Web:     Creer → En attente → (opérateur lance) → En cours → Cloturer
PDA:     Creer → En cours → Cloturer  ❌ (saut de "En attente")
```

### ReceptionPdaMobile :
```
Avec SSCC:    Creer → En attente → (affecter emplacement) → En cours → RANGER
Sans SSCC:    Creer → En cours → RANGER  ❌ (saut de "En attente")
```

---

## ✅ Solution Proposée

### 1. **Clarifier la sémantique des statuts**

- **"Creer"** : Réception créée, pas encore prête pour le PDA
- **"En attente"** : Réception prête pour le PDA, en attente que l'opérateur la lance
- **"En cours"** : Réception lancée par l'opérateur, rangement en cours
- **"Cloturer"** : Toutes les lignes sont rangées

### 2. **Workflow unifié pour ReceptionMobile**

```
Creer → En attente → En cours → Cloturer
         (web)      (PDA)      (auto)
```

**Modifications nécessaires :**

1. **Dans `LancerReceptionAPIView` :**
   - Si statut = "Creer" → passer à "En attente" d'abord (ou directement à "En cours" si workflow simplifié)
   - Si statut = "En attente" → passer à "En cours"
   - Toujours mettre les dates correspondantes

2. **Dans `rangement/views.py` (lancer_rangement_pda) :**
   - Garder le passage à "En attente" (cohérent)

### 3. **Workflow unifié pour ReceptionPdaMobile**

```
Creer → En attente → En cours → RANGER
        (SSCC)      (emplacement) (clôture)
```

**Modifications nécessaires :**

1. **Dans `RangementSetSsccAPIView` :**
   - ✅ Déjà correct : passe à "En attente"

2. **Dans `RangementAffecterAPIView` :**
   - Vérifier le statut actuel
   - Si "Creer" → passer à "En attente" puis "En cours"
   - Si "En attente" → passer à "En cours"
   - Toujours mettre les dates correspondantes

---

## 🔧 Corrections Recommandées

### Option A : Workflow avec "En attente" obligatoire

```python
# LancerReceptionAPIView
if reception.statut_reception_pda == "Creer":
    reception.statut_reception_pda = "En attente"
    reception.date_statut_en_attente = timezone.now()
elif reception.statut_reception_pda == "En attente":
    reception.statut_reception_pda = "En cours"
    reception.date_statut_en_cours = timezone.now()
```

### Option B : Workflow simplifié (sans "En attente")

```python
# LancerReceptionAPIView
if reception.statut_reception_pda in ["Creer", "En attente"]:
    reception.statut_reception_pda = "En cours"
    reception.date_statut_en_cours = timezone.now()
    # Ne pas mettre date_statut_en_attente si on saute ce statut
```

### Option C : "En attente" uniquement pour le web

- Web crée en "En attente"
- PDA lance directement en "En cours"
- Mais alors, pourquoi avoir "En attente" dans le modèle ?

---

## 📝 Recommandation Finale

**Option A** semble la plus cohérente :
1. Respecte tous les statuts du modèle
2. Permet un suivi précis des étapes
3. Cohérent entre web et PDA
4. Les dates correspondent toujours aux statuts

**Modifications à faire :**
1. Corriger `LancerReceptionAPIView` pour gérer "En attente"
2. Corriger `RangementAffecterAPIView` pour toujours passer par "En attente" si nécessaire
3. S'assurer que les dates correspondent toujours aux statuts

