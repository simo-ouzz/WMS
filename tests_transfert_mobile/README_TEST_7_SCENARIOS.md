# Script de Test - 7 Scénarios de Transfert Mobile

## 📋 Description

Ce script teste automatiquement 7 scénarios de transfert mobile en agissant comme un mobile et en communiquant avec le serveur backend.

**Serveur**: `http://168.231.111.101:8003/`

## 🚀 Utilisation

### Prérequis

- Python 3.7+
- Bibliothèque `requests` installée

```bash
pip install requests
```

### Exécution

```bash
python tests_transfert_mobile/test_7_scenarios_transfert.py
```

## 📊 Les 7 Scénarios

### Scénario 1 : Transfert Article Simple (PDATesting-04 avec LPN)
- **Article**: PDATesting-04 (3700100000049)
- **Source**: EMP010 (800 unités avec LPN-20251212-00003)
- **Destination**: EMP003
- **Quantité**: 100 unités (transfert partiel)
- **Type**: Transfert normal avec LPN

### Scénario 2 : Transfert Article avec LPN (PDATesting-02)
- **Article**: PDATesting-02 (3700100000025)
- **Source**: EMP006 (600 unités avec LPN-20251212-00005)
- **Destination**: EMP005
- **Quantité**: 200 unités (transfert partiel)
- **Type**: Transfert normal avec LPN

### Scénario 3 : Transfert LPN Complet
- **LPN**: LPN-20251212-00004
- **Source**: EMP010
- **Destination**: EMP003
- **Contenu**: PDATesting-04 (190 unités) + PDATesting-03 (733 unités)
- **Type**: Transfert LPN complet

### Scénario 4 : Transfert Article avec LPN (PDATesting-03)
- **Article**: PDATesting-03 (3700100000032)
- **Source**: EMP007 (50 unités avec LPN-20251212-00007)
- **Destination**: EMP009
- **Quantité**: 50 unités (transfert complet)
- **Type**: Transfert normal avec LPN

### Scénario 5 : Transfert Article sans LPN (PDATesting-01)
- **Article**: PDATesting-01 (3700100000018)
- **Source**: I-06-P1-09 (100 unités sans LPN)
- **Destination**: I-06-P1-08
- **Quantité**: 50 unités
- **Type**: Transfert normal sans LPN

### Scénario 6 : Test d'Erreur - Stock Insuffisant
- **Article**: PDATesting-01 (3700100000018)
- **Source**: I-06-P1-11 (10 unités disponibles)
- **Quantité demandée**: 50 unités
- **Type**: Test d'erreur (doit échouer avec `STOCK_INSUFFISANT`)

### Scénario 7 : Test d'Annulation
- **Article**: PDATesting-02 (3700100000025)
- **Source**: EMP008 (180 unités sans LPN)
- **Quantité**: 50 unités
- **Type**: Test d'annulation (création puis annulation)

## 🔧 Configuration

Les paramètres de configuration sont définis dans le script :

```python
BASE_URL = 'http://168.231.111.101:8003'
USERNAME = 'userpda2'
PASSWORD = 'Adminadmin@2025'
```

## 📝 Workflow de Test

Pour chaque scénario de transfert article :

1. **GET** `/mobile/transfert/article/` - Consultation de l'article
2. **POST** `/mobile/transfert/article/` (action: `creer`) - Création du transfert
3. **POST** `/mobile/transfert/article/` (action: `finaliser`) - Finalisation du transfert

Pour le scénario LPN :

1. **GET** `/mobile/transfert/lpn/` - Consultation du LPN
2. **POST** `/mobile/transfert/lpn/` (action: `creer`) - Création du transfert LPN
3. **POST** `/mobile/transfert/lpn/` (action: `finaliser`) - Finalisation du transfert LPN

Pour le scénario d'annulation :

1. **POST** `/mobile/transfert/article/` (action: `creer`) - Création du transfert
2. **POST** `/mobile/transfert/annuler-mobile/{id}/` - Annulation du transfert

## 📊 Résultats

Le script affiche :
- Le statut de chaque scénario (✅ Réussi / ❌ Échoué)
- Un résumé final avec le taux de réussite
- Les détails des erreurs en cas d'échec

## 🔍 Données de Stock Utilisées

Le script utilise les données de stock réelles du serveur :

| Article | Emplacement Source | Quantité | LPN | Statut |
|---------|-------------------|----------|-----|--------|
| PDATesting-04 | EMP010 | 800 | LPN-20251212-00003 | ACTIVER |
| PDATesting-02 | EMP006 | 600 | LPN-20251212-00005 | ACTIVER |
| PDATesting-02 | EMP008 | 180 | - | ACTIVER |
| PDATesting-03 | EMP007 | 50 | LPN-20251212-00007 | ACTIVER |
| PDATesting-01 | I-06-P1-09 | 100 | - | ACTIVER |
| PDATesting-01 | I-06-P1-11 | 10 | - | ACTIVER |

## ⚠️ Notes Importantes

- Le script modifie réellement les stocks sur le serveur
- Assurez-vous que les données de test sont correctes avant l'exécution
- Les transferts créés sont réels et peuvent affecter les stocks
- En cas d'erreur, vérifiez la connectivité réseau et les identifiants

## 🐛 Dépannage

### Erreur d'authentification
- Vérifiez les identifiants `USERNAME` et `PASSWORD`
- Vérifiez que l'utilisateur a les permissions MOBILE

### Erreur de connexion
- Vérifiez que le serveur est accessible : `http://168.231.111.101:8003/`
- Vérifiez votre connexion réseau

### Erreur de stock insuffisant
- Vérifiez que les stocks existent sur le serveur
- Vérifiez que les emplacements sont actifs (STATUT = ACTIVER)

## 📞 Support

En cas de problème, vérifiez :
1. Les logs du script
2. Les logs du serveur backend
3. La documentation API dans `TESTS_API_TRANSFERT_MOBILE.md`

