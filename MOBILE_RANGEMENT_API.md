## Spécification API Mobile – Rangement (PDA)

Ce document décrit les échanges côté mobile (PDA) pour la fonctionnalité « Rangement ».
Les routes listées ci‑dessous sont exposées par l’app `mobile` et nécessitent un token JWT (user type MOBILE).

### Authentification JWT
- POST `/mobile/api/token/`
  - Exemple requête:
```http
POST /mobile/api/token/ HTTP/1.1
Content-Type: application/json

{
  "username": "pda_user",
  "password": "secret"
}
```
  - Exemple réponse 200:
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

- POST `/mobile/api/token/refresh/`
  - Exemple requête:
```http
POST /mobile/api/token/refresh/ HTTP/1.1
Content-Type: application/json

{
  "refresh": "<refresh_jwt>"
}
```
  - Exemple réponse 200:
```json
{
  "access": "<nouveau_access_jwt>"
}
```

Inclure le header: `Authorization: Bearer <access>` sur tous les appels suivants.

---

### 1) Lister les tâches de rangement d’une réception
- GET `/mobile/rangement/tasks/{id}/`
  - `id`: identifiant de `ReceptionMobile`
  - Exemple requête:
```http
GET /mobile/rangement/tasks/10/ HTTP/1.1
Authorization: Bearer <access>
```
  - Exemple réponse 200:
```json
[
  {
    "id": 123,
    "reception": 10,
    "statutRangementPda": "En attente",
    "quantiteRanger": 24,
    "dateStatutRanger": null,
    "dateStatutEnAttente": "2025-11-05T09:00:00",
    "dateStatutEnCours": null,
    "dateStatutCloturer": null,
    "referenceArticle": "ART-0001",
    "familleArticle": "FAM-01",
    "designationArticle": "Désignation article",
    "codBarreArticle": "1234567890123",
    "referenceEmplacement": null,
    "suggestionEmplacement": "EMP-001",
    "nLot": "LOT-ABC",
    "userPda": null,
    "createdAt": "2025-11-05T08:55:00",
    "updatedAt": "2025-11-05T08:55:00",
    "lpn": "000123456789012345",
    "suggestions": ["EMP-001", "EMP-010", "EMP-025"]
  }
]
```

Notes:
- Cet endpoint permet de lister les tâches même si la réception n'est pas encore lancée (statut "En attente").
- Les lignes de rangement peuvent avoir le statut "En attente" (c'est normal et attendu).
- Le serveur persiste aussi `suggestionEmplacement` (suggérée) avec la meilleure proposition disponible au moment de l'appel.
- Les champs `nLot` et `lpn` sont renvoyés s'ils existent sur la ligne.
- **Note**: Les opérations de rangement (affecter emplacement, LPN, etc.) nécessitent que la réception soit lancée (statut "En cours").

---

### 1.b) Lister les réceptions disponibles (entêtes)
- GET `/mobile/receptions/`
  - Exemple requête:
```http
GET /mobile/receptions/ HTTP/1.1
Authorization: Bearer <access>
```
  - Exemple réponse 200:
```json
[
  {
    "id": 10,
    "reference_reception": "REC-2025-0001",
    "reference_reception_2": "FOU-REF-01",
    "compte_reception": "12",
    "nom_fournisseur": "FOURNISSEUR A",
    "statut_reception_pda": "En attente",
    "dateReceptionReelle": "2025-11-05T14:32:00"
  }
]
```
  - 204 si aucune réception disponible.
  - Retourne uniquement les réceptions non clôturées (statut != "Cloturer").

---

### 1.c) Lancer une réception (première étape obligatoire)
- POST `/mobile/receptions/lancer/{id}/`
  - `id`: identifiant de `ReceptionMobile`
  - **IMPORTANT**: Cette étape est obligatoire avant de pouvoir commencer le rangement.
  - Exemple requête:
```http
POST /mobile/receptions/lancer/10/ HTTP/1.1
Authorization: Bearer <access>
```
  - Exemple réponse 200:
```json
{
  "message": "Réception lancée avec succès",
  "reception": {
    "id": 10,
    "reference_reception": "REC-2025-0001",
    "reference_reception_2": "FOU-REF-01",
    "compte_reception": "12",
    "nom_fournisseur": "FOURNISSEUR A",
    "statut_reception_pda": "En cours"
  }
}
```
  - Effets côté serveur:
    - Change le statut de la réception à `"En cours"`.
    - Met à jour `date_statut_en_cours`.
    - La réception devient accessible pour les opérations de rangement.
  - 400 si la réception est déjà clôturée.
  - 200 si la réception est déjà en "En cours" (idempotent).

---

### 2) Obtenir des suggestions d’emplacement (à la volée)
- GET `/mobile/rangement/suggestions?reference_article=REF[&n_lot=LOT]`
  - query params:
    - `reference_article` (obligatoire): code article
    - `n_lot` (optionnel): numéro de lot si l’article est traçable par lot
  - Exemple requête (sans lot):
```http
GET /mobile/rangement/suggestions?reference_article=ART-0001 HTTP/1.1
Authorization: Bearer <access>
```
  - Exemple réponse 200:
```json
{
  "suggestions": ["EMP-001", "EMP-010", "EMP-025"]
}
```
  - Exemple requête (avec lot):
```http
GET /mobile/rangement/suggestions?reference_article=ART-0001&n_lot=LOT-ABC HTTP/1.1
Authorization: Bearer <access>
```
  - 400 si `reference_article` manquant, 404 si article introuvable
  - Note: Cet endpoint ne nécessite pas que la réception soit lancée (suggestions indépendantes).

---

### 3) Affecter un emplacement à une tâche
- POST `/mobile/rangement/affecter`
  - body JSON:
    - `tache_id` (obligatoire): id de `ReceptionPdaMobile`
    - `reference_emplacement` (obligatoire): code emplacement cible
  - Exemple requête:
```http
POST /mobile/rangement/affecter HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "tache_id": 123,
  "reference_emplacement": "EMP-001"
}
```
  - Exemple réponse 200:
```json
{ "message": "Emplacement affecté" }
```
  - Effets côté serveur:
    - Met à jour la ligne PDA: `reference_emplacement`, `statut_rangement_pda = "En cours"`, `date_statut_en_cours`.
    - Si le statut était "Creer", passe automatiquement à "En cours".
    - Met à jour/Crée un `Rangement` côté WMS avec `source_rangement = "pda"`, `user_pda`, `date_rangement_pda`.
  - 400 si paramètres manquants, 403 si la réception n'est pas lancée, 404 si tâche/emplacement introuvable

---

### 4) Affecter un LPN à une tâche
- POST `/mobile/rangement/lpn`
  - body JSON:
    - `tache_id` (obligatoire): id de `ReceptionPdaMobile`
    - `lpn` (obligatoire): code LPN (License Plate Number)
  - Exemple requête:
```http
POST /mobile/rangement/lpn HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "tache_id": 123,
  "lpn": "000123456789012345"
}
```
  - Exemple réponse 200:
```json
{ "message": "LPN affecté" }
```
  - Effets côté serveur:
    - Met à jour la ligne PDA: `lpn`, `statut_rangement_pda = "En cours"`, `date_statut_en_cours`.
    - Si le statut était "Creer", passe automatiquement à "En cours".
  - 400 si paramètres manquants, 404 si tâche introuvable, 403 si la réception n'est pas lancée.

---

### 5) Affecter en masse par LPN ou sélection
- POST `/mobile/rangement/affecter_masse`
  - body JSON:
    - `reception_id` (obligatoire): id de `ReceptionMobile`
    - `reference_emplacement` (obligatoire): code emplacement cible
    - `lpn` (optionnel): si fourni, affecte toutes les tâches de la réception portant ce LPN
    - `tache_ids` (optionnel): liste d'ids (ex: `[1,2,3]` ou "1,2,3") à affecter
  - Exemple requête (par LPN):
```http
POST /mobile/rangement/affecter_masse HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "reception_id": 10,
  "reference_emplacement": "EMP-001",
  "lpn": "000123456789012345"
}
```
  - Exemple requête (par sélection):
```http
POST /mobile/rangement/affecter_masse HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "reception_id": 10,
  "reference_emplacement": "EMP-001",
  "tache_ids": [101,102,103]
}
```
  - Exemple réponse 200:
```json
{ "message": "Affectation en masse effectuée", "count": 3 }
```

Effets:
- Met à jour chaque tâche ciblée: `reference_emplacement`, `statut_rangement_pda = "En cours"`, `date_statut_en_cours`.
- Si le statut était "Creer", passe automatiquement à "En cours".
- Met à jour/Crée les enregistrements `Rangement` côté WMS avec `source_rangement = "pda"`.
- 400 si paramètres manquants, 403 si la réception n'est pas lancée, 404 si réception/emplacement introuvable.

---

### 5.b) Comportement LPN multi-lignes (FAQ)
- Un même `lpn` peut être attribué à plusieurs lignes `ReceptionPdaMobile` d'une même `ReceptionMobile`.
- Pour traiter ces lignes ensemble, utilisez `POST /mobile/rangement/affecter_masse` avec `reception_id`, `reference_emplacement` et `lpn`.
- Le filtrage par `lpn` est toujours borné à la réception passée (`reception_id`).
- Si vous voulez cibler uniquement certaines lignes d'un `lpn`, passez aussi `tache_ids`.

Erreurs typiques:
- 400 `tache_ids invalide` si la liste fournie n'est pas un tableau d'ids ou une chaîne « 1,2,3 ».
- 403 `La réception doit être lancée avant de commencer le rangement` si la réception n'est pas en statut "En cours".
- 404 `Réception mobile introuvable` si `reception_id` est inconnu.
- 404 `Emplacement introuvable` si `reference_emplacement` est invalide.

### 6) Marquer une ligne PDA comme rangée (clôture ligne)
- POST `/mobile/cloture_reception/{id}/`
  - `id`: identifiant de `ReceptionPdaMobile`
  - Exemple requête:
```http
POST /mobile/cloture_reception/123/ HTTP/1.1
Authorization: Bearer <access>
```
  - Exemple réponse 200:
```json
{ "message": "succès" }
```
  - Effets:
    - Marque la ligne comme `statut_rangement_pda = "RANGER"` (avec date).
    - Si toutes les lignes de la réception sont `RANGER`, passe l'entête en `Cloturer` (avec date).
  - 400 si paramètres manquants, 404 si tâche introuvable, 403 si la réception n'est pas lancée.

Remarque: la validation finale de stock (création/màj du `Stock` et `MouvementStock`) est réalisée côté back office lors des validations web (`rangement/valider_*`). La sync PDA marque l’avancement et peut déclencher la clôture de la réception mobile.

---

### Sécurité et profils
- Toutes ces routes exigent un utilisateur avec `profile.user_type = "MOBILE"` (permission `MobileUserPermission`).
- Toutes les routes nécessitent un token JWT valide dans le header `Authorization: Bearer <access>`.
- **Protection supplémentaire**: Toutes les opérations de rangement nécessitent que la réception soit lancée (statut "En cours"). Sinon erreur 403 Forbidden.

### Modèles clés (références)
- `ReceptionMobile`: entête de réception sur PDA
- `ReceptionPdaMobile`: lignes/tâches de rangement par article
- `Rangement`: suivi côté WMS (source `web` ou `pda`), sert de pont vers le stock
- `Emplacement`: emplacements actifs (candidats), filtrés par statut `ACTIVER`

### Rappels d'intégration mobile
- Toujours passer le JWT dans le header Authorization.
- **Workflow obligatoire**:
  1. Lister les réceptions disponibles (`GET /mobile/receptions/`)
  2. **Lancer la réception** (`POST /mobile/receptions/lancer/{id}/`) - **OBLIGATOIRE**
  3. Lister les tâches de rangement (`GET /mobile/rangement/tasks/{id}/`)
  4. Optionnellement raffiner les suggestions via `/rangement/suggestions` (ex. après scan code/lot)
  5. Affecter un LPN si nécessaire (`POST /mobile/rangement/lpn`)
  6. Affecter l'emplacement choisi (`POST /mobile/rangement/affecter`)
  7. Une fois rangé physiquement, clôturer la ligne (`POST /mobile/cloture_reception/{id}/`)
- **Sécurité**: Toutes les opérations de rangement nécessitent que la réception soit lancée (statut "En cours"). Sinon erreur 403.
- Gérer les cas 204/404 pour des listes vides ou entités manquantes.

### Note sur le lancement des réceptions
- **Depuis le web**: POST sur `rangement/lancer_pda/<id>` (interface back-office)
  - Effet: crée `ReceptionMobile` (statut initial "En attente") puis passe à "En cours", et génère les lignes `ReceptionPdaMobile` (statut "En attente" ou "Creer").
- **Depuis le PDA**: POST sur `/mobile/receptions/lancer/{id}/` (endpoint mobile)
  - Effet: change le statut de la réception (entête) de "En attente" à "En cours" pour permettre le rangement.
  - **Obligatoire** avant toute opération de rangement.
  - Note: Les lignes `ReceptionPdaMobile` conservent leur propre statut ("En attente", "En cours", etc.).

### Codes statut principaux
- 200 OK, 201 Created (transfers), 204 No Content (liste vide), 400 Bad Request, 403 Forbidden (réception non lancée), 404 Not Found, 500 Server Error

---

### Glossaire des statuts côté PDA
- `ReceptionMobile.statut_reception_pda`: 
  - `En attente`: Réception créée, en attente de lancement (statut initial)
  - `En cours`: Réception lancée, rangement en cours (statut requis pour toutes les opérations)
  - `Cloturer`: Toutes les lignes sont rangées, réception terminée
  - **Workflow**: `En attente` → `En cours` → `Cloturer`
- `ReceptionPdaMobile.statut_rangement_pda`: 
  - `Creer`: Ligne créée, pas encore traitée
  - `En attente`: Ligne en attente de traitement
  - `En cours`: Ligne en cours de traitement (emplacement ou LPN affecté)
  - `RANGER`: Ligne rangée physiquement et clôturée
  - **Workflow**: `Creer` → `En attente` → `En cours` → `RANGER`

---

Dernière mise à jour: Workflow - ReceptionMobile (entête) commence par "En attente" puis passe à "En cours" - Janvier 2025.

