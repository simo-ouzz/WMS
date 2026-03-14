# 📱 CAHIER DES CHARGES - MODULE TRANSFERT MOBILE

**Version** : 2.0  
**Date** : 2025-12-12  
**Projet** : WMS-V2 - Système de Gestion d'Entrepôt  
**Module** : Transfert Mobile (Article & LPN)  
**Public cible** : Équipe de Développement Mobile

> **⚠️ Version Corrigée** : Ce document a été mis à jour pour corriger toutes les incohérences avec l'implémentation réelle du code. Tous les noms de paramètres correspondent exactement au code source.

---

## 📋 TABLE DES MATIÈRES

1. [Vue d'Ensemble](#1-vue-densemble)
2. [Architecture Technique](#2-architecture-technique)
3. [Processus Métier](#3-processus-métier)
4. [Spécifications API](#4-spécifications-api)
5. [Exemples d'Utilisation](#5-exemples-dutilisation)
6. [Gestion des Erreurs](#6-gestion-des-erreurs)
7. [Sécurité et Authentification](#7-sécurité-et-authentification)
8. [Annexes](#8-annexes)

---

## 1. VUE D'ENSEMBLE

### 1.1 Objectif

Le module **Transfert Mobile** permet aux opérateurs d'entrepôt d'effectuer des transferts de stock via une application mobile. Le système supporte deux types de transferts :

- **Transfert par Article** : Transfert d'une quantité spécifique d'un article
- **Transfert par LPN** : Transfert complet d'une LPN (License Plate Number)

### 1.2 Principes Fondamentaux

✅ **Workflow en 2 étapes** :
1. **Création/Réservation** : L'opérateur scanne l'article/LPN et l'emplacement source, déclare la quantité à transférer
2. **Finalisation** : L'opérateur scanne l'emplacement destination et valide le transfert

✅ **Réservation de stock** : Le stock est réservé lors de la création (champ `quantite_reserver_transfert`)
✅ **Timeout** : Chaque transfert a un timeout de 30 minutes par défaut
✅ **Traçabilité complète** : Tous les mouvements sont enregistrés dans `MouvementStock`
✅ **Conformité SAP WM** : Respect des standards SAP Warehouse Management

### 1.3 Statuts de Transfert

| Statut | Description |
|--------|-------------|
| `En cours` | Transfert créé, en attente de finalisation |
| `Transferer` | Transfert finalisé avec succès |
| `Annuler` | Transfert annulé par l'opérateur |

---

## 2. ARCHITECTURE TECHNIQUE

### 2.1 Modèles de Données

#### 2.1.1 TransfertMobile

```python
class TransfertMobile(models.Model):
    # Informations article
    reference_article = ForeignKey(Article)
    ancien_reference_emplacement = ForeignKey(Emplacement)  # Source
    ancien_stock_id = ForeignKey(Stock)  # Stock source
    
    # Informations LPN
    lpn = ForeignKey(Lpn, null=True)
    is_lpn_transfert = BooleanField(default=False)
    
    # Quantité et statut
    quantite_transferer = IntegerField()
    statut_transfert = CharField(choices=[
        ('En cours', 'En cours'),
        ('Transferer', 'Transferer'),
        ('Annuler', 'Annuler')
    ])
    
    # Options
    generer_nouveau_lpn = BooleanField(default=False)
    observation = TextField(blank=True)
    
    # Traçabilité
    user = ForeignKey(User)  # Opérateur
    date_debut_transfert = DateTimeField()
    date_statut_en_cours = DateTimeField()
    date_statut_transferer = DateTimeField(null=True)
    date_statut_annuler = DateTimeField(null=True)
```

#### 2.1.2 Stock (Champs liés)

```python
class Stock(models.Model):
    quantiter_dispo = IntegerField()  # Stock disponible
    quantite_reserver = IntegerField()  # Réservé par commandes
    quantite_reserver_transfert = IntegerField()  # ✅ Réservé par transferts
    
    @property
    def quantite_disponible_pour_transfert(self):
        """Quantité disponible pour transfert (disponible - réservé commandes)"""
        return self.quantiter_dispo - self.quantite_reserver
```

### 2.2 Services

#### 2.2.1 TransfertService

Service centralisé pour la logique de transfert :

```python
class TransfertService:
    @staticmethod
    def transferer_article(
        stock_source,
        emplacement_dest,
        quantite,
        user,
        generer_nouveau_lpn=False,
        transfert_mobile=None
    )
    
    @staticmethod
    def transferer_lpn_complet(
        lpn,
        emplacement_source,
        emplacement_dest,
        user,
        transfert_mobile=None
    )
```

---

## 3. PROCESSUS MÉTIER

### 3.1 Transfert par Article

#### 3.1.1 Workflow Complet

```
┌─────────────────────────────────────────────────────────────┐
│                    TRANSFERT PAR ARTICLE                     │
└─────────────────────────────────────────────────────────────┘

ÉTAPE 1 : CRÉATION/RÉSERVATION
├─ 1.1. Opérateur scanne code-barres article
├─ 1.2. Système affiche :
│       - Désignation article
│       - Liste des emplacements avec stock disponible
│       - Quantité disponible pour transfert (ATP)
├─ 1.3. Opérateur scanne emplacement source
├─ 1.4. Opérateur déclare quantité à transférer
├─ 1.5. Système :
│       ✅ Vérifie disponibilité (ATP)
│       ✅ Vérifie emplacement source (non bloqué)
│       ✅ Réserve quantité (quantite_reserver_transfert)
│       ✅ Crée TransfertMobile (statut: "En cours")
│       ✅ Crée MouvementStock (statut: "EN TRANSFERT")
│       ✅ Retourne timeout (30 min)
└─ 1.6. Opérateur se déplace vers emplacement destination

ÉTAPE 2 : FINALISATION
├─ 2.1. Opérateur scanne emplacement destination
├─ 2.2. Système :
│       ✅ Re-vérifie disponibilité (ATP)
│       ✅ Vérifie emplacement destination :
│          - Non bloqué
│          - Zone compatible
│          - Capacité suffisante
│          - Type compatible
│       ✅ Libère réservation (quantite_reserver_transfert)
│       ✅ Exécute transfert (via TransfertService)
│       ✅ Met à jour TransfertMobile (statut: "Transferer")
│       ✅ Met à jour MouvementStock (statut: "TRANSFERER")
│       ✅ Crée stock destination si nécessaire
└─ 2.3. Confirmation avec détails du transfert
```

#### 3.1.2 Règles de Validation

**Lors de la création :**
- ✅ Stock disponible (ATP) >= quantité demandée
- ✅ Emplacement source non bloqué
- ✅ Pas de transfert en cours sur le même stock
- ✅ Quantité > 0

**Lors de la finalisation :**
- ✅ Transfert existe et statut = "En cours"
- ✅ Transfert non expiré (timeout)
- ✅ Stock toujours disponible (ATP)
- ✅ Emplacement destination :
  - Non bloqué
  - Zone compatible avec article
  - Capacité suffisante
  - Type compatible

### 3.2 Transfert par LPN

#### 3.2.1 Workflow Complet

```
┌─────────────────────────────────────────────────────────────┐
│                    TRANSFERT PAR LPN                         │
└─────────────────────────────────────────────────────────────┘

ÉTAPE 1 : CRÉATION/RÉSERVATION
├─ 1.1. Opérateur scanne code-barres LPN
├─ 1.2. Système affiche :
│       - Détails LPN
│       - Liste des articles dans la LPN
│       - Emplacement source actuel
│       - Quantités disponibles (ATP) pour chaque article
├─ 1.3. Opérateur scanne emplacement source (vérification)
├─ 1.4. Système :
│       ✅ Vérifie disponibilité ATP pour TOUS les articles
│       ✅ Vérifie emplacement source (non bloqué)
│       ✅ Réserve quantités (quantite_reserver_transfert)
│       ✅ Crée TransfertMobile (statut: "En cours", is_lpn_transfert=True)
│       ✅ Crée MouvementStock pour chaque article (statut: "EN TRANSFERT")
│       ✅ Retourne timeout (30 min)
└─ 1.5. Opérateur se déplace vers emplacement destination

ÉTAPE 2 : FINALISATION
├─ 2.1. Opérateur scanne emplacement destination
├─ 2.2. Système :
│       ✅ Re-vérifie disponibilité ATP pour TOUS les articles
│       ✅ Vérifie emplacement destination :
│          - Non bloqué
│          - Capacité suffisante (pour tous les articles)
│          - Type compatible
│       ✅ Libère réservations (quantite_reserver_transfert)
│       ✅ Exécute transfert (via TransfertService.transferer_lpn_complet)
│       ✅ Met à jour TransfertMobile (statut: "Transferer")
│       ✅ Met à jour MouvementStock (statut: "TRANSFERER")
│       ✅ Met à jour LPN (nouvel emplacement)
└─ 2.3. Confirmation avec détails du transfert
```

#### 3.2.2 Règles de Validation

**Lors de la création :**
- ✅ Tous les articles de la LPN ont stock disponible (ATP) >= quantité
- ✅ Emplacement source non bloqué
- ✅ Pas de transfert en cours sur la même LPN
- ✅ LPN existe et est valide

**Lors de la finalisation :**
- ✅ Transfert existe et statut = "En cours"
- ✅ Transfert non expiré (timeout)
- ✅ Tous les stocks toujours disponibles (ATP)
- ✅ Emplacement destination :
  - Non bloqué
  - Capacité suffisante pour tous les articles
  - Type compatible

---

## 4. SPÉCIFICATIONS API

### 4.1 Authentification

Toutes les API nécessitent une authentification JWT :

**Endpoint d'authentification** : `POST /mobile/api/token/`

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

**Header requis pour toutes les requêtes** :
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

### 4.2 Transfert par Article

#### 4.2.1 GET - Récupérer Détails Article et Emplacements

**Endpoint** : `GET /mobile/transfert/article/`

**Query Parameters** :
```
cod_barre: string (required) - Code-barres de l'article
```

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
      "quantite_disponible": 800,
      "quantite_reservee_commandes": 0,
      "quantite_reservee_transferts": 0,
      "quantite_disponible_pour_transfert": 800,
      "quantite_totale": 800,
      "lpn": "LPN-20251212-00003",
      "n_lot": null,
      "dlc": null,
      "has_multiple_stocks": false
    }
  ],
  "message": "Sélectionnez l'emplacement source. Si plusieurs lots au même emplacement, précisez le stock_id lors de la création du transfert."
}
```

**Response 404 Not Found** :
```json
{
  "error": "Article non trouvé: 3700100000049"
}
```

#### 4.2.2 POST - Créer Transfert (Action: "creer")

**Endpoint** : `POST /mobile/transfert/article/`

**Body** :
```json
{
  "action": "creer",
  "cod_barre": "3700100000049",
  "emplacement_source": "EMP010",
  "quantite": 100,
  "generer_nouveau_lpn": false,
  "observation": "Test automatique - Scénario 1"
}
```

**Paramètres** :
- `action` (required) : `"creer"`
- `cod_barre` (required) : Code-barres de l'article
- `emplacement_source` (required) : Référence de l'emplacement source
- `quantite` (required) : Quantité à transférer
- `generer_nouveau_lpn` (optional) : `true` pour générer un nouveau LPN (défaut: `false`)
- `observation` (optional) : Observation libre
- `stock_id` (optional) : ID du stock spécifique (si plusieurs lots au même emplacement)

**Response 201 Created** :
```json
{
  "transfert": {
    "id": 3,
    "statut_transfert": "En cours"
  }
}
```

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 100,
      "quantite_disponible_totale": 800,
      "quantite_reservee_commandes": 0,
      "quantite_reservee_transferts": 0,
      "quantite_disponible_pour_transfert": 800
    },
    "suggestion": "Quantité maximale transférable : 800"
  }
}
```

**Autres codes d'erreur possibles** :
- `EMPLACEMENT_BLOQUE` : Emplacement source bloqué
- `TRANSFERT_EN_COURS` : Un transfert est déjà en cours pour ce stock
- `QUANTITE_INVALIDE` : La quantité doit être supérieure à 0

#### 4.2.3 POST - Finaliser Transfert (Action: "finaliser")

**Endpoint** : `POST /mobile/transfert/article/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 3,
  "emplacement_dest": "EMP003",
  "generer_nouveau_lpn": false
}
```

**Paramètres** :
- `action` (required) : `"finaliser"`
- `transfert_id` (required) : ID du transfert à finaliser
- `emplacement_dest` (required) : Référence de l'emplacement destination
- `generer_nouveau_lpn` (optional) : `true` pour générer un nouveau LPN (défaut: `false`)

**Response 200 OK** :
```json
{
  "transfert": {
    "id": 3,
    "statut_transfert": "Transferer"
  }
}
```

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "TRANSFERT_EXPIRE",
    "message": "Le transfert a expiré",
    "details": {
      "transfert_id": 3,
      "date_creation": "2025-12-12T10:30:00Z",
      "timeout": 1800,
      "expires_at": "2025-12-12T11:00:00Z",
      "temps_ecoule": 1900
    },
    "suggestion": "Créez un nouveau transfert"
  }
}
```

**Autres codes d'erreur possibles** :
- `TRANSFERT_NOT_FOUND` : Transfert introuvable ou déjà finalisé
- `EMPLACEMENT_BLOQUE` : Emplacement destination bloqué
- `ZONE_INCOMPATIBLE` : Zone incompatible avec l'article
- `CAPACITE_INSUFFISANTE` : Capacité insuffisante

### 4.3 Transfert par LPN

#### 4.3.1 GET - Récupérer Détails LPN

**Endpoint** : `GET /mobile/transfert/lpn/`

**Query Parameters** :
```
lpn: string (required) - Code de la LPN
```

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
      "reference_emplacement": "EMP010",
      "articles": [
        {
          "reference_article": "PDATesting-04",
          "designation": "Test Article 4 - Spare Part",
          "quantite": 190,
          "n_lot": null,
          "dlc": null
        },
        {
          "reference_article": "PDATesting-03",
          "designation": "Test Article 3 - Traceable",
          "quantite": 733,
          "n_lot": null,
          "dlc": null
        }
      ],
      "nombre_articles": 2,
      "quantite_totale": 923
    }
  ]
}
```

**Response 404 Not Found** :
```json
{
  "error": "LPN LPN-20251212-00004 non trouvé ou vide"
}
```

#### 4.3.2 POST - Créer Transfert LPN (Action: "creer")

**Endpoint** : `POST /mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "creer",
  "lpn": "LPN-20251212-00004",
  "emplacement_source": "EMP010",
  "observation": "Transfert LPN complet"
}
```

**Paramètres** :
- `action` (required) : `"creer"`
- `lpn` (required) : Code de la LPN
- `emplacement_source` (required) : Référence de l'emplacement source
- `observation` (optional) : Observation libre

**Response 201 Created** :
```json
{
  "transfert": {
    "id": 5,
    "statut_transfert": "En cours"
  }
}
```

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "LPN_NOT_FOUND",
    "message": "LPN non trouvé",
    "details": {
      "lpn": "LPN-20251212-00004",
      "emplacement": "EMP010"
    }
  }
}
```

#### 4.3.3 POST - Finaliser Transfert LPN (Action: "finaliser")

**Endpoint** : `POST /mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 5,
  "emplacement_dest": "EMP003"
}
```

**Paramètres** :
- `action` (required) : `"finaliser"`
- `transfert_id` (required) : ID du transfert à finaliser
- `emplacement_dest` (required) : Référence de l'emplacement destination

**Response 200 OK** :
```json
{
  "transfert": {
    "id": 5,
    "statut_transfert": "Transferer"
  }
}
```

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "TRANSFERT_EXPIRE",
    "message": "Le transfert a expiré",
    "suggestion": "Créez un nouveau transfert"
  }
}
```

### 4.4 Consultation et Gestion

#### 4.4.1 POST - Annuler un Transfert

**Endpoint** : `POST /mobile/transfert/annuler-mobile/<transfert_id>/`

**Exemple** :
```http
POST /mobile/transfert/annuler-mobile/3/
Authorization: Bearer <token>
```

**Response 200 OK** :
```json
{
  "success": true,
  "transfert": {
    "id": 3,
    "statut_transfert": "Annuler"
  },
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "TRANSFERT_DEJA_FINALISE",
    "message": "Impossible d'annuler un transfert déjà finalisé",
    "details": {
      "transfert_id": 3,
      "statut_actuel": "Transferer"
    }
  }
}
```

---

## 5. EXEMPLES D'UTILISATION

### 5.1 Scénario 1 : Transfert Article Simple avec LPN

**Contexte** : Opérateur doit transférer 100 unités de PDATesting-04 (avec LPN) de EMP010 vers EMP003.

**Étape 1 : Récupérer les informations**
```http
GET /mobile/transfert/article/?cod_barre=3700100000049
Authorization: Bearer <token>
```

**Réponse** :
```json
{
  "article": {
    "reference": "PDATesting-04",
    "designation": "Test Article 4 - Spare Part"
  },
  "emplacements": [
    {
      "reference_emplacement": "EMP010",
      "quantite_disponible_pour_transfert": 800,
      "lpn": "LPN-20251212-00003"
    }
  ]
}
```

**Étape 2 : Créer le transfert**
```http
POST /mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "cod_barre": "3700100000049",
  "emplacement_source": "EMP010",
  "quantite": 100,
  "generer_nouveau_lpn": false,
  "observation": "Test automatique - Scénario 1"
}
```

**Réponse** :
```json
{
  "transfert": {
    "id": 3,
    "statut_transfert": "En cours"
  }
}
```

**Étape 3 : Finaliser le transfert**
```http
POST /mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "finaliser",
  "transfert_id": 3,
  "emplacement_dest": "EMP003",
  "generer_nouveau_lpn": false
}
```

**Réponse** :
```json
{
  "transfert": {
    "id": 3,
    "statut_transfert": "Transferer"
  }
}
```

### 5.2 Scénario 2 : Transfert LPN Complet

**Contexte** : Opérateur transfère un LPN complet contenant plusieurs articles.

**Étape 1 : Récupérer les détails du LPN**
```http
GET /mobile/transfert/lpn/?lpn=LPN-20251212-00004
Authorization: Bearer <token>
```

**Réponse** :
```json
{
  "lpn": "LPN-20251212-00004",
  "emplacements": [
    {
      "reference_emplacement": "EMP010",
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

**Étape 2 : Créer le transfert LPN**
```http
POST /mobile/transfert/lpn/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "lpn": "LPN-20251212-00004",
  "emplacement_source": "EMP010"
}
```

**Réponse** :
```json
{
  "transfert": {
    "id": 5,
    "statut_transfert": "En cours"
  }
}
```

**Étape 3 : Finaliser le transfert LPN**
```http
POST /mobile/transfert/lpn/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "finaliser",
  "transfert_id": 5,
  "emplacement_dest": "EMP003"
}
```

**Réponse** :
```json
{
  "transfert": {
    "id": 5,
    "statut_transfert": "Transferer"
  }
}
```

### 5.3 Scénario 3 : Test d'Erreur - Stock Insuffisant

**Contexte** : Opérateur tente de transférer plus que le stock disponible.

**Requête** :
```http
POST /mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "cod_barre": "3700100000018",
  "emplacement_source": "I-06-P1-11",
  "quantite": 50
}
```

**Réponse (Erreur 400)** :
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

### 5.4 Scénario 4 : Test d'Annulation

**Contexte** : Opérateur crée un transfert puis l'annule.

**Étape 1 : Créer le transfert**
```http
POST /mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "cod_barre": "3700100000025",
  "emplacement_source": "EMP008",
  "quantite": 50,
  "observation": "Test automatique - Scénario 7 (annulation)"
}
```

**Réponse** :
```json
{
  "transfert": {
    "id": 7,
    "statut_transfert": "En cours"
  }
}
```

**Étape 2 : Annuler le transfert**
```http
POST /mobile/transfert/annuler-mobile/7/
Authorization: Bearer <token>
```

**Réponse** :
```json
{
  "success": true,
  "transfert": {
    "id": 7,
    "statut_transfert": "Annuler"
  },
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

### 5.5 Scénario 5 : Gestion des Conflits

**Contexte** : Deux opérateurs tentent de transférer le même stock simultanément.

**Opérateur 1 : Crée un transfert**
```http
POST /mobile/transfert/article/
{
  "action": "creer",
  "cod_barre": "3700100000025",
  "emplacement_source": "EMP006",
  "quantite": 200
}
```
✅ **Succès** : Transfert créé, 200 unités réservées

**Opérateur 2 : Tente de créer un transfert sur le même stock**
```http
POST /mobile/transfert/article/
{
  "action": "creer",
  "cod_barre": "3700100000025",
  "emplacement_source": "EMP006",
  "quantite": 100
}
```

**Réponse (Erreur 400)** :
```json
{
  "error": {
    "code": "TRANSFERT_EN_COURS",
    "message": "Un transfert est déjà en cours pour ce stock",
    "details": {
      "transfert_id": 4,
      "utilisateur": "userpda2"
    },
    "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
  }
}
```

---

## 6. GESTION DES ERREURS

### 6.1 Codes d'Erreur

| Code | Description | HTTP Status |
|------|-------------|-------------|
| `ARTICLE_NOT_FOUND` | Article introuvable | 404 |
| `LPN_NOT_FOUND` | LPN introuvable | 404 |
| `STOCK_INSUFFISANT` | Stock insuffisant | 400 |
| `EMPLACEMENT_BLOQUE` | Emplacement bloqué | 400 |
| `TRANSFERT_EN_COURS` | Transfert déjà en cours | 400 |
| `TRANSFERT_EXPIRE` | Transfert expiré | 400 |
| `TRANSFERT_NOT_FOUND` | Transfert introuvable | 404 |
| `TRANSFERT_DEJA_FINALISE` | Transfert déjà finalisé | 400 |
| `EMPLACEMENT_INVALIDE` | Emplacement invalide | 400 |
| `ZONE_INCOMPATIBLE` | Zone incompatible | 400 |
| `CAPACITE_INSUFFISANTE` | Capacité insuffisante | 400 |
| `QUANTITE_INVALIDE` | Quantité invalide | 400 |

### 6.2 Format d'Erreur Standard

Toutes les erreurs suivent ce format :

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

### 6.3 Exemples d'Erreurs

**Stock insuffisant** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 100,
      "quantite_disponible_pour_transfert": 50,
      "quantite_reservee_commandes": 30,
      "quantite_reservee_transferts": 20
    },
    "suggestion": "Quantité maximale transférable : 50"
  }
}
```

**Emplacement bloqué** :
```json
{
  "error": {
    "code": "EMPLACEMENT_BLOQUE",
    "message": "Emplacement source bloqué",
    "details": {
      "emplacement": "EMP001",
      "statut": "BLOQUER"
    },
    "suggestion": "Choisir un autre emplacement source"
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
      "transfert_id": 4,
      "utilisateur": "userpda2"
    },
    "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
  }
}
```

---

## 7. SÉCURITÉ ET AUTHENTIFICATION

### 7.1 Authentification JWT

Toutes les API nécessitent un token JWT valide dans le header :

```
Authorization: Bearer <token>
```

**Endpoint d'authentification** : `POST /mobile/api/token/`

### 7.2 Permissions

- **MobileUserPermission** : Seuls les utilisateurs avec profil "MOBILE" peuvent accéder aux APIs
- **Propriété** : Un utilisateur ne peut annuler que ses propres transferts

### 7.3 Validation des Données

- ✅ Validation des quantités (positif, non nul)
- ✅ Validation des emplacements (existence, statut)
- ✅ Validation des articles (existence, statut)
- ✅ Validation des LPN (existence, validité)
- ✅ Protection contre les race conditions (`select_for_update()`)

---

## 8. ANNEXES

### 8.1 URLs des Endpoints

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/mobile/api/token/` | POST | Obtenir token JWT |
| `/mobile/transfert/article/` | GET | Récupérer détails article |
| `/mobile/transfert/article/` | POST | Créer/Finaliser transfert article |
| `/mobile/transfert/lpn/` | GET | Récupérer détails LPN |
| `/mobile/transfert/lpn/` | POST | Créer/Finaliser transfert LPN |
| `/mobile/transfert/annuler-mobile/<id>/` | POST | Annuler un transfert |

### 8.2 Nomenclature des Paramètres

**✅ Paramètres Corrects (utilisés dans le code)** :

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
| `stock_id` | integer | ID du stock (optionnel) |

**❌ Paramètres Incorrects (à ne PAS utiliser)** :
- `codebarres` → utiliser `cod_barre`
- `codebarres_lpn` → utiliser `lpn`
- `emplacement_destination` → utiliser `emplacement_dest`

### 8.3 Timeout et Expiration

- **Timeout par défaut** : 30 minutes (1800 secondes)
- **Vérification** : À chaque tentative de finalisation
- **Action si expiré** : Erreur `TRANSFERT_EXPIRE`, suggestion de créer un nouveau transfert

### 8.4 Réservation de Stock

- **Champ utilisé** : `quantite_reserver_transfert` (séparé de `quantite_reserver` pour commandes)
- **Lors de la création** : Quantité réservée
- **Lors de la finalisation** : Quantité libérée puis transfert exécuté
- **Lors de l'annulation** : Quantité libérée

### 8.5 Traçabilité

- **MouvementStock** : Créé à la création (statut "EN TRANSFERT") et mis à jour à la finalisation (statut "TRANSFERER")
- **Lien direct** : `MouvementStock.transfert_mobile` → `TransfertMobile`
- **Historique complet** : Toutes les opérations sont tracées avec utilisateur et timestamp

### 8.6 Conformité SAP WM

Le module respecte les standards SAP Warehouse Management :
- ✅ Workflow en 2 étapes (création → finalisation)
- ✅ Réservation de stock séparée (transferts vs commandes)
- ✅ Validation complète des emplacements (zone, capacité, type)
- ✅ Gestion des timeouts
- ✅ Traçabilité complète
- ✅ Protection contre les race conditions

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

### Exemples de Code (Python)

**Authentification** :
```python
import requests

BASE_URL = 'http://168.231.111.101:8003'
login_url = f'{BASE_URL}/mobile/api/token/'
response = requests.post(login_url, json={
    'username': 'userpda2',
    'password': 'Adminadmin@2025'
})
jwt_token = response.json().get('access')
```

**Créer un transfert** :
```python
headers = {
    'Authorization': f'Bearer {jwt_token}',
    'Content-Type': 'application/json'
}
response = requests.post(
    f'{BASE_URL}/mobile/transfert/article/',
    json={
        'action': 'creer',
        'cod_barre': '3700100000049',
        'emplacement_source': 'EMP010',
        'quantite': 100
    },
    headers=headers
)
transfert_id = response.json().get('transfert', {}).get('id')
```

**Finaliser un transfert** :
```python
response = requests.post(
    f'{BASE_URL}/mobile/transfert/article/',
    json={
        'action': 'finaliser',
        'transfert_id': transfert_id,
        'emplacement_dest': 'EMP003'
    },
    headers=headers
)
```

---

## 📌 CHANGELOG

### Version 2.0 (2025-12-12)

- ✅ Correction de tous les noms de paramètres pour correspondre au code réel
- ✅ `codebarres` → `cod_barre`
- ✅ `codebarres_lpn` → `lpn`
- ✅ `emplacement_destination` → `emplacement_dest`
- ✅ Ajout d'exemples basés sur les tests réels
- ✅ Ajout de la section "Nomenclature des Paramètres"
- ✅ Mise à jour de tous les exemples d'utilisation

### Version 1.0 (2024)

- Version initiale

---

**Document généré le** : 2025-12-12  
**Version** : 2.0  
**Contact** : Équipe Backend WMS-V2  
**Base de référence** : Code source réel (`mobile/views.py`) et tests (`test_7_scenarios_transfert.py`)

