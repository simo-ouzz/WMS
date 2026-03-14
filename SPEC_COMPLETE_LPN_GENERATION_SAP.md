# Spécification Complète - Génération et Gestion LPN (SAP WM/EWM)

**Date** : 2024  
**Expert** : Consultant SAP WM/EWM  
**Version** : 1.0 Complète  
**Objet** : Spécification complète pour la génération, gestion et intégration des LPN (License Plate Number) dans le système WMS

---

## 📋 Table des Matières

1. [Vue d'Ensemble](#vue-densemble)
2. [Règles SAP WM à Respecter](#règles-sap-wm)
3. [Architecture et Composants](#architecture)
4. [Génération LPN](#génération-lpn)
5. [Gestion du Pool LPN](#gestion-pool)
6. [Validation et Sécurité](#validation-sécurité)
7. [Intégration PDA (Réception)](#intégration-pda)
8. [Intégration Web (Transfert)](#intégration-web)
9. [Cycle de Vie Complet](#cycle-vie)
10. [Améliorations et Cas Avancés](#améliorations)
11. [Plan d'Implémentation](#plan-implémentation)

---

## 🎯 Vue d'Ensemble

### Objectifs

Cette spécification couvre :
1. **Pré-impression de LPN** pour affectation PDA à la réception
2. **Génération de LPN** pour transferts web (cas partiels / sans LPN)
3. **Gestion complète du cycle de vie** LPN (génération → affectation → consommation)
4. **Conformité SAP WM/EWM** avec toutes les bonnes pratiques

### Principes Fondamentaux

- ✅ **Unicité globale** : Aucun doublon dans `Stock` ni `MouvementStock`
- ✅ **Traçabilité complète** : LPN propagé dans tout le système
- ✅ **Sécurité** : Validation stricte, pas de saisie libre
- ✅ **Performance** : Optimisation pour génération en masse
- ✅ **Robustesse** : Gestion d'erreurs, transactions atomiques

---

## 📐 Règles SAP WM à Respecter

### Standards SAP WM/EWM

1. **Unicité Globale**
   - Un LPN identifie une unité logistique unique (palette, carton, colis, conteneur)
   - Aucun doublon possible dans tout le système
   - Vérification dans `Stock` ET `MouvementStock`

2. **Format Standardisé**
   - Format recommandé : `LPN-YYYYMMDD-NNNNN`
   - Exemple : `LPN-20241208-00001`
   - Alphanumérique (A-Z, 0-9, tirets)
   - Longueur : 5 à 40 caractères

3. **Génération Automatique**
   - Le système génère les LPN automatiquement
   - Pas de saisie libre en production
   - L'opérateur scanne ou sélectionne depuis une liste

4. **Traçabilité Complète**
   - LPN propagé vers `Stock.lpn` et `MouvementStock.lpn`
   - Historique de toutes les opérations
   - Audit trail complet

---

## 🏗️ Architecture et Composants

### Composants Principaux

#### 1. **Utilitaire de Génération** (`master/utils_lpn.py`)

Fonction principale pour générer des LPN uniques.

#### 2. **Modèle Pool LPN** (`master/models.py` - `LpnPool`)

Stockage des LPN pré-générés avant usage.

#### 3. **Modèle Audit** (`master/models.py` - `LpnAudit`)

Historique de toutes les opérations sur les LPN.

#### 4. **APIs REST** (`lpn/views.py`)

Endpoints pour génération, validation, export.

---

## 🔧 Génération LPN

### Fonction de Base

```python
# master/utils_lpn.py
from datetime import datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from master.models import Stock, MouvementStock
from master.validators import validate_lpn

class LpnGenerationError(Exception):
    """Exception pour erreurs de génération LPN"""
    pass

class LpnCollisionError(LpnGenerationError):
    """Exception pour collisions LPN"""
    pass

def generate_unique_lpn(prefix="LPN", date=None, warehouse_code=None, max_retries=10):
    """
    Génère un LPN unique selon les standards SAP WM.
    
    Args:
        prefix: Préfixe du LPN (défaut: "LPN")
        date: Date pour le LPN (défaut: aujourd'hui)
        warehouse_code: Code de l'entrepôt (ex: "WH1", "WH2") - Support multi-entrepôts
        max_retries: Nombre maximum de tentatives en cas de collision
    
    Returns:
        str: LPN unique généré
    
    Raises:
        LpnCollisionError: Si impossible de générer un LPN unique
        LpnGenerationError: Si erreur lors de la génération
    """
    date_str = (date or datetime.now()).strftime("%Y%m%d")
    
    # Ajouter le code entrepôt au préfixe si fourni (multi-entrepôts)
    if warehouse_code:
        prefix = f"{prefix}-{warehouse_code}"
    
    base = f"{prefix}-{date_str}-"
    
    for attempt in range(max_retries):
        try:
            # Trouver le dernier LPN généré aujourd'hui
            last_stock = Stock.objects.filter(lpn__startswith=base).order_by("-lpn").first()
            last_mouvement = MouvementStock.objects.filter(lpn__startswith=base).order_by("-lpn").first()
            
            # Déterminer le dernier LPN
            last = None
            if last_stock and last_stock.lpn:
                last = last_stock
            elif last_mouvement and last_mouvement.lpn:
                last = last_mouvement
            
            # Calculer la séquence suivante
            seq = 1
            if last and last.lpn:
                try:
                    seq = int(last.lpn.split("-")[-1]) + 1
                except (ValueError, IndexError):
                    seq = 1
            
            # Générer le candidat
            candidate = f"{base}{seq:05d}"
            
            # Vérification finale d'unicité (sécurité)
            if Stock.objects.filter(lpn=candidate).exists() or \
               MouvementStock.objects.filter(lpn=candidate).exists():
                if attempt == max_retries - 1:
                    raise LpnCollisionError(
                        f"Impossible de générer un LPN unique après {max_retries} tentatives"
                    )
                continue
            
            return candidate
            
        except Exception as e:
            if attempt == max_retries - 1:
                raise LpnGenerationError(f"Erreur lors de la génération LPN : {str(e)}")
            continue
    
    raise LpnGenerationError("Erreur inattendue lors de la génération LPN")
```

### Génération en Masse (Optimisée)

```python
# master/utils_lpn.py
@transaction.atomic
def generate_batch_lpn(nb, prefix="LPN", date=None, warehouse_code=None):
    """
    Génère un lot de LPN de manière atomique.
    
    Args:
        nb: Nombre de LPN à générer
        prefix: Préfixe du LPN
        date: Date pour le LPN
        warehouse_code: Code de l'entrepôt
    
    Returns:
        list: Liste des LPN générés
    
    Raises:
        ValidationError: Si erreur lors de la génération du lot
    """
    generated = []
    try:
        for _ in range(nb):
            lpn = generate_unique_lpn(prefix=prefix, date=date, warehouse_code=warehouse_code)
            generated.append(lpn)
        return generated
    except Exception as e:
        # Rollback automatique si erreur
        raise ValidationError(f"Erreur lors de la génération du lot : {str(e)}")
```

### Génération avec Préfixes Métier

```python
# master/utils_lpn.py
PREFIXES_METIER = {
    'RECEPTION': 'LPN',
    'TRANSFERT': 'TRF',
    'RETOUR': 'RET',
    'CROSSDOCK': 'XDOCK',
    'PREPARATION': 'PREP',
}

def generate_unique_lpn_metier(type_operation, date=None, warehouse_code=None):
    """
    Génère un LPN avec préfixe selon le type d'opération.
    
    Args:
        type_operation: Type d'opération (RECEPTION, TRANSFERT, etc.)
        date: Date pour le LPN
        warehouse_code: Code de l'entrepôt
    
    Returns:
        str: LPN unique généré
    """
    prefix = PREFIXES_METIER.get(type_operation, 'LPN')
    return generate_unique_lpn(prefix=prefix, date=date, warehouse_code=warehouse_code)
```

---

## 📦 Gestion du Pool LPN

### Modèle LpnPool

```python
# master/models.py
from django.db import models
from django.utils import timezone
from datetime import timedelta
from master.validators import validate_lpn

class LpnPool(models.Model):
    """
    Pool de LPN pré-générés pour pré-impression et affectation.
    """
    STATUTS = (
        ("DISPONIBLE", "Disponible"),
        ("RESERVE", "Réservé"),  # Pour opérations planifiées
        ("AFFECTE", "Affecté"),  # Affecté à une tâche
        ("CONSUME", "Consommé"),  # Utilisé dans le stock
        ("EXPIRE", "Expiré"),     # Non utilisé depuis trop longtemps
    )
    
    SOURCES = (
        ("PRE_IMPRESSION", "Pré-impression"),
        ("TRANSFERT", "Transfert"),
        ("IMPORT", "Import externe"),
        ("AUTRE", "Autre"),
    )
    
    code = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        validators=[validate_lpn],
        verbose_name="Code LPN"
    )
    
    statut = models.CharField(
        max_length=15,
        choices=STATUTS,
        default="DISPONIBLE",
        db_index=True
    )
    
    source = models.CharField(
        max_length=20,
        choices=SOURCES,
        default="PRE_IMPRESSION"
    )
    
    type_unite_logistique = models.CharField(
        max_length=20,
        choices=[
            ('PALETTE', 'Palette'),
            ('CARTON', 'Carton'),
            ('COLIS', 'Colis'),
            ('CONTENEUR', 'Conteneur'),
        ],
        null=True,
        blank=True,
        help_text="Type d'unité logistique (optionnel)"
    )
    
    date_generation = models.DateTimeField(auto_now_add=True, db_index=True)
    date_affectation = models.DateTimeField(null=True, blank=True)
    date_consommation = models.DateTimeField(null=True, blank=True)
    date_expiration = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date d'expiration si LPN non utilisé"
    )
    
    duree_validite_jours = models.IntegerField(
        default=30,
        help_text="Durée de validité en jours (défaut: 30)"
    )
    
    meta = models.JSONField(
        null=True,
        blank=True,
        help_text="Métadonnées (réservation, import, etc.)"
    )
    
    class Meta:
        verbose_name = "Pool LPN"
        verbose_name_plural = "Pools LPN"
        indexes = [
            models.Index(fields=['statut', 'date_generation']),
            models.Index(fields=['code', 'statut']),
        ]
        ordering = ['-date_generation']
    
    def __str__(self):
        return f"{self.code} - {self.statut}"
    
    def affecter(self, user=None):
        """
        Affecte un LPN à une tâche.
        """
        if self.statut != 'DISPONIBLE' and self.statut != 'RESERVE':
            raise ValidationError(f"Impossible d'affecter un LPN avec le statut {self.statut}")
        
        ancien_statut = self.statut
        self.statut = 'AFFECTE'
        self.date_affectation = timezone.now()
        self.save()
        
        # Audit
        LpnAudit.objects.create(
            lpn=self.code,
            operation='AFFECTATION',
            ancien_statut=ancien_statut,
            nouveau_statut='AFFECTE',
            user=user
        )
    
    def consommer(self, user=None):
        """
        Marque un LPN comme consommé (utilisé dans le stock).
        """
        if self.statut != 'AFFECTE':
            raise ValidationError(f"Seuls les LPN affectés peuvent être consommés")
        
        self.statut = 'CONSUME'
        self.date_consommation = timezone.now()
        self.save()
        
        # Audit
        LpnAudit.objects.create(
            lpn=self.code,
            operation='CONSOMMATION',
            ancien_statut='AFFECTE',
            nouveau_statut='CONSUME',
            user=user
        )
    
    def annuler_affectation(self, user=None):
        """
        Annule l'affectation d'un LPN et le remet disponible.
        """
        if self.statut != 'AFFECTE':
            raise ValidationError("Seuls les LPN affectés peuvent être annulés")
        
        # Vérifier qu'il n'est pas déjà utilisé dans Stock
        if Stock.objects.filter(lpn=self.code, quantiter_dispo__gt=0).exists():
            raise ValidationError("Le LPN est déjà utilisé dans le stock, impossible d'annuler")
        
        ancien_statut = self.statut
        self.statut = 'DISPONIBLE'
        self.date_affectation = None
        self.save()
        
        # Audit
        LpnAudit.objects.create(
            lpn=self.code,
            operation='ANNULATION',
            ancien_statut=ancien_statut,
            nouveau_statut='DISPONIBLE',
            user=user
        )
    
    def reserver(self, reservation_id, user=None):
        """
        Réserve un LPN pour une opération future.
        """
        if self.statut != 'DISPONIBLE':
            raise ValidationError("Seuls les LPN disponibles peuvent être réservés")
        
        ancien_statut = self.statut
        self.statut = 'RESERVE'
        self.meta = {'reservation_id': reservation_id}
        self.save()
        
        # Audit
        LpnAudit.objects.create(
            lpn=self.code,
            operation='RESERVATION',
            ancien_statut=ancien_statut,
            nouveau_statut='RESERVE',
            user=user
        )
    
    def valider_compatibilite_ul(self, type_ul_demande):
        """
        Valide que le LPN est compatible avec le type d'UL demandé.
        """
        if self.type_unite_logistique and \
           self.type_unite_logistique != type_ul_demande:
            return False, f"LPN incompatible : {self.type_unite_logistique} vs {type_ul_demande}"
        return True, "Compatible"
    
    @classmethod
    def nettoyer_lpn_expires(cls):
        """
        Nettoie les LPN expirés et non utilisés.
        """
        date_limite = timezone.now() - timedelta(days=30)
        expires = cls.objects.filter(
            statut='DISPONIBLE',
            date_generation__lt=date_limite
        )
        
        count = expires.count()
        for lpn in expires:
            lpn.statut = 'EXPIRE'
            lpn.save()
            
            # Audit
            LpnAudit.objects.create(
                lpn=lpn.code,
                operation='EXPIRATION',
                ancien_statut='DISPONIBLE',
                nouveau_statut='EXPIRE'
            )
        
        return count
```

### Modèle LpnAudit

```python
# master/models.py
class LpnAudit(models.Model):
    """
    Historique des opérations sur les LPN.
    """
    OPERATIONS = (
        ('GENERATION', 'Génération'),
        ('AFFECTATION', 'Affectation'),
        ('CONSOMMATION', 'Consommation'),
        ('ANNULATION', 'Annulation'),
        ('REAFFECTATION', 'Réaffectation'),
        ('RESERVATION', 'Réservation'),
        ('EXPIRATION', 'Expiration'),
    )
    
    lpn = models.CharField(max_length=40, db_index=True)
    operation = models.CharField(max_length=50, choices=OPERATIONS)
    ancien_statut = models.CharField(max_length=15, null=True, blank=True)
    nouveau_statut = models.CharField(max_length=15, null=True, blank=True)
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True)
    date = models.DateTimeField(auto_now_add=True, db_index=True)
    details = models.JSONField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Audit LPN"
        verbose_name_plural = "Audits LPN"
        indexes = [
            models.Index(fields=['lpn', 'date']),
            models.Index(fields=['operation', 'date']),
        ]
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.lpn} - {self.operation} - {self.date}"
```

---

## 🔒 Validation et Sécurité

### Validation LPN Scanné

```python
# master/utils_lpn.py
from django.core.exceptions import ValidationError

class LpnValidationError(Exception):
    """Exception pour erreurs de validation LPN"""
    pass

def valider_lpn_scanne(lpn, mode_strict=True):
    """
    Valide un LPN scanné selon la politique de l'entrepôt.
    
    Args:
        lpn: Le LPN scanné
        mode_strict: Si True, le LPN doit être dans le pool (pré-imprimé uniquement)
    
    Returns:
        dict: {
            'valide': bool,
            'dans_pool': bool,
            'statut': str,
            'message': str
        }
    """
    from master.models import LpnPool
    
    # Validation format
    try:
        validate_lpn(lpn)
    except ValidationError as e:
        return {
            'valide': False,
            'message': f"Format LPN invalide : {str(e)}"
        }
    
    # Vérifier unicité globale
    if Stock.objects.filter(lpn=lpn).exists() or \
       MouvementStock.objects.filter(lpn=lpn).exists():
        return {
            'valide': False,
            'message': f"Le LPN {lpn} est déjà utilisé dans le système"
        }
    
    # Vérifier dans le pool
    lpn_pool = LpnPool.objects.filter(code=lpn).first()
    
    if mode_strict:
        # Mode strict : LPN doit être dans le pool et disponible
        if not lpn_pool:
            return {
                'valide': False,
                'dans_pool': False,
                'message': f"Le LPN {lpn} n'est pas dans le pool de pré-impression"
            }
        
        if lpn_pool.statut != 'DISPONIBLE':
            return {
                'valide': False,
                'dans_pool': True,
                'statut': lpn_pool.statut,
                'message': f"Le LPN {lpn} n'est pas disponible (statut: {lpn_pool.statut})"
            }
    
    return {
        'valide': True,
        'dans_pool': lpn_pool is not None,
        'statut': lpn_pool.statut if lpn_pool else None,
        'message': "LPN valide"
    }
```

---

## 📱 Intégration PDA (Réception)

### API d'Affectation LPN (Améliorée)

```python
# mobile/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from master.utils_lpn import valider_lpn_scanne
from master.models import LpnPool

class RangementSetLpnAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def post(self, request):
        """
        Affecte un LPN à une tâche de rangement (avec validation pool).
        
        Body:
        {
            "tache_id": 123,
            "lpn": "LPN-20241208-00001",
            "mode_strict": true  # Si true, LPN doit être dans le pool
        }
        """
        tache_id = request.data.get('tache_id')
        lpn = request.data.get('lpn')
        mode_strict = request.data.get('mode_strict', True)  # Défaut: strict
        
        if not tache_id or not lpn:
            return Response(
                {"error": "tache_id et lpn requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Valider le LPN scanné
        validation = valider_lpn_scanne(lpn, mode_strict=mode_strict)
        
        if not validation['valide']:
            return Response(
                {"error": validation['message']},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer la tâche
        tache = ReceptionPdaMobile.objects.filter(id=tache_id).first()
        if not tache:
            return Response(
                {"error": "Tâche introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier que la réception est lancée
        if tache.reception:
            is_lancee, error_response = _check_reception_lancee(tache.reception)
            if not is_lancee:
                return error_response
        
        # Affecter le LPN à la tâche
        tache.lpn = lpn
        
        # Si le statut est "Creer" ou "En attente", passer à "En cours"
        if (tache.statut_rangement_pda or 'Creer') in ['Creer', 'En attente']:
            tache.statut_rangement_pda = 'En cours'
            tache.date_statut_en_cours = timezone.now()
        
        tache.save()
        
        # Si LPN dans le pool, marquer comme affecté
        lpn_pool = LpnPool.objects.filter(code=lpn).first()
        if lpn_pool:
            lpn_pool.affecter(user=request.user)
        
        return Response(
            {"message": "LPN affecté", "lpn": lpn, "validation": validation},
            status=status.HTTP_200_OK
        )
```

### Validation Rangement avec LPN

```python
# rangement/views.py
def valider_rangement(request, id):
    # ... code existant ...
    
    # Récupérer le LPN depuis le rangement
    lpn = obj.lpn if hasattr(obj, 'lpn') and obj.lpn else None
    
    # Créer/mettre à jour le stock avec LPN
    stock.lpn = lpn
    stock.save()
    
    # Créer le mouvement avec LPN
    MouvementStock.objects.create(
        # ... champs existants ...
        lpn=lpn,
        type_mouvement='ENTREE',
        # ...
    )
    
    # Si LPN dans le pool, marquer comme consommé
    if lpn:
        lpn_pool = LpnPool.objects.filter(code=lpn).first()
        if lpn_pool and lpn_pool.statut == 'AFFECTE':
            lpn_pool.consommer(user=request.user)
```

---

## 💻 Intégration Web (Transfert)

### Génération LPN pour Transfert

```python
# etat_stock/views.py
from master.utils_lpn import generate_unique_lpn

def _transferer_quantite_avec_lpn(self, stock_source, emplacement_dest, quantite):
    """
    CAS 2 : Transfère une quantité partielle avec génération d'un nouveau LPN
    """
    # Générer un nouveau LPN unique
    nouveau_lpn = generate_unique_lpn(prefix="LPN")
    transfer_ref = str(uuid4())
    
    # Créer le stock destination avec le nouveau LPN
    dest_filters = {
        'reference_article': stock_source.reference_article,
        'reference_emplacement': emplacement_dest,
        'n_lot': stock_source.n_lot,
        'dlc': stock_source.dlc,
        'lpn': nouveau_lpn  # NOUVEAU LPN
    }
    
    if Stock.objects.filter(**dest_filters).exists():
        stock_dest = Stock.objects.get(**dest_filters)
        stock_dest.quantiter_dispo += quantite
    else:
        stock_dest = Stock.objects.create(
            reference_article=stock_source.reference_article,
            quantiter_dispo=quantite,
            quantite_reserver=0,
            reference_emplacement=emplacement_dest,
            n_lot=stock_source.n_lot,
            dlc=stock_source.dlc,
            lpn=nouveau_lpn,  # NOUVEAU LPN
            observation=f'Transfer IN avec nouveau LPN {nouveau_lpn} depuis stock ID: {stock_source.id}'
        )
    
    # Diminuer le stock source (garde son LPN original)
    stock_source.quantiter_dispo -= quantite
    stock_source.observation = f'Transfer OUT {quantite} unités avec nouveau LPN {nouveau_lpn} vers stock ID: {stock_dest.id}'
    stock_source.save()
    
    # Créer le mouvement avec le nouveau LPN
    self._creer_mouvement_transfert(stock_source, stock_dest, quantite, transfer_ref, nouveau_lpn)
    
    return redirect('etat_stock')
```

---

## 🔄 Cycle de Vie Complet

### Intégration Préparation/Expédition

```python
# commande/views.py
def valider_preparation(request, id):
    # ... code existant ...
    
    # Récupérer le LPN depuis le stock prélevé
    lpn_source = preparation.reference_stock.lpn if preparation.reference_stock else None
    
    # Créer le mouvement avec LPN
    MouvementStock.objects.create(
        # ... champs existants ...
        lpn=lpn_source,  # LPN source du prélèvement
        type_mouvement='SORTIE',
        # ...
    )
    
    # Si préparation complète du LPN, marquer comme consommé dans le pool
    if lpn_source and preparation.reference_stock.quantiter_dispo == 0:
        lpn_pool = LpnPool.objects.filter(code=lpn_source).first()
        if lpn_pool and lpn_pool.statut == 'AFFECTE':
            lpn_pool.consommer(user=request.user)
```

### Gestion Inventaire par LPN

```python
# inventaire/views.py
def valider_inventaire_lpn(request, lpn):
    """
    Valide un inventaire par LPN.
    """
    stocks = Stock.objects.filter(lpn=lpn)
    
    if not stocks.exists():
        return Response(
            {"error": f"LPN {lpn} non trouvé dans le stock"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Afficher tous les articles du LPN pour inventaire
    articles = []
    for stock in stocks:
        articles.append({
            'article': stock.reference_article.reference_article,
            'quantite_attendue': stock.quantiter_dispo,
            'emplacement': stock.reference_emplacement.reference_emplacement
        })
    
    return Response({'lpn': lpn, 'articles': articles})
```

---

## 🚀 APIs REST

### API Génération LPN (Pré-impression)

```python
# lpn/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import UserRateThrottle
from master.utils_lpn import generate_batch_lpn
from master.models import LpnPool

class LpnGenerateThrottle(UserRateThrottle):
    rate = '100/hour'  # Limite à 100 générations/heure par utilisateur

class LpnGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    throttle_classes = [LpnGenerateThrottle]
    
    def post(self, request):
        """
        Génère un lot de LPN pour pré-impression.
        
        Body:
        {
            "nb": 100,
            "prefix": "LPN",
            "warehouse_code": "WH1",  # Optionnel
            "type_ul": "PALETTE"      # Optionnel
        }
        """
        nb = int(request.data.get("nb", 100))
        prefix = request.data.get("prefix", "LPN")
        warehouse_code = request.data.get("warehouse_code")
        type_ul = request.data.get("type_ul")
        
        # Limite de sécurité
        if nb > 1000:
            return Response(
                {"error": "Limite de génération dépassée (max: 1000)"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Générer les LPN
        try:
            generated_codes = generate_batch_lpn(
                nb=nb,
                prefix=prefix,
                warehouse_code=warehouse_code
            )
        except Exception as e:
            return Response(
                {"error": f"Erreur lors de la génération : {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Créer dans le pool
        lpn_objects = []
        for code in generated_codes:
            lpn = LpnPool.objects.create(
                code=code,
                statut='DISPONIBLE',
                source='PRE_IMPRESSION',
                type_unite_logistique=type_ul,
                meta={
                    'generated_by': request.user.username,
                    'batch_size': nb
                }
            )
            lpn_objects.append(lpn)
            
            # Audit
            LpnAudit.objects.create(
                lpn=code,
                operation='GENERATION',
                nouveau_statut='DISPONIBLE',
                user=request.user,
                details={'source': 'PRE_IMPRESSION', 'batch_size': nb}
            )
        
        return Response({
            "message": f"{nb} LPN générés avec succès",
            "generated": [lpn.code for lpn in lpn_objects],
            "count": len(lpn_objects)
        }, status=status.HTTP_201_CREATED)
```

### API Liste LPN Disponibles

```python
# lpn/views.py
class LpnDisponiblesView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        Liste les LPN disponibles pour affectation.
        
        Query params:
        - limit: Nombre de LPN à retourner (défaut: 100)
        - type_ul: Filtrer par type d'unité logistique
        - prefix: Filtrer par préfixe
        """
        limit = int(request.query_params.get('limit', 100))
        type_ul = request.query_params.get('type_ul')
        prefix = request.query_params.get('prefix')
        
        queryset = LpnPool.objects.filter(statut='DISPONIBLE')
        
        if type_ul:
            queryset = queryset.filter(type_unite_logistique=type_ul)
        
        if prefix:
            queryset = queryset.filter(code__startswith=prefix)
        
        lpn_list = queryset[:limit]
        
        return Response({
            "count": lpn_list.count(),
            "lpn": [{"code": lpn.code, "type_ul": lpn.type_unite_logistique} for lpn in lpn_list]
        })
```

### API Statistiques LPN

```python
# lpn/views.py
from django.utils import timezone
from datetime import timedelta

class LpnStatsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        Statistiques sur les LPN.
        """
        total = LpnPool.objects.count()
        disponibles = LpnPool.objects.filter(statut='DISPONIBLE').count()
        affectes = LpnPool.objects.filter(statut='AFFECTE').count()
        consommes = LpnPool.objects.filter(statut='CONSUME').count()
        expires = LpnPool.objects.filter(
            statut='DISPONIBLE',
            date_generation__lt=timezone.now() - timedelta(days=30)
        ).count()
        
        taux_utilisation = (
            (affectes + consommes) / total * 100
            if total > 0 else 0
        )
        
        stats = {
            'total_generes': total,
            'disponibles': disponibles,
            'affectes': affectes,
            'consommes': consommes,
            'expires': expires,
            'taux_utilisation': round(taux_utilisation, 2)
        }
        
        return Response(stats)
```

### API Export LPN

```python
# lpn/views.py
from django.http import HttpResponse
import csv

class LpnExportView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request):
        """
        Export des LPN générés pour impression.
        
        Query params:
        - format: csv, json (défaut: csv)
        - lpn_ids: Liste d'IDs de LPN à exporter
        - statut: Filtrer par statut (défaut: DISPONIBLE)
        """
        format_export = request.query_params.get('format', 'csv')
        lpn_ids = request.query_params.getlist('lpn_ids')
        statut = request.query_params.get('statut', 'DISPONIBLE')
        
        if lpn_ids:
            lpn_list = LpnPool.objects.filter(id__in=lpn_ids)
        else:
            lpn_list = LpnPool.objects.filter(statut=statut)
        
        if format_export == 'csv':
            response = HttpResponse(content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="lpn_export.csv"'
            
            writer = csv.writer(response)
            writer.writerow(['LPN', 'Statut', 'Type UL', 'Date Génération'])
            
            for lpn in lpn_list:
                writer.writerow([
                    lpn.code,
                    lpn.statut,
                    lpn.type_unite_logistique or '',
                    lpn.date_generation.strftime('%Y-%m-%d %H:%M:%S')
                ])
            
            return response
        
        elif format_export == 'json':
            return Response({
                "lpn": [
                    {
                        "code": lpn.code,
                        "statut": lpn.statut,
                        "type_ul": lpn.type_unite_logistique,
                        "date_generation": lpn.date_generation.isoformat()
                    }
                    for lpn in lpn_list
                ]
            })
```

### API Import LPN Externe

```python
# lpn/views.py
from master.utils_lpn import validate_lpn
from master.models import Stock, MouvementStock

class LpnImportView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def post(self, request):
        """
        Importe des LPN depuis un système externe.
        
        Body:
        {
            "lpn_list": ["LPN-001", "LPN-002", ...],
            "source_system": "LEGACY"
        }
        """
        lpn_list = request.data.get('lpn_list', [])
        source_system = request.data.get('source_system', 'LEGACY')
        
        imported = []
        errors = []
        
        for lpn_code in lpn_list:
            # Valider format
            try:
                validate_lpn(lpn_code)
            except ValidationError as e:
                errors.append({'lpn': lpn_code, 'error': str(e)})
                continue
            
            # Vérifier unicité
            if Stock.objects.filter(lpn=lpn_code).exists() or \
               MouvementStock.objects.filter(lpn=lpn_code).exists():
                errors.append({'lpn': lpn_code, 'error': 'Déjà existant dans Stock/MouvementStock'})
                continue
            
            # Vérifier si déjà dans le pool
            if LpnPool.objects.filter(code=lpn_code).exists():
                errors.append({'lpn': lpn_code, 'error': 'Déjà dans le pool'})
                continue
            
            # Créer dans le pool
            try:
                lpn_pool = LpnPool.objects.create(
                    code=lpn_code,
                    statut='DISPONIBLE',
                    source=f'IMPORT_{source_system}',
                    meta={'import_date': timezone.now().isoformat(), 'imported_by': request.user.username}
                )
                
                imported.append(lpn_pool.code)
                
                # Audit
                LpnAudit.objects.create(
                    lpn=lpn_code,
                    operation='GENERATION',
                    nouveau_statut='DISPONIBLE',
                    user=request.user,
                    details={'source': f'IMPORT_{source_system}'}
                )
            except Exception as e:
                errors.append({'lpn': lpn_code, 'error': str(e)})
        
        return Response({
            'imported': imported,
            'errors': errors,
            'count_imported': len(imported),
            'count_errors': len(errors)
        })
```

---

## 📊 Plan d'Implémentation

### Phase 1 : Critiques (Semaine 1-2)

**Priorité** : 🔴 **HAUTE**

1. ✅ **Créer `master/utils_lpn.py`**
   - Fonction `generate_unique_lpn()`
   - Fonction `generate_batch_lpn()` avec transactions
   - Gestion d'erreurs et exceptions

2. ✅ **Créer modèle `LpnPool`**
   - Champs de base (code, statut, dates)
   - Méthodes (affecter, consommer, annuler)
   - Index pour performance

3. ✅ **Créer modèle `LpnAudit`**
   - Historique des opérations
   - Index pour recherche

4. ✅ **Validation LPN scanné**
   - Fonction `valider_lpn_scanne()`
   - Support mode strict/flexible

### Phase 2 : Importants (Semaine 3-4)

**Priorité** : 🟡 **MOYENNE**

5. ✅ **API Génération LPN**
   - Endpoint `POST /lpn/generer`
   - Rate limiting
   - Validation sécurité

6. ✅ **Intégration PDA Réception**
   - Améliorer `RangementSetLpnAPIView`
   - Validation pool
   - Marquer LPN comme affecté

7. ✅ **Intégration Web Transfert**
   - Génération LPN pour CAS 2 et CAS 5
   - Utiliser `generate_unique_lpn()`

8. ✅ **Gestion LPN expirés**
   - Méthode `nettoyer_lpn_expires()`
   - Tâche cron pour nettoyage automatique

9. ✅ **Intégration Préparation/Expédition**
   - Marquer LPN comme consommé
   - Traçabilité complète

### Phase 3 : Améliorations (Semaine 5-6)

**Priorité** : 🟢 **BASSE**

10. ✅ **API Statistiques**
    - Endpoint `GET /lpn/stats`
    - Tableau de bord LPN

11. ✅ **API Export**
    - Formats CSV, JSON
    - Pour impression étiquettes

12. ✅ **Support Multi-Entrepôts**
    - Paramètre `warehouse_code`
    - Préfixe par entrepôt

13. ✅ **Préfixes Métier**
    - Support XDOCK, RETOUR, etc.
    - Fonction `generate_unique_lpn_metier()`

### Phase 4 : Optionnels (Semaine 7+)

**Priorité** : ⚪ **TRÈS BASSE**

14. ✅ **API Import Externe**
    - Migration depuis ancien système

15. ✅ **Gestion Inventaire LPN**
    - Validation inventaire par LPN

16. ✅ **Optimisation Performance**
    - Séquences SQL pour génération masse
    - Cache si nécessaire

---

## ✅ Checklist d'Implémentation

### Modèles
- [ ] `LpnPool` avec tous les champs et méthodes
- [ ] `LpnAudit` pour historique
- [ ] Migrations Django

### Utilitaires
- [ ] `generate_unique_lpn()` avec retry logic
- [ ] `generate_batch_lpn()` avec transactions
- [ ] `valider_lpn_scanne()` avec mode strict/flexible
- [ ] `generate_unique_lpn_metier()` pour préfixes métier

### APIs
- [ ] `POST /lpn/generer` - Génération pré-impression
- [ ] `GET /lpn/disponibles` - Liste LPN disponibles
- [ ] `GET /lpn/stats` - Statistiques
- [ ] `GET /lpn/export` - Export CSV/JSON
- [ ] `POST /lpn/import` - Import externe

### Intégrations
- [ ] PDA Réception : Validation pool LPN
- [ ] Web Transfert : Génération LPN CAS 2 et CAS 5
- [ ] Préparation : Marquage LPN consommé
- [ ] Inventaire : Support LPN

### Tâches Automatiques
- [ ] Cron job nettoyage LPN expirés
- [ ] Monitoring et alertes

### Tests
- [ ] Tests unitaires génération LPN
- [ ] Tests validation LPN
- [ ] Tests intégration PDA
- [ ] Tests intégration Web
- [ ] Tests performance (génération masse)

---

## 📝 Conclusion

Cette spécification complète couvre :
- ✅ **Génération LPN** (pré-impression et transactionnelle)
- ✅ **Gestion Pool LPN** (cycle de vie complet)
- ✅ **Validation et Sécurité** (conformité SAP WM)
- ✅ **Intégration PDA et Web** (tous les cas d'usage)
- ✅ **Améliorations avancées** (multi-entrepôts, audit, etc.)

Le système de génération LPN sera **professionnel, robuste et conforme aux standards SAP WM/EWM**.

