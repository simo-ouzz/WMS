# Spécification – Génération de LPN (Pré-impression & Transfert Web)

**Objet** : Concevoir un service de génération de LPN conforme aux pratiques SAP WM/EWM, couvrant :  
1) Pré-impression de LPN pour affectation PDA à la réception  
2) Génération de LPN pour transferts web (cas partiels / sans LPN)  

---

## 1. Règles SAP WM à respecter
- Un LPN (License Plate Number) identifie une unité logistique (palette, carton…).  
- Unicité globale : aucun doublon dans `Stock` ni `MouvementStock`.  
- Format lisible et séquentiel, horodaté : recommandé `LPN-YYYYMMDD-NNNNN`.  
- Pas de saisie libre en production : le système génère, l’opérateur scanne ou sélectionne.  
- Traçabilité : LPN propagé vers `Stock.lpn` et `MouvementStock.lpn`.  

---

## 2. Composants à ajouter

### 2.1 Utilitaire de génération
- Fichier : `master/utils_lpn.py`
- Fonction principale : `generate_unique_lpn(prefix="LPN", date=None) -> str`
- Règles :
  - Format : `f"{prefix}-{YYYYMMDD}-{seq:05d}"`.
  - Recherche du dernier LPN de la journée (prefix+date) dans `Stock` **et** `MouvementStock`.
  - Incrément séquentiel, boucle d’unicité (while exists).
  - Paramètre `prefix` pour variantes (ex. `LPN`, `XDOCK`, `RET`).

### 2.2 Modèle optionnel pour pré-impression (pool)
- Nouveau modèle : `LpnPool` (app `master` ou dédiée)
  - `code` (CharField, unique, index)
  - `statut` (choices : `DISPONIBLE`, `AFFECTE`, `CONSUME`)
  - `source` (choices : `PRE_IMPRESSION`, `TRANSFERT`, `AUTRE`)
  - `date_generation`, `date_affectation`, `date_consommation`
  - `meta` JSON (optionnel : opérateur, lot de génération)
- Rôle : stocker les LPN pré-générés avant usage ; marquer l’état lors de l’affectation PDA ou transfert.

### 2.3 API Pré-impression (PDA / Admin)
- Endpoint (REST) : `POST /lpn/generer`
  - Input : `nb=100`, `prefix="LPN"`, `longueur=5` (séquence), `commentaire` (optionnel)
  - Effet : génère `nb` LPN, les insère dans `LpnPool` (statut `DISPONIBLE`)
  - Retour : liste des LPN générés (ou export CSV/PDF pour impression)
- Endpoint : `GET /lpn/disponibles?limit=...` pour liste à imprimer ou associer.

### 2.4 Affectation PDA à la réception
- Point d’intégration existant : `POST /mobile/rangement/lpn` ou logique de réception PDA.
- Evolution :
  - Lors du scan LPN : vérifier `LpnPool` si on impose l’usage des pré-imprimés.
  - Marquer `LpnPool.statut = AFFECTE` + `date_affectation`.
  - Injecter le LPN dans `ReceptionPdaMobile.lpn` puis dans `Stock.lpn` lors de la validation.
  - Si LPN non trouvé et policy = “preprint only” ⇒ refuser ; sinon permettre génération à la volée (optionnel).

### 2.5 Génération LPN pour transferts web
- Point d’intégration : `etat_stock/views.py::TransfereArticle`
- Cas concernés :
  - CAS 2 (split partiel avec LPN) : générer un **nouveau** LPN pour la partie transférée.
  - CAS 5 (stock sans LPN → transfert avec LPN) : générer un nouveau LPN pour la destination.
- Appeler `generate_unique_lpn()` directement (pas besoin de `LpnPool`, car c’est une génération “transactionnelle”).

---

## 3. Flux fonctionnels

### 3.1 Pré-impression et affectation PDA (réception)
1) Admin génère un lot : `POST /lpn/generer { nb: 200, prefix: "LPN" }`
2) Les étiquettes sont imprimées (code-barres/QR) avec ces LPN.
3) En réception PDA : l’opérateur scanne un LPN pré-imprimé.
4) Le système vérifie qu’il est `DISPONIBLE`, le marque `AFFECTE`, et le rattache à la ligne de réception / rangement.
5) À la validation du rangement, le LPN est copié en `Stock.lpn` et journalisé dans `MouvementStock.lpn`.

### 3.2 Génération LPN pour transfert web
1) Sur l’écran transfert (`TransfereArticle`), si mode “partiel avec LPN” (CAS 2) ou “générer LPN” (CAS 5) :
2) Appeler `generate_unique_lpn()` pour créer le LPN destination.
3) Créer/mettre à jour le stock destination avec ce LPN ; décrémenter la source.
4) Créer le mouvement `TRANSFERT` en gardant la référence transfert et le LPN.

---

## 4. Détails d’implémentation (proposés)

### 4.1 Utilitaire
```python
# master/utils_lpn.py
from datetime import datetime
from master.models import Stock, MouvementStock

def generate_unique_lpn(prefix="LPN", date=None):
    date_str = (date or datetime.now()).strftime("%Y%m%d")
    base = f"{prefix}-{date_str}-"
    last = (
        Stock.objects.filter(lpn__startswith=base)
        .order_by("-lpn")
        .first()
        or MouvementStock.objects.filter(lpn__startswith=base)
        .order_by("-lpn")
        .first()
    )
    seq = 1
    if last and last.lpn:
        try:
            seq = int(last.lpn.split("-")[-1]) + 1
        except Exception:
            seq = 1
    candidate = f"{base}{seq:05d}"
    while Stock.objects.filter(lpn=candidate).exists() or MouvementStock.objects.filter(lpn=candidate).exists():
        seq += 1
        candidate = f"{base}{seq:05d}"
    return candidate
```

### 4.2 Modèle LpnPool (optionnel mais recommandé pour pré-impression)
```python
# master/models.py (ou app dédiée)
class LpnPool(models.Model):
    STATUTS = (
        ("DISPONIBLE", "Disponible"),
        ("AFFECTE", "Affecté"),
        ("CONSUME", "Consommé"),
    )
    code = models.CharField(max_length=40, unique=True, db_index=True)
    statut = models.CharField(max_length=15, choices=STATUTS, default="DISPONIBLE")
    source = models.CharField(max_length=20, default="PRE_IMPRESSION")
    date_generation = models.DateTimeField(auto_now_add=True)
    date_affectation = models.DateTimeField(null=True, blank=True)
    date_consommation = models.DateTimeField(null=True, blank=True)
    meta = models.JSONField(null=True, blank=True)
```

### 4.3 API pré-impression (exemple DRF)
```python
# lpn/views.py (exemple)
class LpnGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request):
        nb = int(request.data.get("nb", 100))
        prefix = request.data.get("prefix", "LPN")
        generated = []
        for _ in range(nb):
            code = generate_unique_lpn(prefix=prefix)
            LpnPool.objects.create(code=code, source="PRE_IMPRESSION")
            generated.append(code)
        return Response({"generated": generated}, status=201)
```

### 4.4 Validation côté PDA (réception)
- Lors du scan d’un LPN :
  - Vérifier `LpnPool` si policy “pré-imprimés uniquement”.
  - Sinon, accepter un LPN scanné mais vérifier `validate_lpn` (format) + unicité en base.

### 4.5 Intégration transfert web
- Dans `TransfereArticle` :
  - CAS 2 (split) / CAS 5 (stock sans LPN mais génération) : appeler `generate_unique_lpn()`.
  - Conserver la référence transfert (UUID), journaliser dans `MouvementStock` avec le LPN généré.

---

## 5. Gouvernance & contrôle
- Stratégie : **pré-imprimés recommandés** pour la réception (réduction d’erreurs), génération “à la volée” autorisée pour transferts internes.
- KPI : taux d’utilisation des LPN pré-imprimés vs générés à la volée, doublons détectés (doivent rester à 0).
- Impression : prévoir export CSV/PDF depuis le lot généré pour tirage étiquettes (code-barres/QR).

---

## 6. Étapes recommandées
1) Ajouter `master/utils_lpn.py` + tests unitaires sur collisions et format.  
2) (Optionnel) Créer `LpnPool` + API de génération + endpoint liste disponibles.  
3) Adapter réception PDA : vérification pool + affectation LPN + statut `AFFECTE`.  
4) Adapter transfert web : appel à `generate_unique_lpn()` pour CAS 2 et CAS 5.  
5) Documenter : procédure d’impression, usage en réception, usage en transfert.  

---

## 7. Conclusion
La solution propose un **générateur unique** réutilisable (pré-impression, transferts) et, en option, un **pool de LPN** pour maîtriser le cycle de vie des étiquettes pré-imprimées. Elle respecte les contraintes SAP WM (unicité, traçabilité, séparation pré-impression vs génération transactionnelle) et couvre les besoins PDA (réception) et web (transfert). 


