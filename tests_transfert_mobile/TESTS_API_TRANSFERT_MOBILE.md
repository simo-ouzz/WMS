# 🧪 TESTS API - MODULE TRANSFERT MOBILE

**Version** : 1.0  
**Date** : 2024  
**Projet** : WMS-V2 - Système de Gestion d'Entrepôt  
**Module** : Transfert Mobile (Article & LPN)  
**Public cible** : Équipe de Développement Mobile

---

## 📋 TABLE DES MATIÈRES

1. [Configuration](#1-configuration)
2. [Authentification](#2-authentification)
3. [Tests Transfert par Article](#3-tests-transfert-par-article)
4. [Tests Transfert par LPN](#4-tests-transfert-par-lpn)
5. [Tests Consultation et Gestion](#5-tests-consultation-et-gestion)
6. [Tests Cas d'Erreurs](#6-tests-cas-derreurs)
7. [Collection Postman](#7-collection-postman)

---

## 1. CONFIGURATION

### 1.1 Variables d'Environnement

```bash
# Base URL de l'API
BASE_URL=http://localhost:8000/api/mobile

# Ou pour production
BASE_URL=https://votre-domaine.com/api/mobile

# Token JWT (à obtenir via /api/token/)
JWT_TOKEN=votre_token_jwt_ici
```

### 1.2 Headers Communs

Tous les appels nécessitent ces headers :

```http
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

---

## 2. AUTHENTIFICATION

### 2.1 Obtenir un Token JWT

**Endpoint** : `POST /api/token/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "operateur1",
    "password": "motdepasse123"
  }'
```

**Response 200 OK** :
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**⚠️ IMPORTANT** : Utilisez le token `access` dans tous les appels suivants.

---

## 3. TESTS TRANSFERT PAR ARTICLE

### 3.1 GET - Récupérer Détails Article et Emplacements

**Endpoint** : `GET /api/mobile/transfert/article/`

**cURL** :
```bash
curl -X GET "http://localhost:8000/api/mobile/transfert/article/?cod_barre=1234567890123" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/article/?cod_barre=1234567890123', {
  method: 'GET',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  }
});

const data = await response.json();
console.log(data);
```

**Response 200 OK** :
```json
{
  "article": {
    "reference": "ART-001",
    "designation": "Article Test",
    "cod_barre": "1234567890123",
    "famille": "FAM-001"
  },
  "emplacements": [
    {
      "stock_id": 456,
      "reference_emplacement": "A-01-01",
      "quantite_disponible": 100,
      "quantite_reservee_commandes": 20,
      "quantite_reservee_transferts": 0,
      "quantite_disponible_pour_transfert": 80,
      "quantite_totale": 100,
      "lpn": "LPN-001",
      "n_lot": "LOT-001",
      "dlc": "2024-12-31",
      "has_multiple_stocks": false
    }
  ],
  "message": "Sélectionnez l'emplacement source. Si plusieurs lots au même emplacement, précisez le stock_id lors de la création du transfert."
}
```

**Response 404 Not Found** :
```json
{
  "error": "Article non trouvé: 1234567890123"
}
```

---

### 3.2 POST - Créer Transfert (Action: "creer")

**Endpoint** : `POST /api/mobile/transfert/article/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "creer",
    "cod_barre": "1234567890123",
    "emplacement_source": "A-01-01",
    "quantite": 50,
    "generer_nouveau_lpn": false,
    "observation": "Transfert urgent"
  }'
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/article/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    action: 'creer',
    cod_barre: '1234567890123',
    emplacement_source: 'A-01-01',
    quantite: 50,
    generer_nouveau_lpn: false,
    observation: 'Transfert urgent'
  })
});

const data = await response.json();
console.log(data);
```

**Response 201 Created** :
```json
{
  "success": true,
  "transfert": {
    "id": 789,
    "reference_article": "ART-001",
    "emplacement_source": "A-01-01",
    "quantite_transferer": 50,
    "statut_transfert": "En cours",
    "date_debut_transfert": "2024-01-15T10:30:00Z",
    "timeout": 1800,
    "expires_at": "2024-01-15T11:00:00Z"
  },
  "message": "Transfert créé avec succès. Vous avez 30 minutes pour finaliser."
}
```

**Response 400 Bad Request (Stock Insuffisant)** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 100,
      "quantite_disponible_totale": 100,
      "quantite_reservee_commandes": 20,
      "quantite_reservee_transferts": 0,
      "quantite_disponible_pour_transfert": 80
    },
    "suggestion": "Quantité maximale transférable : 80"
  }
}
```

**Response 400 Bad Request (Transfert en Cours)** :
```json
{
  "error": {
    "code": "TRANSFERT_EN_COURS",
    "message": "Un transfert est déjà en cours pour ce stock",
    "details": {
      "transfert_id": 788,
      "date_creation": "2024-01-15T10:25:00Z",
      "utilisateur": "operateur1"
    },
    "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
  }
}
```

---

### 3.3 POST - Finaliser Transfert (Action: "finaliser")

**Endpoint** : `POST /api/mobile/transfert/article/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "finaliser",
    "transfert_id": 789,
    "emplacement_destination": "B-02-03",
    "generer_nouveau_lpn": false
  }'
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/article/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    action: 'finaliser',
    transfert_id: 789,
    emplacement_destination: 'B-02-03',
    generer_nouveau_lpn: false
  })
});

const data = await response.json();
console.log(data);
```

**Response 200 OK** :
```json
{
  "success": true,
  "transfert": {
    "id": 789,
    "statut_transfert": "Transferer",
    "date_statut_transferer": "2024-01-15T10:35:00Z"
  },
  "mouvement": {
    "id": 101,
    "type_mouvement": "TRANSFERT",
    "emplacement_source": "A-01-01",
    "emplacement_destination": "B-02-03",
    "quantite": 50,
    "statut": "TRANSFERER"
  },
  "message": "Transfert finalisé avec succès",
  "timeout": null,
  "instructions": null
}
```

**Response 400 Bad Request (Transfert Expiré)** :
```json
{
  "error": {
    "code": "TRANSFERT_EXPIRE",
    "message": "Le transfert a expiré",
    "details": {
      "transfert_id": 789,
      "date_creation": "2024-01-15T10:30:00Z",
      "timeout": 1800,
      "expires_at": "2024-01-15T11:00:00Z",
      "temps_ecoule": 1900
    },
    "suggestion": "Créez un nouveau transfert"
  }
}
```

**Response 400 Bad Request (Emplacement Bloqué)** :
```json
{
  "error": {
    "code": "EMPLACEMENT_BLOQUE",
    "message": "L'emplacement destination est bloqué",
    "details": {
      "emplacement": "B-02-03",
      "statut": "BLOQUER",
      "raison": "Inventaire en cours"
    },
    "suggestion": "Choisissez un autre emplacement destination"
  }
}
```

---

## 4. TESTS TRANSFERT PAR LPN

### 4.1 GET - Récupérer Détails LPN

**Endpoint** : `GET /api/mobile/transfert/lpn/`

**cURL** :
```bash
curl -X GET "http://localhost:8000/api/mobile/transfert/lpn/?lpn=LPN-001" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/lpn/?lpn=LPN-001', {
  method: 'GET',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  }
});

const data = await response.json();
console.log(data);
```

**Response 200 OK** :
```json
{
  "lpn": {
    "codebarres": "LPN-001",
    "emplacement_actuel": "A-01-01"
  },
  "articles": [
    {
      "article_id": 123,
      "reference_article": "ART-001",
      "designation_article": "Article Test",
      "stock_id": 789,
      "quantite_disponible_reelle": 50,
      "quantite_disponible_pour_transfert": 40,
      "quantite_reservee_commandes": 10,
      "quantite_reservee_transferts": 0
    }
  ],
  "total_articles": 1,
  "emplacement_source": "A-01-01",
  "message": "Tous les articles sont disponibles pour transfert"
}
```

**Response 404 Not Found** :
```json
{
  "error": "LPN LPN-001 non trouvé ou vide"
}
```

---

### 4.2 POST - Créer Transfert LPN (Action: "creer")

**Endpoint** : `POST /api/mobile/transfert/lpn/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/lpn/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "creer",
    "lpn": "LPN-001",
    "emplacement_source": "A-01-01",
    "observation": "Transfert LPN complet"
  }'
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/lpn/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    action: 'creer',
    lpn: 'LPN-001',
    emplacement_source: 'A-01-01',
    observation: 'Transfert LPN complet'
  })
});

const data = await response.json();
console.log(data);
```

**Response 201 Created** :
```json
{
  "success": true,
  "transfert": {
    "id": 790,
    "lpn": "LPN-001",
    "emplacement_source": "A-01-01",
    "statut_transfert": "En cours",
    "date_debut_transfert": "2024-01-15T10:30:00Z",
    "timeout": 1800,
    "expires_at": "2024-01-15T11:00:00Z",
    "articles_count": 1
  },
  "message": "Transfert LPN créé avec succès. Vous avez 30 minutes pour finaliser."
}
```

---

### 4.3 POST - Finaliser Transfert LPN (Action: "finaliser")

**Endpoint** : `POST /api/mobile/transfert/lpn/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/lpn/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "finaliser",
    "transfert_id": 790,
    "emplacement_destination": "B-02-03"
  }'
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/lpn/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    action: 'finaliser',
    transfert_id: 790,
    emplacement_destination: 'B-02-03'
  })
});

const data = await response.json();
console.log(data);
```

**Response 200 OK** :
```json
{
  "success": true,
  "transfert": {
    "id": 790,
    "statut_transfert": "Transferer",
    "date_statut_transferer": "2024-01-15T10:35:00Z"
  },
  "mouvements": [
    {
      "id": 102,
      "article": "ART-001",
      "quantite": 50,
      "emplacement_source": "A-01-01",
      "emplacement_destination": "B-02-03"
    }
  ],
  "message": "Transfert LPN finalisé avec succès"
}
```

---

## 5. TESTS CONSULTATION ET GESTION

### 5.1 GET - Lister les Transferts

**Endpoint** : `GET /api/mobile/transfert/List`

**cURL** :
```bash
# Lister tous les transferts de l'utilisateur connecté
curl -X GET "http://localhost:8000/api/mobile/transfert/List" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"

# Filtrer par type
curl -X GET "http://localhost:8000/api/mobile/transfert/List?type=article" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"

# Filtrer par statut
curl -X GET "http://localhost:8000/api/mobile/transfert/List?statut=En%20cours" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"

# Pagination
curl -X GET "http://localhost:8000/api/mobile/transfert/List?page=1&limit=20" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

**JavaScript (Fetch)** :
```javascript
// Lister tous les transferts
const response = await fetch('http://localhost:8000/api/mobile/transfert/List', {
  method: 'GET',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  }
});

const data = await response.json();
console.log(data);

// Avec filtres
const responseFiltered = await fetch(
  'http://localhost:8000/api/mobile/transfert/List?type=article&statut=En%20cours',
  {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${jwtToken}`,
      'Content-Type': 'application/json'
    }
  }
);
```

**Response 200 OK** :
```json
{
  "count": 10,
  "next": "http://localhost:8000/api/mobile/transfert/List?page=2",
  "previous": null,
  "results": [
    {
      "id": 789,
      "type": "article",
      "reference_article": "ART-001",
      "emplacement_source": "A-01-01",
      "quantite_transferer": 50,
      "statut_transfert": "En cours",
      "date_debut_transfert": "2024-01-15T10:30:00Z",
      "timeout_remaining": 1200,
      "user": "operateur1"
    },
    {
      "id": 790,
      "type": "lpn",
      "lpn": "LPN-001",
      "emplacement_source": "A-01-01",
      "statut_transfert": "Transferer",
      "date_debut_transfert": "2024-01-15T09:00:00Z",
      "date_statut_transferer": "2024-01-15T09:05:00Z",
      "user": "operateur1"
    }
  ]
}
```

---

### 5.2 POST - Annuler un Transfert

**Endpoint** : `POST /api/mobile/transfert/annuler-mobile/<transfert_id>/`

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/annuler-mobile/789/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

**JavaScript (Fetch)** :
```javascript
const response = await fetch('http://localhost:8000/api/mobile/transfert/annuler-mobile/789/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${jwtToken}`,
    'Content-Type': 'application/json'
  }
});

const data = await response.json();
console.log(data);
```

**Response 200 OK** :
```json
{
  "success": true,
  "transfert": {
    "id": 789,
    "statut_transfert": "Annuler",
    "date_statut_annuler": "2024-01-15T10:32:00Z"
  },
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

**Response 400 Bad Request (Déjà Finalisé)** :
```json
{
  "error": {
    "code": "TRANSFERT_DEJA_FINALISE",
    "message": "Impossible d'annuler un transfert déjà finalisé",
    "details": {
      "transfert_id": 789,
      "statut_actuel": "Transferer"
    }
  }
}
```

**Response 403 Forbidden (Pas Propriétaire)** :
```json
{
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "Vous ne pouvez annuler que vos propres transferts",
    "details": {
      "transfert_id": 789,
      "proprietaire": "operateur2"
    }
  }
}
```

---

## 6. TESTS CAS D'ERREURS

### 6.1 Test : Article Introuvable

**cURL** :
```bash
curl -X GET "http://localhost:8000/api/mobile/transfert/article/?cod_barre=INEXISTANT" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

**Response 404** :
```json
{
  "error": "Article non trouvé: INEXISTANT"
}
```

---

### 6.2 Test : Quantité Invalide (Négative)

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "creer",
    "cod_barre": "1234567890123",
    "emplacement_source": "A-01-01",
    "quantite": -10
  }'
```

**Response 400** :
```json
{
  "error": {
    "code": "QUANTITE_INVALIDE",
    "message": "La quantité doit être supérieure à 0",
    "details": {
      "quantite_demandee": -10
    }
  }
}
```

---

### 6.3 Test : Emplacement Source Bloqué

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "creer",
    "cod_barre": "1234567890123",
    "emplacement_source": "BLOQUE-01",
    "quantite": 50
  }'
```

**Response 400** :
```json
{
  "error": {
    "code": "EMPLACEMENT_BLOQUE",
    "message": "Emplacement source bloqué",
    "details": {
      "emplacement": "BLOQUE-01",
      "statut": "BLOQUER"
    },
    "suggestion": "Choisir un autre emplacement source"
  }
}
```

---

### 6.4 Test : Zone Incompatible

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "finaliser",
    "transfert_id": 789,
    "emplacement_destination": "ZONE-INCOMPATIBLE-01"
  }'
```

**Response 400** :
```json
{
  "error": {
    "code": "ZONE_INCOMPATIBLE",
    "message": "La zone de l'emplacement destination est incompatible avec l'article",
    "details": {
      "emplacement": "ZONE-INCOMPATIBLE-01",
      "zone_emplacement": "Zone B",
      "zone_article": "Zone A"
    },
    "suggestion": "Choisissez un emplacement dans la zone A"
  }
}
```

---

### 6.5 Test : Capacité Insuffisante

**cURL** :
```bash
curl -X POST http://localhost:8000/api/mobile/transfert/article/ \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "finaliser",
    "transfert_id": 789,
    "emplacement_destination": "CAPACITE-FAIBLE-01"
  }'
```

**Response 400** :
```json
{
  "error": {
    "code": "CAPACITE_INSUFFISANTE",
    "message": "L'emplacement destination n'a pas assez de capacité",
    "details": {
      "emplacement": "CAPACITE-FAIBLE-01",
      "capacite_max": 100,
      "capacite_utilisee": 95,
      "quantite_a_transferer": 50,
      "capacite_restante": 5
    },
    "suggestion": "Choisissez un emplacement avec plus de capacité"
  }
}
```

---

### 6.6 Test : Token JWT Invalide ou Expiré

**cURL** :
```bash
curl -X GET "http://localhost:8000/api/mobile/transfert/article/?cod_barre=1234567890123" \
  -H "Authorization: Bearer TOKEN_INVALIDE" \
  -H "Content-Type: application/json"
```

**Response 401** :
```json
{
  "detail": "Given token not valid for any token type",
  "code": "token_not_valid",
  "messages": [
    {
      "token_class": "AccessToken",
      "token_type": "access",
      "message": "Token is invalid or expired"
    }
  ]
}
```

---

## 7. COLLECTION POSTMAN

### 7.1 Import Collection Postman

Créez un fichier `TransfertMobile.postman_collection.json` avec le contenu suivant :

```json
{
  "info": {
    "name": "WMS-V2 - Transfert Mobile",
    "description": "Collection API pour le module Transfert Mobile",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "variable": [
    {
      "key": "base_url",
      "value": "http://localhost:8000/api/mobile",
      "type": "string"
    },
    {
      "key": "jwt_token",
      "value": "",
      "type": "string"
    }
  ],
  "item": [
    {
      "name": "Authentification",
      "item": [
        {
          "name": "Obtenir Token JWT",
          "event": [
            {
              "listen": "test",
              "script": {
                "exec": [
                  "if (pm.response.code === 200) {",
                  "    var jsonData = pm.response.json();",
                  "    pm.collectionVariables.set('jwt_token', jsonData.access);",
                  "}"
                ]
              }
            }
          ],
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"username\": \"operateur1\",\n  \"password\": \"motdepasse123\"\n}"
            },
            "url": {
              "raw": "http://localhost:8000/api/token/",
              "protocol": "http",
              "host": ["localhost"],
              "port": "8000",
              "path": ["api", "token", ""]
            }
          }
        }
      ]
    },
    {
      "name": "Transfert Article",
      "item": [
        {
          "name": "GET - Détails Article",
          "request": {
            "method": "GET",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              }
            ],
            "url": {
              "raw": "{{base_url}}/transfert/article/?cod_barre=1234567890123",
              "host": ["{{base_url}}"],
              "path": ["transfert", "article", ""],
              "query": [
                {
                  "key": "cod_barre",
                  "value": "1234567890123"
                }
              ]
            }
          }
        },
        {
          "name": "POST - Créer Transfert",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              },
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"action\": \"creer\",\n  \"cod_barre\": \"1234567890123\",\n  \"emplacement_source\": \"A-01-01\",\n  \"quantite\": 50,\n  \"generer_nouveau_lpn\": false,\n  \"observation\": \"Transfert urgent\"\n}"
            },
            "url": {
              "raw": "{{base_url}}/transfert/article/",
              "host": ["{{base_url}}"],
              "path": ["transfert", "article", ""]
            }
          }
        },
        {
          "name": "POST - Finaliser Transfert",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              },
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"action\": \"finaliser\",\n  \"transfert_id\": 789,\n  \"emplacement_destination\": \"B-02-03\",\n  \"generer_nouveau_lpn\": false\n}"
            },
            "url": {
              "raw": "{{base_url}}/transfert/article/",
              "host": ["{{base_url}}"],
              "path": ["transfert", "article", ""]
            }
          }
        }
      ]
    },
    {
      "name": "Transfert LPN",
      "item": [
        {
          "name": "GET - Détails LPN",
          "request": {
            "method": "GET",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              }
            ],
            "url": {
              "raw": "{{base_url}}/transfert/lpn/?lpn=LPN-001",
              "host": ["{{base_url}}"],
              "path": ["transfert", "lpn", ""],
              "query": [
                {
                  "key": "lpn",
                  "value": "LPN-001"
                }
              ]
            }
          }
        },
        {
          "name": "POST - Créer Transfert LPN",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              },
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"action\": \"creer\",\n  \"lpn\": \"LPN-001\",\n  \"emplacement_source\": \"A-01-01\",\n  \"observation\": \"Transfert LPN complet\"\n}"
            },
            "url": {
              "raw": "{{base_url}}/transfert/lpn/",
              "host": ["{{base_url}}"],
              "path": ["transfert", "lpn", ""]
            }
          }
        },
        {
          "name": "POST - Finaliser Transfert LPN",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              },
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"action\": \"finaliser\",\n  \"transfert_id\": 790,\n  \"emplacement_destination\": \"B-02-03\"\n}"
            },
            "url": {
              "raw": "{{base_url}}/transfert/lpn/",
              "host": ["{{base_url}}"],
              "path": ["transfert", "lpn", ""]
            }
          }
        }
      ]
    },
    {
      "name": "Gestion",
      "item": [
        {
          "name": "GET - Lister Transferts",
          "request": {
            "method": "GET",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              }
            ],
            "url": {
              "raw": "{{base_url}}/transfert/List?type=article&statut=En%20cours",
              "host": ["{{base_url}}"],
              "path": ["transfert", "List"],
              "query": [
                {
                  "key": "type",
                  "value": "article"
                },
                {
                  "key": "statut",
                  "value": "En cours"
                }
              ]
            }
          }
        },
        {
          "name": "POST - Annuler Transfert",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Authorization",
                "value": "Bearer {{jwt_token}}"
              }
            ],
            "url": {
              "raw": "{{base_url}}/transfert/annuler-mobile/789/",
              "host": ["{{base_url}}"],
              "path": ["transfert", "annuler-mobile", "789", ""]
            }
          }
        }
      ]
    }
  ]
}
```

### 7.2 Instructions d'Import

1. Ouvrir Postman
2. Cliquer sur **Import**
3. Sélectionner le fichier `TransfertMobile.postman_collection.json`
4. Configurer les variables :
   - `base_url` : `http://localhost:8000/api/mobile`
   - `jwt_token` : Sera automatiquement rempli après l'authentification
5. Exécuter d'abord "Obtenir Token JWT" pour remplir automatiquement le token

---

## 8. SCRIPTS DE TEST AUTOMATISÉS

### 8.1 Script Python (avec requests)

Créez un fichier `test_transfert_mobile.py` :

```python
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000/api/mobile"
TOKEN_URL = "http://localhost:8000/api/token/"

# 1. Authentification
def get_token(username="operateur1", password="motdepasse123"):
    response = requests.post(TOKEN_URL, json={
        "username": username,
        "password": password
    })
    if response.status_code == 200:
        return response.json()["access"]
    raise Exception(f"Erreur authentification: {response.status_code}")

# 2. Test GET Article
def test_get_article(token, cod_barre="1234567890123"):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/transfert/article/",
        params={"cod_barre": cod_barre},
        headers=headers
    )
    print(f"GET Article - Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    return response.json()

# 3. Test Créer Transfert
def test_creer_transfert(token, cod_barre="1234567890123", emplacement="A-01-01", quantite=50):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "action": "creer",
        "cod_barre": cod_barre,
        "emplacement_source": emplacement,
        "quantite": quantite
    }
    response = requests.post(
        f"{BASE_URL}/transfert/article/",
        json=data,
        headers=headers
    )
    print(f"POST Créer Transfert - Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    if response.status_code == 201:
        return response.json()["transfert"]["id"]
    return None

# 4. Test Finaliser Transfert
def test_finaliser_transfert(token, transfert_id, emplacement_dest="B-02-03"):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "action": "finaliser",
        "transfert_id": transfert_id,
        "emplacement_destination": emplacement_dest
    }
    response = requests.post(
        f"{BASE_URL}/transfert/article/",
        json=data,
        headers=headers
    )
    print(f"POST Finaliser Transfert - Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

# 5. Test Annuler Transfert
def test_annuler_transfert(token, transfert_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        f"{BASE_URL}/transfert/annuler-mobile/{transfert_id}/",
        headers=headers
    )
    print(f"POST Annuler Transfert - Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

# Exécution des tests
if __name__ == "__main__":
    print("=== TESTS API TRANSFERT MOBILE ===\n")
    
    # 1. Authentification
    print("1. Authentification...")
    token = get_token()
    print(f"Token obtenu: {token[:20]}...\n")
    
    # 2. Test GET Article
    print("2. Test GET Article...")
    test_get_article(token)
    print()
    
    # 3. Test Créer Transfert
    print("3. Test Créer Transfert...")
    transfert_id = test_creer_transfert(token)
    print()
    
    if transfert_id:
        # 4. Test Finaliser Transfert
        print("4. Test Finaliser Transfert...")
        test_finaliser_transfert(token, transfert_id)
        print()
        
        # OU Annuler
        # print("4. Test Annuler Transfert...")
        # test_annuler_transfert(token, transfert_id)
```

**Installation** :
```bash
pip install requests
python test_transfert_mobile.py
```

---

## 9. CHECKLIST DE TESTS

### ✅ Tests à Effectuer

- [ ] **Authentification**
  - [ ] Obtenir token JWT avec credentials valides
  - [ ] Obtenir token JWT avec credentials invalides
  - [ ] Utiliser token expiré

- [ ] **Transfert Article**
  - [ ] GET article existant
  - [ ] GET article inexistant
  - [ ] POST créer transfert avec quantité valide
  - [ ] POST créer transfert avec quantité insuffisante
  - [ ] POST créer transfert avec emplacement bloqué
  - [ ] POST finaliser transfert valide
  - [ ] POST finaliser transfert expiré
  - [ ] POST finaliser avec emplacement destination bloqué
  - [ ] POST finaliser avec zone incompatible

- [ ] **Transfert LPN**
  - [ ] GET LPN existant
  - [ ] GET LPN inexistant
  - [ ] POST créer transfert LPN
  - [ ] POST finaliser transfert LPN

- [ ] **Gestion**
  - [ ] GET lister tous les transferts
  - [ ] GET lister avec filtres
  - [ ] POST annuler transfert en cours
  - [ ] POST annuler transfert déjà finalisé
  - [ ] POST annuler transfert d'un autre utilisateur

---

**Document généré le** : 2024  
**Version** : 1.0  
**Contact** : Équipe Backend WMS-V2

