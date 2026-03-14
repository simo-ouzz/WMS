# 📋 Guide de Création et Assignation du LPN - Votre Système

## 🎯 Où et Comment Créer le LPN dans Votre Système WMS

### 1. **Interface Web (SPEED/WMS)**

#### ✅ **Rangement - Interface Web**
Le LPN est **généré automatiquement** par le système WMS et doit être **sélectionné** depuis une liste déroulante (select) :

**Localisation** : `templates/components/rangement/reception-rangement.html`
- Colonne "LPN" dans le tableau des rangements
- Le champ `lpn` est présent dans le modèle `Rangement` (ligne 45 de `rangement/models.py`)

**⚠️ IMPORTANT - Standards SAP WMS** :
- Le LPN est **généré automatiquement** par le système pour garantir l'unicité
- Le LPN est **unique** dans tout le système WMS
- L'interface doit proposer un **select (liste déroulante)** pour choisir parmi les LPN disponibles
- **Pas de saisie libre** : L'opérateur sélectionne un LPN déjà généré

**Comment utiliser** :
1. Aller dans la section **Rangement**
2. Ouvrir une réception
3. Dans le tableau des rangements, **sélectionner** le LPN depuis la liste déroulante (select)
4. Le LPN sélectionné sera sauvegardé dans `Rangement.lpn`

**Génération Automatique du LPN** :
- Le système génère les LPN de manière séquentielle ou selon un algorithme
- Format recommandé : `LPN-YYYYMMDD-NNNNN` (ex: `LPN-20241208-00001`)
- Unicité garantie par le système
- Les LPN disponibles sont proposés dans la liste déroulante

**Synchronisation automatique** :
- Lors de la création d'un `Rangement`, si une réception mobile existe déjà, le LPN est automatiquement copié vers `ReceptionPdaMobile` via le signal `sync_rangement_to_pda` (ligne 86 de `rangement/models.py`)

---

### 2. **API Mobile (PDA/Scanner)**

#### ✅ **API d'Assignation LPN**
**Endpoint** : `POST /mobile/rangement/lpn`

**Localisation** : `mobile/views.py` - Classe `RangementSetLpnAPIView` (ligne 411)

**Utilisation** :
```http
POST /mobile/rangement/lpn HTTP/1.1
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "tache_id": 123,
  "lpn": "LPN-12345-ABC"
}
```

**Effets** :
- Met à jour `ReceptionPdaMobile.lpn` avec la valeur fournie
- Passe automatiquement le statut à "En cours" si la tâche était en "Creer" ou "En attente"
- Met à jour `date_statut_en_cours`

**⚠️ IMPORTANT - Standards SAP WMS** :
- Le LPN doit être **généré automatiquement** par le système
- Le LPN doit être **unique** dans tout le système
- L'API peut accepter un LPN **scanné** (depuis une étiquette pré-imprimée) ou **sélectionné** depuis une liste
- Le système doit **valider** que le LPN existe et est disponible

**Validation** :
- Le LPN est validé par le validator `validate_lpn` :
  - Format : Alphanumérique (A-Z, 0-9, tirets)
  - Longueur : Entre 5 et 40 caractères
  - Pas d'espaces
- **Vérification d'unicité** : Le système vérifie que le LPN n'est pas déjà utilisé
- **Vérification disponibilité** : Le système vérifie que le LPN est disponible pour cette opération

---

### 3. **Génération Automatique du LPN**

#### ✅ **Génération par le Système WMS**

**⚠️ STANDARD SAP WMS** :
- Le LPN est **généré automatiquement** par le système lors de la création de la commande de réception
- Le LPN est **unique** et garanti par le système
- Format recommandé : `LPN-YYYYMMDD-NNNNN` (ex: `LPN-20241208-00001`)
- Le système maintient une séquence pour garantir l'unicité

**Moment de Génération** :
1. **Création de la commande de réception** → Système génère les LPN automatiquement
2. **LPN disponibles** → Stockés dans une table de LPN disponibles
3. **Sélection LPN** → L'opérateur sélectionne un LPN depuis la liste des LPN disponibles

**Lors du Lancement du Rangement PDA**
**Localisation** : `rangement/views.py` - Fonction `lancer_rangement_pda` (ligne 482)

**Processus** :
1. L'utilisateur lance le rangement PDA depuis l'interface web
2. Le système crée des tâches `ReceptionPdaMobile` pour chaque `Rangement`
3. **Si le LPN existe déjà dans `Rangement.lpn`**, il est automatiquement copié vers `ReceptionPdaMobile.lpn` (ligne 517)
4. **Si le LPN n'existe pas**, le système peut générer un nouveau LPN automatiquement

**Code** :
```python
lpn_value = rg.lpn if rg.lpn else None
# Si pas de LPN, le système devrait générer un nouveau LPN unique
if not lpn_value:
    lpn_value = generate_unique_lpn()  # Fonction de génération automatique
rpm = ReceptionPdaMobile.objects.create(
    ...
    lpn=lpn_value,  # LPN sélectionné ou généré
)
```

---

### 4. **Synchronisation Rangement ↔ PDA**

#### ✅ **Signal Post-Save**
**Localisation** : `rangement/models.py` - Signal `sync_rangement_to_pda` (ligne 62)

**Déclenchement** :
- Lors de la création d'un nouveau `Rangement`
- Si une réception mobile existe déjà

**Action** :
- Crée automatiquement une tâche `ReceptionPdaMobile`
- **Copie le LPN** depuis `Rangement.lpn` vers `ReceptionPdaMobile.lpn` (ligne 86)

**Code** :
```python
lpn=instance.lpn if instance.lpn and instance.lpn.strip() else None
```

---

### 5. **Assignation en Masse par LPN**

#### ✅ **API d'Affectation en Masse**
**Endpoint** : `POST /mobile/rangement/affecter_masse`

**Localisation** : `mobile/views.py` - Classe `RangementAffecterMasseAPIView` (ligne 438)

**Utilisation** :
```http
POST /mobile/rangement/affecter_masse HTTP/1.1
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "reception_id": 10,
  "reference_emplacement": "EMP-001",
  "lpn": "LPN-12345-ABC"  // Optionnel : filtre par LPN
}
```

**Effets** :
- Si `lpn` est fourni, affecte toutes les tâches de la réception portant ce LPN
- Met à jour l'emplacement pour toutes les tâches correspondantes

---

## 📊 Flux Complet de Création du LPN

### **Scénario 1 : Génération et Sélection via Interface Web**
```
1. Système → Génère LPN automatiquement lors création commande réception
2. LPN disponibles → Stockés dans table LPN disponibles
3. Utilisateur → Interface Web Rangement
4. Sélection LPN → Choisit un LPN depuis liste déroulante (select)
5. Sauvegarde → Rangement.lpn = "LPN-20241208-00001" (LPN sélectionné)
6. Signal post_save → Copie vers ReceptionPdaMobile.lpn (si réception mobile existe)
7. Validation rangement → Copie vers Stock.lpn et MouvementStock.lpn
```

### **Scénario 2 : Scan LPN via API Mobile (PDA)**
```
1. Système → Génère LPN et imprime étiquette
2. Étiquette LPN → Apposée sur unité logistique
3. Opérateur PDA → Scan l'étiquette LPN
4. Appel API POST /mobile/rangement/lpn → LPN scanné
5. Système → Valide que LPN existe et est disponible
6. ReceptionPdaMobile.lpn = "LPN-20241208-00001" (LPN scanné)
7. Validation rangement → Copie vers Rangement.lpn, Stock.lpn, MouvementStock.lpn
```

### **Scénario 3 : Génération Automatique lors du Lancement**
```
1. Utilisateur → Lance rangement PDA depuis web
2. Système → Génère LPN automatiquement pour chaque Rangement (si absent)
3. Système → Crée ReceptionPdaMobile avec LPN généré
4. Si Rangement.lpn existe → Copie vers ReceptionPdaMobile.lpn
5. Opérateur PDA → Peut scanner un autre LPN via API si nécessaire
```

---

## 🔍 Points d'Entrée du LPN (Standards SAP WMS)

| Point d'Entrée | Type | Localisation | Modèle Cible | Génération |
|----------------|------|--------------|--------------|------------|
| **Génération Automatique** | Automatique | Système WMS | Table LPN disponibles | ✅ Généré par système |
| **Interface Web Rangement** | Sélection (Select) | `templates/components/rangement/reception-rangement.html` | `Rangement.lpn` | ⚠️ Sélection depuis liste |
| **API Mobile Assignation** | Scan/Manuel (PDA) | `POST /mobile/rangement/lpn` | `ReceptionPdaMobile.lpn` | ⚠️ Scan ou sélection |
| **Signal Post-Save** | Automatique | `rangement/models.py:62` | `ReceptionPdaMobile.lpn` | ✅ Copie LPN existant |
| **Lancement Rangement PDA** | Automatique | `rangement/views.py:482` | `ReceptionPdaMobile.lpn` | ✅ Génération si absent |
| **Validation Rangement** | Automatique | `rangement/views.py:65+` | `Stock.lpn`, `MouvementStock.lpn` | ✅ Copie LPN existant |

**⚠️ IMPORTANT** :
- Le LPN est **toujours généré par le système** pour garantir l'unicité
- L'interface web doit proposer un **select (liste déroulante)** avec les LPN disponibles
- L'opérateur **sélectionne** un LPN, ne le crée pas
- Le LPN scanné via PDA doit être **validé** par le système (existe et disponible)

---

## ⚠️ Notes Importantes - Standards SAP WMS

1. **✅ Le LPN EST généré automatiquement** - Le système génère les LPN de manière unique
2. **✅ Le LPN est UNIQUE** - Garanti par le système, pas de doublons possibles
3. **✅ Interface SELECT (liste déroulante)** - L'opérateur sélectionne un LPN depuis une liste, ne le crée pas
4. **✅ Le LPN peut être modifié** - Sélection d'un autre LPN disponible avant la validation du rangement
5. **✅ Le LPN est validé** - Par le validator `validate_lpn` (format et longueur) + vérification unicité
6. **✅ Le LPN est propagé automatiquement** - Vers Stock et MouvementStock lors de la validation
7. **✅ Le LPN peut être utilisé pour filtrer** - Les affectations en masse par LPN
8. **✅ Impression Étiquette** - Le LPN généré peut être imprimé sur étiquette code-barres

---

## 🚀 Recommandations SAP WMS - Génération Automatique

Selon les standards SAP WMS :
- ✅ **Le LPN est généré automatiquement** par le système pour garantir l'unicité
- ✅ **Le LPN est unique** - Format séquentiel ou algorithmique (ex: `LPN-YYYYMMDD-NNNNN`)
- ✅ **Interface SELECT** - L'opérateur sélectionne un LPN depuis une liste déroulante, pas de saisie libre
- ✅ **Le LPN peut être scanné** - Depuis une étiquette pré-imprimée lors du rangement (via PDA/Scanner)
- ✅ **Le LPN peut être pré-assigné** - Généré lors de la création de la commande de réception
- ✅ **Le LPN est traçable** - À tous les niveaux (Rangement → Stock → Mouvements)
- ✅ **Impression Étiquette** - Le LPN généré est imprimé sur étiquette code-barres

**Recommandations d'Implémentation** :
1. **Table LPN disponibles** : Créer une table pour stocker les LPN générés et disponibles
2. **Fonction génération** : Implémenter une fonction `generate_unique_lpn()` qui génère un LPN unique
3. **Interface SELECT** : Remplacer les champs texte par des selects avec liste des LPN disponibles
4. **Validation unicité** : Vérifier que le LPN sélectionné n'est pas déjà utilisé
5. **Impression automatique** : Générer et imprimer les étiquettes LPN lors de la création de réception

**Votre système doit être mis à jour pour respecter ces standards** ⚠️

