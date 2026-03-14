# API Mobile – Préparation de Commandes (PDA)

Documentation API pour l'intégration mobile de la fonctionnalité de préparation de commandes.

## Authentification

Toutes les APIs nécessitent un token JWT dans le header :
```
Authorization: Bearer <access_token>
```

L'utilisateur doit être de type **MOBILE**.

## Base URL

```
https://votre-domaine.com/api
```

## Format des réponses

- **Succès** : Status 200 avec données JSON
- **Erreur** : Status 400/403/404 avec message d'erreur JSON

### Format des erreurs
```json
{
  "error": "Message d'erreur descriptif"
}
```

---

## 1. Lister les commandes disponibles

Récupère la liste de toutes les commandes disponibles pour la préparation (statuts "En attente" et "En cours"). Les commandes clôturées sont exclues.

### Endpoint
```
GET /mobile/commandes/
```

### Réponse (200 OK)
```json
[
  {
    "id": 10,
    "referenceCommande": "CMD-2025-001",
    "statutCommande": "En attente",
    "client": "Client ABC",
    "dateStatutEnAttente": "2025-11-05T09:00:00Z",
    "dateStatutEnCours": null,
    "dateStatutCloturer": null
  },
  {
    "id": 11,
    "referenceCommande": "CMD-2025-002",
    "statutCommande": "En cours",
    "client": "Client XYZ",
    "dateStatutEnAttente": "2025-11-05T08:00:00Z",
    "dateStatutEnCours": "2025-11-05T09:30:00Z",
    "dateStatutCloturer": null
  }
]
```

### Champs de réponse
- `id` : ID de la commande mobile
- `referenceCommande` : Référence de la commande
- `statutCommande` : Statut de la commande ("En attente", "En cours", "Cloturer")
- `client` : Nom du client
- `dateStatutEnAttente` : Date/heure de mise en attente (ISO 8601, null si pas en attente)
- `dateStatutEnCours` : Date/heure de démarrage (ISO 8601, null si pas démarrée)
- `dateStatutCloturer` : Date/heure de clôture (ISO 8601, null si pas clôturée)

### Réponse (204 No Content)
Si aucune commande n'est disponible :
```json
{
  "message": "Aucune commande disponible."
}
```

### Codes d'erreur
- `403` : Accès non autorisé

---

## 2. Obtenir une commande par ID

Récupère les détails d'une commande spécifique.

### Endpoint
```
GET /mobile/commande/{commande_id}/
```

### Paramètres URL
- `commande_id` (integer, requis) : ID de la commande mobile

### Réponse (200 OK)
```json
{
  "id": 10,
  "referenceCommande": "CMD-2025-001",
  "statutCommande": "En attente",
  "client": "Client ABC",
  "dateStatutEnAttente": "2025-11-05T09:00:00Z",
  "dateStatutEnCours": null,
  "dateStatutCloturer": null
}
```

### Codes d'erreur
- `204` : Commande non trouvée ou clôturée
- `403` : Accès non autorisé

---

## 3. Lancer une commande sur PDA

Démarre une commande sur le PDA. Change le statut de la commande de "En attente" à "En cours". L'opérateur doit lancer la commande avant de pouvoir commencer la préparation.

### Endpoint
```
POST /mobile/commandes/lancer/{commande_id}/
```

### Paramètres URL
- `commande_id` (integer, requis) : ID de la commande mobile

### Réponse (200 OK)
```json
{
  "message": "Commande lancée avec succès",
  "commande": {
    "id": 10,
    "referenceCommande": "CMD-2025-001",
    "statutCommande": "En cours",
    "client": "Client ABC",
    "dateStatutEnAttente": "2025-11-05T09:00:00Z",
    "dateStatutEnCours": "2025-11-05T10:00:00Z",
    "dateStatutCloturer": null
  }
}
```

### Comportement
- Change le statut de la commande de "En attente" à "En cours"
- Met à jour `date_statut_en_cours` avec la date/heure actuelle
- Si la commande est déjà en "En cours", retourne un message de confirmation

### Codes d'erreur
- `400` : 
  - La commande est déjà clôturée
  - Transition de statut invalide
- `404` : Commande non trouvée
- `403` : Accès non autorisé

---

## 4. Lister les tâches de préparation d'une commande

Récupère la liste de toutes les tâches de préparation pour une commande donnée.

### Endpoint
```
GET /mobile/Detailcommandes/{commande_id}/
```

### Paramètres URL
- `commande_id` (integer, requis) : ID de la commande mobile

### Réponse (200 OK)
```json
[
  {
    "id": 123,
    "commande": 10,
    "statutDetailCommande": "En attente",
    "quantiteAPreparer": 24,
    "quantitePreparer": 0,
    "dateStatutEnAttente": "2025-11-05T09:00:00Z",
    "dateStatutEnCours": null,
    "dateStatutPreparer": null,
    "dateStatutCloturer": null,
    "referenceArticle": "ART-0001",
    "familleArticle": "FAM-01",
    "designationArticle": "Désignation article",
    "codBarreArticle": "1234567890123",
    "referenceEmplacement": "EMP-001",
    "nLot": "LOT-ABC",
    "userPda": null
  }
]
```

### Champs de réponse
- `id` : ID de la tâche de préparation
- `commande` : ID de la commande mobile
- `statutDetailCommande` : Statut de la tâche ("En attente", "En cours", "Preparer")
- `quantiteAPreparer` : Quantité à préparer
- `quantitePreparer` : Quantité déjà préparée
- `dateStatutEnAttente` : Date/heure de mise en attente (ISO 8601)
- `dateStatutEnCours` : Date/heure de démarrage (ISO 8601, null si pas démarrée)
- `dateStatutPreparer` : Date/heure de finalisation (ISO 8601, null si pas finalisée)
- `dateStatutCloturer` : Date/heure de clôture (ISO 8601, null si pas clôturée)
- `referenceArticle` : Référence de l'article
- `familleArticle` : Famille de l'article
- `designationArticle` : Désignation de l'article
- `codBarreArticle` : Code-barres de l'article
- `referenceEmplacement` : Emplacement source du stock (déjà déterminé)
- `nLot` : Numéro de lot (si traçabilité requise)
- `userPda` : ID de l'utilisateur PDA assigné (null si non assigné)

### Réponse (204 No Content)
Si aucune tâche n'est disponible :
```json
{
  "message": "Aucune detail commande disponible."
}
```

### Codes d'erreur
- `403` : Accès non autorisé

---

## 5. Démarrer une tâche de préparation (SUPPRIMÉ)

**NOTE IMPORTANTE :** Cette API a été supprimée. Le statut "En cours" n'existe plus pour les tâches de préparation.

**Workflow direct obligatoire :** Validation directe depuis "En attente" vers "Preparer" sans étape intermédiaire.

### Endpoint (DÉSACTIVÉ)
```
POST /mobile/preparation/demarrer/{tache_id}/
```

**Réponse :** 410 Gone (ressource supprimée)

**Utiliser directement :** `POST /mobile/preparation/valider/{tache_id}/` (section 6)

---

## 6. Valider/Clôturer une tâche de préparation

Finalise une tâche de préparation. Change le statut à "Preparer", met à jour la quantité préparée, synchronise avec `Preparation` et déduit le stock.

### Endpoint
```
POST /mobile/preparation/valider/{tache_id}/
```

### Paramètres URL
- `tache_id` (integer, requis) : ID de la tâche de préparation (Detail_commandeMobile)

### Body (JSON)
```json
{
  "quantite_preparer": 24
}
```

### Paramètres
- `quantite_preparer` (integer, requis) : Quantité finale préparée (doit être > 0 et ≤ quantite_a_preparer)

### Réponse (200 OK)
```json
{
  "message": "succès"
}
```

### Comportement
- Met à jour `quantite_preparer` avec la valeur fournie
- Assigne l'utilisateur PDA actuel à la tâche (`user_pda`)
- Change le statut de la tâche de **"En attente"** à **"Preparer"** (transition directe, workflow direct)
- Met à jour `date_statut_preparer` avec la date/heure actuelle
- Synchronise avec `Preparation` (met à jour `quantite_preparer` et `ecart`)
- Déduit le stock de l'emplacement source
- Crée un mouvement de stock de type "SORTIE"
- Si toutes les tâches de la commande sont préparées, clôture automatiquement la commande mobile (statut "Cloturer")

### Codes d'erreur
- `400` : 
  - `quantite_preparer` est requis
  - `quantite_preparer` doit être un entier valide et > 0
  - La quantité préparée dépasse la quantité à préparer
  - La commande n'est pas lancée (statut "En attente" ou "En cours")
  - La tâche n'est pas en statut "En attente" (workflow direct uniquement)
  - Le stock est insuffisant
  - Échec de synchronisation avec `Preparation` après 3 tentatives
  - Transition de statut invalide
- `404` : Tâche non trouvée
- `403` : Accès non autorisé

### Notes importantes
- La synchronisation avec `Preparation` utilise un mécanisme de retry (3 tentatives) pour gérer les conflits de concurrence
- Si la synchronisation échoue, la transaction est annulée (rollback) et aucune modification n'est effectuée
- **WORKFLOW DIRECT OBLIGATOIRE** : La validation doit être effectuée directement depuis "En attente" vers "Preparer" (pas de statut "En cours")
- L'étape "Démarrer tâche" (section 5) a été supprimée - utiliser uniquement la validation directe

---

## Gestion des statuts

### Statuts de la commande (CommandeMobile)
- **En attente** : Commande lancée sur PDA depuis le web, en attente de démarrage par l'opérateur PDA
- **En cours** : Commande en cours de préparation (au moins une tâche préparée)
- **Cloturer** : Toutes les tâches sont terminées (statut "Preparer")

### Statuts d'une tâche (Detail_commandeMobile)
- **En attente** : Tâche créée et assignée, en attente de validation par l'opérateur PDA
- **Preparer** : Tâche terminée (statut final)

**Important** : 
- Le statut "Cloturer" est réservé pour la commande mobile complète, pas pour les tâches individuelles.
- Le statut "En cours" a été supprimé pour les tâches (Detail_commandeMobile). Workflow direct uniquement : "En attente" → "Preparer"

### Transitions de statut automatiques
- Lorsqu'une tâche passe de "En attente" à "Preparer", si la commande est en "En attente", elle passe automatiquement en "En cours"
- Lorsqu'une tâche passe à "Preparer", si toutes les tâches de la commande sont "Preparer", la commande passe automatiquement en "Cloturer"

---

## Notes importantes pour le développeur mobile

### 1. Emplacement fixe
L'emplacement source du stock est **déjà déterminé** lors de la création de la préparation. Il n'y a pas besoin de suggestions ni d'affectation d'emplacement côté PDA. L'emplacement est fourni dans la réponse de l'API de liste des tâches (`referenceEmplacement`).

### 2. Workflow recommandé (WORKFLOW DIRECT)

**Workflow simplifié et recommandé :**

1. **Lister les commandes disponibles** avec `GET /mobile/commandes/`
2. **Lancer la commande** avec `POST /mobile/commandes/lancer/{commande_id}/` si elle est en statut "En attente"
3. **Récupérer les tâches de la commande** avec `GET /mobile/Detailcommandes/{commande_id}/`
4. **Valider DIRECTEMENT chaque tâche** avec `POST /mobile/preparation/valider/{tache_id}/` en fournissant la quantité préparée
   - Transition directe : "En attente" → "Preparer" (sans étape "En cours")
   - Pas besoin d'appeler l'endpoint "Démarrer tâche" (section 5)

**Note :** L'étape "Démarrer tâche" (section 5) est optionnelle et dépréciée. Le workflow direct est plus simple et plus efficace.

### 3. Quantité préparée
La quantité préparée est fournie lors de la validation/clôture de la tâche. Elle doit être :
- Un entier strictement positif (> 0)
- Inférieure ou égale à `quantite_a_preparer`

### 4. Clôture automatique
Lorsqu'une tâche est clôturée, si toutes les tâches de la commande sont préparées, la commande mobile est automatiquement clôturée côté serveur. Pas besoin d'appel API supplémentaire.

### 5. Traçabilité par lot
Si l'article nécessite une traçabilité par lot, le numéro de lot (`nLot`) est fourni dans la liste des tâches. Vérifier que le lot scanné correspond au lot attendu.

### 6. Gestion des erreurs
Toujours vérifier les codes de statut HTTP et afficher les messages d'erreur retournés par l'API pour une meilleure expérience utilisateur. Les erreurs de synchronisation sont automatiquement gérées avec retry, mais peuvent échouer en cas de conflits persistants.

### 7. Synchronisation avec Preparation
La synchronisation entre `Detail_commandeMobile` et `Preparation` est automatique lors de la validation. Le système utilise un mécanisme de retry (3 tentatives) pour gérer les conflits de concurrence. En cas d'échec, la transaction est annulée et aucune modification n'est effectuée.

---

## Exemple de flux complet

```javascript
// 1. Lister les commandes disponibles
GET /mobile/commandes/
// → Retourne la liste des commandes (En attente, En cours)

// 2. Lancer la commande (si elle est en "En attente")
POST /mobile/commandes/lancer/10/
// → Commande passée en "En cours"

// 3. Récupérer les tâches de la commande
GET /mobile/Detailcommandes/10/
// → Retourne la liste des tâches de la commande

// 4. Valider/Clôturer chaque tâche
POST /mobile/preparation/valider/123/
{
  "quantite_preparer": 24
}
// → Tâche passée en "Preparer", stock déduit, synchronisation avec Preparation

// Si toutes les tâches sont préparées, la commande est automatiquement clôturée
```

---

## Endpoints résumés

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/mobile/commandes/` | Lister les commandes disponibles |
| GET | `/mobile/commande/{id}/` | Obtenir une commande par ID |
| POST | `/mobile/commandes/lancer/{id}/` | Lancer une commande (En attente → En cours) |
| GET | `/mobile/Detailcommandes/{id}/` | Lister les tâches d'une commande |
| POST | `/mobile/preparation/valider/{id}/` | **Valider directement une tâche (En attente → Preparer)** |

**Note importante :** L'endpoint `POST /mobile/preparation/demarrer/{id}/` est désactivé et retourne une erreur 410 Gone. Le workflow direct est maintenant obligatoire : validation directe depuis "En attente" vers "Preparer" sans étape intermédiaire "En cours".
