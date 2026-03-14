# 📱 CAHIER DES CHARGES - MODULE TRANSFERT MOBILE

**Version** : 1.0  
**Date** : 2025-12-12  
**Projet** : WMS-V2 - Système de Gestion d'Entrepôt  
**Module** : Transfert Mobile (Article & LPN)  
**Public cible** : Équipe de Développement Mobile

---

## 📋 TABLE DES MATIÈRES

1. [Vue d'Ensemble](#1-vue-densemble)
2. [Authentification](#2-authentification)
3. [Spécifications API](#3-spécifications-api)
4. [Les 8 Scénarios](#4-les-8-scénarios)
5. [Gestion des Erreurs](#5-gestion-des-erreurs)
6. [Annexes](#6-annexes)

---

## 1. VUE D'ENSEMBLE

### 1.1 Objectif

Le module **Transfert Mobile** permet aux opérateurs d'entrepôt d'effectuer des transferts de stock via une application mobile. Le système supporte deux types de transferts :

- **Transfert par Article** : Transfert d'une quantité spécifique d'un article
- **Transfert par LPN** : Transfert complet d'une LPN (License Plate Number)

### 1.2 Workflow en 2 étapes

1. **Création/Réservation** : L'opérateur scanne l'article/LPN et l'emplacement source, déclare la quantité à transférer
2. **Finalisation** : L'opérateur scanne l'emplacement destination et valide le transfert

### 1.3 Statuts de Transfert

| Statut | Description |
|--------|-------------|
| `En cours` | Transfert créé, en attente de finalisation |
| `Transferer` | Transfert finalisé avec succès |
| `Annuler` | Transfert annulé par l'opérateur |

---

## 2. AUTHENTIFICATION

### 2.1 Obtenir un Token JWT

**Endpoint** : `POST /mobile/api/token/`

**Request** :
```json
{
  "username": "userpda2",
  "password": "Adminadmin@2025"
}
```

**Response 200 OK** :
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### 2.2 Headers Requis

Toutes les requêtes nécessitent ces headers :
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

---

## 3. SPÉCIFICATIONS API

### 3.1 Transfert par Article

#### 3.1.1 GET - Récupérer Détails Article et Emplacements

**Endpoint** : `GET /mobile/transfert/article/`

**Query Parameters** :
- `cod_barre` (required) : Code-barres de l'article

**Exemple** :
```http
GET /mobile/transfert/article/?cod_barre=3700100000049
Authorization: Bearer <token>
```

**Response 200 OK** :
```json
{
  "article": {
    "reference": "PDATesting-04",
    "designation": "Test Article 4 - Spare Part",
    "cod_barre": "3700100000049",
    "famille": "Accessoire"
  },
  "emplacements": [
    {
      "stock_id": 456,
      "reference_emplacement": "EMP010",
      "quantite_disponible": 700,
      "quantite_disponible_pour_transfert": 700,
      "quantite_reservee_commandes": 0,
      "quantite_reservee_transferts": 0,
      "lpn": "LPN-20251212-00003"
    }
  ]
}
```

#### 3.1.2 POST - Créer Transfert (Action: "creer")

**Endpoint** : `POST /mobile/transfert/article/`

**Body** :
```json
{
  "action": "creer",
  "cod_barre": "3700100000049",
  "emplacement_source": "EMP010",
  "quantite": 100,
  "generer_nouveau_lpn": false,
  "observation": "Transfert urgent"
}
```

**Response 201 Created** :
```json
{
  "transfert": {
    "id": 14,
    "statut_transfert": "En cours"
  }
}
```

#### 3.1.3 POST - Finaliser Transfert (Action: "finaliser")

**Endpoint** : `POST /mobile/transfert/article/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 14,
  "emplacement_dest": "EMP003",
  "generer_nouveau_lpn": false
}
```

**Response 200 OK** :
```json
{
  "transfert": {
    "id": 14,
    "statut_transfert": "Transferer"
  }
}
```

### 3.2 Transfert par LPN

#### 3.2.1 GET - Récupérer Détails LPN

**Endpoint** : `GET /mobile/transfert/lpn/`

**Query Parameters** :
- `lpn` (required) : Code de la LPN

**Exemple** :
```http
GET /mobile/transfert/lpn/?lpn=LPN-20251212-00004
Authorization: Bearer <token>
```

**Response 200 OK** :
```json
{
  "lpn": "LPN-20251212-00004",
  "emplacements": [
    {
      "reference_emplacement": "EMP003",
      "articles": [
        {
          "reference_article": "PDATesting-04",
          "quantite": 190
        },
        {
          "reference_article": "PDATesting-03",
          "quantite": 733
        }
      ]
    }
  ]
}
```

#### 3.2.2 POST - Créer Transfert LPN (Action: "creer")

**Endpoint** : `POST /mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "creer",
  "lpn": "LPN-20251212-00004",
  "emplacement_source": "EMP003",
  "observation": "Transfert LPN complet"
}
```

**Response 201 Created** :
```json
{
  "transfert": {
    "id": 19,
    "statut_transfert": "En cours"
  }
}
```

#### 3.2.3 POST - Finaliser Transfert LPN (Action: "finaliser")

**Endpoint** : `POST /mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 19,
  "emplacement_dest": "EMP010"
}
```

**Response 200 OK** :
```json
{
  "transfert": {
    "id": 19,
    "statut_transfert": "Transferer"
  }
}
```

### 3.3 Consultation et Gestion

#### 3.3.1 GET - Lister les Transferts en Cours

**Endpoint** : `GET /mobile/transfert/List`

**Query Parameters** (tous optionnels) :
- `type` : `'article'` ou `'lpn'` (filtrer par type)
- `tri` : `'date'` (défaut), `'emplacement'`, `'article'`
- `page` : Numéro de page (défaut: 1)
- `limit` : Nombre d'éléments par page (défaut: 20)

**Exemple** :
```http
GET /mobile/transfert/List?type=article&page=1&limit=10
Authorization: Bearer <token>
```

**Response 200 OK** :
```json
{
  "count": 5,
  "results": [
    {
      "id": 14,
      "type": "article",
      "statut": "En cours",
      "emplacement_source": "EMP010",
      "quantite": 100,
      "article": {
        "reference": "PDATesting-04",
        "designation": "Test Article 4 - Spare Part"
      },
      "date_creation": "2025-12-12T18:13:50.997540+00:00",
      "utilisateur": "userpda2"
    }
  ],
  "page": 1,
  "total_pages": 1
}
```

**Response 204 No Content** (si aucun transfert) :
```json
{
  "message": "Aucun transfert en cours disponible."
}
```

#### 3.3.2 POST - Annuler un Transfert

**Endpoint** : `POST /mobile/transfert/annuler-mobile/<transfert_id>/`

**Exemple** :
```http
POST /mobile/transfert/annuler-mobile/14/
Authorization: Bearer <token>
```

**Response 200 OK** :
```json
{
  "success": true,
  "transfert": {
    "id": 14,
    "statut_transfert": "Annuler"
  },
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

---

## 4. LES 8 SCÉNARIOS

### Scénario 1 : Transfert Article Simple avec LPN

**Objectif** : Transférer 100 unités de PDATesting-04 (avec LPN) de EMP010 vers EMP003

**Étapes** :
1. GET `/mobile/transfert/article/?cod_barre=3700100000049`
2. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000049",
     "emplacement_source": "EMP010",
     "quantite": 100,
     "generer_nouveau_lpn": false
   }
   ```
3. POST `/mobile/transfert/article/` (action: `finaliser`)
   ```json
   {
     "action": "finaliser",
     "transfert_id": <id>,
     "emplacement_dest": "EMP003"
   }
   ```

---

### Scénario 2 : Transfert Article avec LPN

**Objectif** : Transférer 200 unités de PDATesting-02 (avec LPN) de EMP006 vers EMP005

**Étapes** :
1. GET `/mobile/transfert/article/?cod_barre=3700100000025`
2. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000025",
     "emplacement_source": "EMP006",
     "quantite": 200,
     "generer_nouveau_lpn": false
   }
   ```
3. POST `/mobile/transfert/article/` (action: `finaliser`)
   ```json
   {
     "action": "finaliser",
     "transfert_id": <id>,
     "emplacement_dest": "EMP005"
   }
   ```

---

### Scénario 3 : Transfert LPN Complet

**Objectif** : Transférer le LPN complet LPN-20251212-00004 de EMP010 vers EMP003

**Étapes** :
1. GET `/mobile/transfert/lpn/?lpn=LPN-20251212-00004`
2. POST `/mobile/transfert/lpn/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "lpn": "LPN-20251212-00004",
     "emplacement_source": "EMP010"
   }
   ```
3. POST `/mobile/transfert/lpn/` (action: `finaliser`)
   ```json
   {
     "action": "finaliser",
     "transfert_id": <id>,
     "emplacement_dest": "EMP003"
   }
   ```

---

### Scénario 4 : Transfert Article avec LPN

**Objectif** : Transférer 50 unités de PDATesting-03 (avec LPN) de EMP007 vers EMP009

**Étapes** :
1. GET `/mobile/transfert/article/?cod_barre=3700100000032`
2. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000032",
     "emplacement_source": "EMP007",
     "quantite": 50,
     "generer_nouveau_lpn": false
   }
   ```
3. POST `/mobile/transfert/article/` (action: `finaliser`)
   ```json
   {
     "action": "finaliser",
     "transfert_id": <id>,
     "emplacement_dest": "EMP009"
   }
   ```

---

### Scénario 5 : Transfert Article sans LPN

**Objectif** : Transférer 50 unités de PDATesting-01 (sans LPN) de I-06-P1-09 vers I-06-P1-08

**Étapes** :
1. GET `/mobile/transfert/article/?cod_barre=3700100000018`
2. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000018",
     "emplacement_source": "I-06-P1-09",
     "quantite": 50,
     "generer_nouveau_lpn": false
   }
   ```
3. POST `/mobile/transfert/article/` (action: `finaliser`)
   ```json
   {
     "action": "finaliser",
     "transfert_id": <id>,
     "emplacement_dest": "I-06-P1-08"
   }
   ```

---

### Scénario 6 : Test d'Erreur - Stock Insuffisant

**Objectif** : Tester la gestion d'erreur quand la quantité demandée dépasse le stock disponible

**Étapes** :
1. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000018",
     "emplacement_source": "I-06-P1-11",
     "quantite": 50
   }
   ```

**Response attendue (400 Bad Request)** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 50,
      "quantite_disponible_pour_transfert": 10
    },
    "suggestion": "Quantité maximale transférable : 10"
  }
}
```

---

### Scénario 7 : Test d'Annulation

**Objectif** : Créer un transfert puis l'annuler

**Étapes** :
1. POST `/mobile/transfert/article/` (action: `creer`)
   ```json
   {
     "action": "creer",
     "cod_barre": "3700100000025",
     "emplacement_source": "EMP008",
     "quantite": 50
   }
   ```
2. POST `/mobile/transfert/annuler-mobile/<transfert_id>/`

**Response attendue (200 OK)** :
```json
{
  "success": true,
  "transfert": {
    "id": <id>,
    "statut_transfert": "Annuler"
  },
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

---

### Scénario 8 : Lister les Transferts en Cours

**Objectif** : Récupérer la liste de tous les transferts en cours avec filtres et pagination

**Étapes** :

**Test 1 - Liste complète** :
```http
GET /mobile/transfert/List
Authorization: Bearer <token>
```

**Test 2 - Filtre par type 'article'** :
```http
GET /mobile/transfert/List?type=article
Authorization: Bearer <token>
```

**Test 3 - Filtre par type 'lpn'** :
```http
GET /mobile/transfert/List?type=lpn
Authorization: Bearer <token>
```

**Test 4 - Tri par date** :
```http
GET /mobile/transfert/List?tri=date
Authorization: Bearer <token>
```

**Test 5 - Pagination** :
```http
GET /mobile/transfert/List?page=1&limit=2
Authorization: Bearer <token>
```

**Test 6 - Vérification utilisateur** :
```http
GET /mobile/transfert/List
Authorization: Bearer <token>
```
(Vérifier que seuls les transferts de l'utilisateur connecté sont retournés)

---

## 5. GESTION DES ERREURS

### 5.1 Codes d'Erreur

| Code | Description | HTTP Status |
|------|-------------|-------------|
| `STOCK_INSUFFISANT` | Stock insuffisant | 400 |
| `EMPLACEMENT_BLOQUE` | Emplacement bloqué | 400 |
| `TRANSFERT_EN_COURS` | Transfert déjà en cours | 400 |
| `TRANSFERT_EXPIRE` | Transfert expiré | 400 |
| `TRANSFERT_NOT_FOUND` | Transfert introuvable | 404 |
| `TRANSFERT_DEJA_FINALISE` | Transfert déjà finalisé | 400 |
| `ARTICLE_NOT_FOUND` | Article introuvable | 404 |
| `LPN_NOT_FOUND` | LPN introuvable | 404 |
| `QUANTITE_INVALIDE` | Quantité invalide | 400 |

### 5.2 Format d'Erreur Standard

```json
{
  "error": {
    "code": "CODE_ERREUR",
    "message": "Message d'erreur lisible",
    "details": {
      "champ1": "valeur1",
      "champ2": "valeur2"
    },
    "suggestion": "Suggestion pour résoudre le problème"
  }
}
```

### 5.3 Exemples d'Erreurs

**Stock insuffisant** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 100,
      "quantite_disponible_pour_transfert": 50
    },
    "suggestion": "Quantité maximale transférable : 50"
  }
}
```

**Transfert en cours** :
```json
{
  "error": {
    "code": "TRANSFERT_EN_COURS",
    "message": "Un transfert est déjà en cours pour ce stock",
    "details": {
      "transfert_id": 14,
      "utilisateur": "userpda2"
    },
    "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
  }
}
```

---

## 6. ANNEXES

### 6.1 URLs des Endpoints

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/mobile/api/token/` | POST | Obtenir token JWT |
| `/mobile/transfert/article/` | GET | Récupérer détails article |
| `/mobile/transfert/article/` | POST | Créer/Finaliser transfert article |
| `/mobile/transfert/lpn/` | GET | Récupérer détails LPN |
| `/mobile/transfert/lpn/` | POST | Créer/Finaliser transfert LPN |
| `/mobile/transfert/List` | GET | Lister les transferts en cours |
| `/mobile/transfert/annuler-mobile/<id>/` | POST | Annuler un transfert |

### 6.2 Nomenclature des Paramètres

**Paramètres Corrects** :

| Paramètre | Type | Description |
|-----------|------|-------------|
| `cod_barre` | string | Code-barres de l'article |
| `lpn` | string | Code de la LPN |
| `emplacement_source` | string | Référence emplacement source |
| `emplacement_dest` | string | Référence emplacement destination |
| `transfert_id` | integer | ID du transfert |
| `quantite` | integer | Quantité à transférer |
| `action` | string | `"creer"` ou `"finaliser"` |
| `generer_nouveau_lpn` | boolean | Générer un nouveau LPN |
| `observation` | string | Observation libre |
| `type` | string | `"article"` ou `"lpn"` (pour liste) |
| `tri` | string | `"date"`, `"emplacement"`, `"article"` |
| `page` | integer | Numéro de page |
| `limit` | integer | Nombre d'éléments par page |

### 6.3 Timeout et Expiration

- **Timeout par défaut** : 30 minutes (1800 secondes)
- **Vérification** : À chaque tentative de finalisation
- **Action si expiré** : Erreur `TRANSFERT_EXPIRE`, suggestion de créer un nouveau transfert

### 6.4 Réservation de Stock

- **Lors de la création** : Quantité réservée (`quantite_reserver_transfert`)
- **Lors de la finalisation** : Quantité libérée puis transfert exécuté
- **Lors de l'annulation** : Quantité libérée

---

## 📝 NOTES POUR L'ÉQUIPE MOBILE

### Points d'Attention

1. **Gestion du Timeout** : Afficher le temps restant et prévenir l'utilisateur avant expiration
2. **Gestion des Erreurs** : Afficher les messages d'erreur avec suggestions
3. **Validation Client** : Valider les données avant envoi (quantité > 0, emplacements valides)
4. **Feedback Utilisateur** : Confirmer chaque étape (création, finalisation, annulation)
5. **Liste des Transferts** : Permettre de consulter et finaliser les transferts "En cours"

### Recommandations UX

- ✅ Afficher clairement le statut du transfert
- ✅ Afficher le temps restant avant expiration
- ✅ Permettre l'annulation facile
- ✅ Afficher les détails complets (article, emplacements, quantités)
- ✅ Confirmer visuellement chaque étape réussie

---

**Document généré le** : 2025-12-12  
**Version** : 1.0  
**Contact** : Équipe Backend WMS-V2

