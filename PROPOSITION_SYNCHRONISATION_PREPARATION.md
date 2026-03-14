# Proposition : Synchronisation Detail_commandeMobile ↔ Preparation

## Analyse de la situation actuelle

### Sur le web
Lors de la validation/clôture d'une préparation sur le web, les actions suivantes sont effectuées :

1. **Mise à jour de `Preparation`** :
   - `quantite_preparer` est mis à jour
   - `ecart = quantite_preparer - quantite_prevue` est calculé
   - `statut_preparation` passe à 'PREPARER'
   - `date_statut_preparer` est mis à jour

2. **Mise à jour du stock** (lors de la clôture de la préparation) :
   - `stock.quantite_reserver -= quantite_prevue`
   - `stock.quantiter_dispo += quantite_prevue - quantite_preparer`

3. **Mise à jour de `ListCommande`** (lors de la clôture de la préparation) :
   - `quantite_preparer += preparation.quantite_preparer`
   - `ecart += preparation.quantite_preparer`
   - `statut_article = 'Preparer'`

4. **Création de `MouvementStock`** (lors de la clôture de la préparation) :
   - Type : 'SORTIE'
   - Quantité : `preparation.quantite_preparer`
   - Emplacement : `preparation.reference_emplacement`

### Actuellement sur mobile
Dans `ClotureToDetailCommandeAPIView`, seule la mise à jour de `Detail_commandeMobile` est effectuée. **Il manque la synchronisation avec `Preparation`**.

### Important : Séparation des responsabilités
- **Mobile** : Synchronise uniquement les lignes de préparation (quantité, statut, écart)
- **Web** : Gère la mise à jour du stock et la création des mouvements de stock lors de la clôture de la préparation

## Solution proposée

### 1. Trouver le `Preparation` correspondant

Le lien entre `Detail_commandeMobile` et `Preparation` se fait via :
- `Detail_commandeMobile.reference_article` = `Preparation.reference_detail_commande.reference_article`
- `Detail_commandeMobile.reference_emplacement` = `Preparation.reference_emplacement`
- `Detail_commandeMobile.commande.reference_commande` = `Preparation.reference_commande.n_commande`

**Code pour trouver le Preparation :**
```python
from commande.models import Preparation

# Trouver le Preparation correspondant
preparation = Preparation.objects.filter(
    reference_commande__n_commande=detail_commande.commande.reference_commande,
    reference_detail_commande__reference_article=detail_commande.reference_article,
    reference_emplacement=detail_commande.reference_emplacement,
    statut_preparation='PREPARATION'  # Seulement les préparations en cours
).first()
```

### 2. Modifications à apporter à `ClotureToDetailCommandeAPIView`

#### Imports nécessaires
```python
from commande.models import Preparation
from django.db import transaction
import logging
```

#### Logique de synchronisation

**Étape 1 : Mettre à jour `Detail_commandeMobile`** (déjà fait)
```python
detail_commande.quantite_preparer = qte
detail_commande.statut_detail_commande = 'Preparer'
detail_commande.date_statut_preparer = timezone.now()
detail_commande.user_pda = user
detail_commande.save()
```

**Étape 2 : Trouver et mettre à jour `Preparation`**
```python
# Trouver le Preparation correspondant
preparation = Preparation.objects.filter(
    reference_commande__n_commande=detail_commande.commande.reference_commande,
    reference_detail_commande__reference_article=detail_commande.reference_article,
    reference_emplacement=detail_commande.reference_emplacement,
    statut_preparation='PREPARATION'
).first()

if preparation:
    # Mettre à jour Preparation
    preparation.quantite_preparer = qte
    preparation.ecart = qte - preparation.quantite_prevue
    preparation.statut_preparation = 'PREPARER'
    preparation.date_statut_preparer = timezone.now()
    preparation.save()
```

**Étape 3 : Synchronisation terminée**

**Note importante** : La mise à jour du stock, de `ListCommande` et la création du `MouvementStock` sont gérées uniquement depuis le web lors de la clôture de la préparation (bouton "Clôturer préparation" sur le web). Le mobile ne fait que synchroniser les lignes de préparation.

### 3. Gestion des erreurs

- Si `preparation` n'est pas trouvé : Logger un avertissement mais continuer (la tâche mobile est quand même clôturée)
- Utiliser `transaction.atomic()` pour garantir la cohérence des données
