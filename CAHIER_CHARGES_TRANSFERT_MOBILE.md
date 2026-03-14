# 📱 CAHIER DES CHARGES - MODULE TRANSFERT MOBILE

**Version** : 1.0  
**Date** : 2024  
**Projet** : WMS-V2 - Système de Gestion d'Entrepôt  
**Module** : Transfert Mobile (Article & LPN)  
**Public cible** : Équipe de Développement Mobile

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

```
Header: Authorization: Bearer <token>
```

### 4.2 Transfert par Article

#### 4.2.1 GET - Récupérer Détails Article et Emplacements

**Endpoint** : `GET /api/mobile/transfert/article/`

**Query Parameters** :
```
codebarres: string (required) - Code-barres de l'article
```

**Response 200 OK** :
```json
{
  "article": {
    "id": 123,
    "reference_article": "ART-001",
    "designation_article": "Article Test",
    "cod_bar1": "1234567890123",
    "famille_article": "Famille A",
    "unite_mesure": "PIECE"
  },
  "emplacements": [
    {
      "emplacement_id": 1,
      "reference_emplacement": "A-01-01",
      "stock_id": 456,
      "quantite_disponible_reelle": 100,
      "quantite_disponible_pour_transfert": 80,
      "quantite_reservee_commandes": 20,
      "quantite_reservee_transferts": 0,
      "zone": "Zone A",
      "type_emplacement": "PALETTE"
    }
  ],
  "total_disponible": 100,
  "total_disponible_pour_transfert": 80
}
```

**Response 404 Not Found** :
```json
{
  "error": {
    "code": "ARTICLE_NOT_FOUND",
    "message": "Article introuvable",
    "details": {
      "codebarres": "1234567890123"
    }
  }
}
```

#### 4.2.2 POST - Créer Transfert (Action: "creer")

**Endpoint** : `POST /api/mobile/transfert/article/`

**Body** :
```json
{
  "action": "creer",
  "codebarres": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 50,
  "generer_nouveau_lpn": false,
  "observation": "Transfert urgent"
}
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

**Response 400 Bad Request** :
```json
{
  "error": {
    "code": "STOCK_INSUFFISANT",
    "message": "Quantité disponible insuffisante pour transfert",
    "details": {
      "quantite_demandee": 50,
      "quantite_disponible_totale": 100,
      "quantite_reservee_commandes": 20,
      "quantite_reservee_transferts": 0,
      "quantite_disponible_pour_transfert": 80
    },
    "suggestion": "Quantité maximale transférable : 80"
  }
}
```

#### 4.2.3 POST - Finaliser Transfert (Action: "finaliser")

**Endpoint** : `POST /api/mobile/transfert/article/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 789,
  "emplacement_destination": "B-02-03",
  "generer_nouveau_lpn": false
}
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

**Response 400 Bad Request** :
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

### 4.3 Transfert par LPN

#### 4.3.1 GET - Récupérer Détails LPN

**Endpoint** : `GET /api/mobile/transfert/lpn/`

**Query Parameters** :
```
codebarres: string (required) - Code-barres de la LPN
```

**Response 200 OK** :
```json
{
  "lpn": {
    "id": 456,
    "codebarres": "LPN-001",
    "emplacement_actuel": "A-01-01",
    "date_creation": "2024-01-10T08:00:00Z"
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
  "emplacement_source": "A-01-01"
}
```

#### 4.3.2 POST - Créer Transfert LPN (Action: "creer")

**Endpoint** : `POST /api/mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "creer",
  "codebarres_lpn": "LPN-001",
  "emplacement_source": "A-01-01",
  "observation": "Transfert LPN complet"
}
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

#### 4.3.3 POST - Finaliser Transfert LPN (Action: "finaliser")

**Endpoint** : `POST /api/mobile/transfert/lpn/`

**Body** :
```json
{
  "action": "finaliser",
  "transfert_id": 790,
  "emplacement_destination": "B-02-03"
}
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

### 4.4 Consultation et Gestion

#### 4.4.1 GET - Lister les Transferts

**Endpoint** : `GET /api/mobile/transfert/liste/`

**Query Parameters** :
```
user: int (optional) - ID utilisateur (défaut: utilisateur connecté)
type: string (optional) - 'article' ou 'lpn'
statut: string (optional) - 'En cours', 'Transferer', 'Annuler'
page: int (optional) - Numéro de page (défaut: 1)
limit: int (optional) - Nombre d'éléments par page (défaut: 20)
sort: string (optional) - 'date', 'emplacement', 'article'
```

**Response 200 OK** :
```json
{
  "count": 10,
  "next": "http://api/transfert/liste/?page=2",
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
    }
  ]
}
```

#### 4.4.2 GET - Consulter un Transfert

**Endpoint** : `GET /api/mobile/transfert/consultation/<transfert_id>/`

**Response 200 OK** :
```json
{
  "transfert": {
    "id": 789,
    "type": "article",
    "reference_article": "ART-001",
    "emplacement_source": "A-01-01",
    "quantite_transferer": 50,
    "statut_transfert": "En cours",
    "date_debut_transfert": "2024-01-15T10:30:00Z",
    "timeout": 1800,
    "timeout_remaining": 1200,
    "expires_at": "2024-01-15T11:00:00Z",
    "user": "operateur1"
  },
  "can_finalize": true,
  "can_cancel": true
}
```

#### 4.4.3 POST - Annuler un Transfert

**Endpoint** : `POST /api/mobile/transfert/annuler-mobile/<transfert_id>/`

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

**Response 400 Bad Request** :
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

---

## 5. EXEMPLES D'UTILISATION

### 5.1 Scénario 1 : Transfert Article Simple

**Contexte** : Opérateur doit transférer 50 unités de l'article "ART-001" de l'emplacement "A-01-01" vers "B-02-03".

**Étape 1 : Récupérer les informations**
```http
GET /api/mobile/transfert/article/?codebarres=1234567890123
Authorization: Bearer <token>
```

**Réponse** :
```json
{
  "article": {
    "reference_article": "ART-001",
    "designation_article": "Article Test"
  },
  "emplacements": [
    {
      "reference_emplacement": "A-01-01",
      "quantite_disponible_pour_transfert": 100
    }
  ]
}
```

**Étape 2 : Créer le transfert**
```http
POST /api/mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "codebarres": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 50
}
```

**Réponse** :
```json
{
  "success": true,
  "transfert": {
    "id": 789,
    "statut_transfert": "En cours",
    "timeout": 1800
  }
}
```

**Étape 3 : Finaliser le transfert**
```http
POST /api/mobile/transfert/article/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "finaliser",
  "transfert_id": 789,
  "emplacement_destination": "B-02-03"
}
```

**Réponse** :
```json
{
  "success": true,
  "transfert": {
    "statut_transfert": "Transferer"
  },
  "message": "Transfert finalisé avec succès"
}
```

### 5.2 Scénario 2 : Transfert LPN avec Timeout

**Contexte** : Opérateur crée un transfert LPN mais oublie de le finaliser. Le système gère l'expiration.

**Étape 1 : Créer le transfert**
```http
POST /api/mobile/transfert/lpn/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "creer",
  "codebarres_lpn": "LPN-001",
  "emplacement_source": "A-01-01"
}
```

**Étape 2 : Tentative de finalisation après expiration (35 minutes)**
```http
POST /api/mobile/transfert/lpn/
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "finaliser",
  "transfert_id": 790,
  "emplacement_destination": "B-02-03"
}
```

**Réponse (Erreur)** :
```json
{
  "error": {
    "code": "TRANSFERT_EXPIRE",
    "message": "Le transfert a expiré",
    "details": {
      "transfert_id": 790,
      "temps_ecoule": 2100,
      "timeout": 1800
    },
    "suggestion": "Créez un nouveau transfert"
  }
}
```

**Étape 3 : Annuler le transfert expiré**
```http
POST /api/mobile/transfert/annuler-mobile/790/
Authorization: Bearer <token>
```

**Réponse** :
```json
{
  "success": true,
  "message": "Transfert annulé avec succès. Les quantités réservées ont été libérées."
}
```

### 5.3 Scénario 3 : Gestion des Conflits

**Contexte** : Deux opérateurs tentent de transférer le même stock simultanément.

**Opérateur 1 : Crée un transfert**
```http
POST /api/mobile/transfert/article/
{
  "action": "creer",
  "codebarres": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 80
}
```
✅ **Succès** : Transfert créé, 80 unités réservées

**Opérateur 2 : Tente de créer un transfert sur le même stock**
```http
POST /api/mobile/transfert/article/
{
  "action": "creer",
  "codebarres": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 50
}
```

**Réponse (Erreur)** :
```json
{
  "error": {
    "code": "TRANSFERT_EN_COURS",
    "message": "Un transfert est déjà en cours pour ce stock",
    "details": {
      "transfert_id": 789,
      "utilisateur": "operateur1"
    },
    "suggestion": "Annuler le transfert existant ou attendre sa finalisation"
  }
}
```

### 5.4 Scénario 4 : Transfert Partiel avec Nouveau LPN

**Contexte** : Opérateur transfère une partie du stock et génère un nouveau LPN.

**Étape 1 : Créer le transfert**
```http
POST /api/mobile/transfert/article/
{
  "action": "creer",
  "codebarres": "1234567890123",
  "emplacement_source": "A-01-01",
  "quantite": 30,
  "generer_nouveau_lpn": true
}
```

**Étape 2 : Finaliser avec nouveau LPN**
```http
POST /api/mobile/transfert/article/
{
  "action": "finaliser",
  "transfert_id": 791,
  "emplacement_destination": "B-02-03",
  "generer_nouveau_lpn": true
}
```

**Réponse** :
```json
{
  "success": true,
  "transfert": {
    "statut_transfert": "Transferer"
  },
  "lpn_destination": {
    "id": 999,
    "codebarres": "LPN-NEW-001",
    "emplacement": "B-02-03"
  },
  "message": "Transfert finalisé avec succès. Nouveau LPN créé."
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
    "message": "L'emplacement est bloqué",
    "details": {
      "emplacement": "A-01-01",
      "statut": "BLOQUER",
      "raison": "Inventaire en cours"
    },
    "suggestion": "Choisissez un autre emplacement"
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
| `/api/mobile/transfert/article/` | GET | Récupérer détails article |
| `/api/mobile/transfert/article/` | POST | Créer/Finaliser transfert article |
| `/api/mobile/transfert/lpn/` | GET | Récupérer détails LPN |
| `/api/mobile/transfert/lpn/` | POST | Créer/Finaliser transfert LPN |
| `/api/mobile/transfert/liste/` | GET | Lister les transferts |
| `/api/mobile/transfert/consultation/<id>/` | GET | Consulter un transfert |
| `/api/mobile/transfert/annuler-mobile/<id>/` | POST | Annuler un transfert |

### 8.2 Timeout et Expiration

- **Timeout par défaut** : 30 minutes (1800 secondes)
- **Vérification** : À chaque tentative de finalisation
- **Action si expiré** : Erreur `TRANSFERT_EXPIRE`, suggestion de créer un nouveau transfert

### 8.3 Réservation de Stock

- **Champ utilisé** : `quantite_reserver_transfert` (séparé de `quantite_reserver` pour commandes)
- **Lors de la création** : Quantité réservée
- **Lors de la finalisation** : Quantité libérée puis transfert exécuté
- **Lors de l'annulation** : Quantité libérée

### 8.4 Traçabilité

- **MouvementStock** : Créé à la création (statut "EN TRANSFERT") et mis à jour à la finalisation (statut "TRANSFERER")
- **Lien direct** : `MouvementStock.transfert_mobile` → `TransfertMobile`
- **Historique complet** : Toutes les opérations sont tracées avec utilisateur et timestamp

### 8.5 Conformité SAP WM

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

---

**Document généré le** : 2024  
**Version** : 1.0  
**Contact** : Équipe Backend WMS-V2

