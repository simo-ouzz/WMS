 
from django.db import models
from django.db.models import QuerySet
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from .validators import validate_lpn
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User
 

# Create your models here.

def validate_even(value):
    if value < 0 :
        raise ValidationError(
            ('%(value)s doit etre positive'),
            params={'value': value},
        )

class Compte(models.Model):
    STATUT_COMPTE = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )
    code_compte=models.CharField(max_length=50,null=True,unique=True)
    name_compte=models.CharField(max_length=50,null=True,unique=True)
    designation=models.CharField(max_length=50,null=True,blank=True)
    date_created_compte=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_compte=models.DateTimeField(auto_now=True,null=True)
    statut_compte=models.CharField(max_length=50,null=True,choices=STATUT_COMPTE,default=STATUT_COMPTE[0][0])

    history = HistoricalRecords()

    def __str__(self) :
        return self.name_compte




class Magasin(models.Model):

    STATUT_MAGASIN = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    code_magasin = models.CharField(max_length=50,null=True,unique=True)
    nom_magasin = models.CharField(max_length=50,null=True,unique=True)
    statut_magasin=models.CharField(max_length=50,null=True,choices=STATUT_MAGASIN,default=STATUT_MAGASIN[0][0],editable=False)
    date_created_magasin=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_magasin=models.DateTimeField(auto_now=True,null=True)

    history = HistoricalRecords()

    def __str__(self) :
        return self.nom_magasin


class Famille(models.Model):

    STATUT_FAMILLE = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    compte=models.ForeignKey(Compte,null=True,on_delete=models.SET_NULL)
    code_famille = models.CharField(max_length=50,null=True,unique=True)
    nom_famille = models.CharField(max_length=50,null=True,unique=True)
    statut_famille=models.CharField(max_length=50,null=True,choices=STATUT_FAMILLE,default=STATUT_FAMILLE[0][0],editable=False)
    date_created_famille=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_famille=models.DateTimeField(auto_now=True,null=True)

    history = HistoricalRecords()
    
    def __str__(self) :
        return self.nom_famille
    
class ZoneType(models.Model):

    STATUS_CHOICES = (
        ('ACTIVE', 'ACTIVE'),
        ('INACTIVE', 'INACTIVE'),
    )

    type_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Code du type de zone",
        help_text="Code unique du type de zone (ex: STORAGE, RECEPTION, ...)"
    )
    type_name = models.CharField(
        max_length=100,
        verbose_name="Nom du type de zone",
        help_text="Nom du type de zone (ex: Zone de stockage)"
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name="Description",
        help_text="Description optionnelle pour ce type de zone"
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_CHOICES[0][0],
        verbose_name="Statut"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de dernière modification"
    )

    history = HistoricalRecords()

    def __str__(self):
        return f"{self.type_code} - {self.type_name}"

    def save(self, *args, **kwargs):
        # Si le statut du type de zone change, appliquer la même logique à toutes les zones associées
        if self.pk:
            old = ZoneType.objects.get(pk=self.pk)
            if old.status != self.status:
                from master.models import Zone
                related_zones = Zone.objects.filter(zone_type=self)
                new_status = "ACTIVE" if self.status == "ACTIVE" else "INACTIVE"
                related_zones.update(zone_status=new_status)
        super(ZoneType, self).save(*args, **kwargs)


class Zone(models.Model):
    ZONE_STATUS_CHOICES = (
        ('ACTIVE', 'ACTIVE'),
        ('INACTIVE', 'INACTIVE'),
    )

    zone_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Code de la zone",
        help_text="Code unique identifiant la zone"
    )
    warehouse = models.ForeignKey(
        Magasin,
        on_delete=models.CASCADE,
        verbose_name="Entrepôt",
        help_text="Référence vers l'entrepôt (Magasin) auquel la zone appartient"
    )
    zone_name = models.CharField(
        max_length=100,
        verbose_name="Nom de la zone",
        help_text="Nom ou libellé de la zone"
    )
    zone_type = models.ForeignKey(
        ZoneType,
        on_delete=models.CASCADE,
        verbose_name="Type de zone",
        help_text="Référence vers le type de zone"
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name="Description",
        help_text="Description optionnelle de la zone"
    )
    zone_status = models.CharField(
        max_length=10,
        choices=ZONE_STATUS_CHOICES,
        default='ACTIVE',
        verbose_name="Statut de la zone"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de mise à jour"
    )

    history = HistoricalRecords()

    def __str__(self):
        return f"{self.zone_name} ({self.zone_code})"

    def save(self, *args, **kwargs):
        # Vérifier si le statut de la zone a changé
        if self.pk:
            old = Zone.objects.get(pk=self.pk)
            if old.zone_status != self.zone_status:
                # Mettre à jour tous les emplacements liés à cette zone
                from master.models import Emplacement
                related_emplacements = Emplacement.objects.filter(zone=self)
                new_status = "ACTIVER" if self.zone_status == "ACTIVE" else "BLOQUER"
                related_emplacements.update(statut_emplacement=new_status)
        super(Zone, self).save(*args, **kwargs)

class Type_location(models.Model):
    code = models.CharField(
        max_length=20, 
        unique=True, 
        verbose_name="Code du type d'emplacement", 
        help_text="Entrez le code unique du type d'emplacement"
    )
    name = models.CharField(
        max_length=100,
        verbose_name="Nom du type d'emplacement",
        help_text="Entrez le nom du type d'emplacement"
    )
    description = models.TextField(
        null=True, 
        blank=True,
        verbose_name="Description",
        help_text="Ajoutez une description optionnelle pour ce type d'emplacement"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Actif",
        help_text="Indique si ce type d'emplacement est actif ou non"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
        help_text="La date à laquelle ce type d'emplacement a été créé"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification",
        help_text="La date de dernière modification de ce type d'emplacement"
    )
    history = HistoricalRecords()

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Vérifier si l'attribut 'is_active' a changé
        if self.pk:
            old = Type_location.objects.get(pk=self.pk)
            if old.is_active != self.is_active:
                # Met à jour tous les emplacements liés à ce type_location
                from master.models import Emplacement
                related_emplacements = Emplacement.objects.filter(type_location=self)
                new_status = 'ACTIVER' if self.is_active else 'BLOQUER'
                related_emplacements.update(statut_emplacement=new_status)
        super(Type_location, self).save(*args, **kwargs)


class Emplacement(models.Model):

    STATUT_EMPLACEMENT = (
        ('ACTIVER','ACTIVER'),
        ('BLOQUER','BLOQUER'),
    )

    code_emplacement = models.CharField(max_length=50, null=True, unique=True)
    reference_emplacement = models.CharField(max_length=50, null=True, unique=True)
    magasin_emplacement = models.ForeignKey(Magasin, null=True, on_delete=models.CASCADE, default=1)
    type_location = models.ForeignKey(
        'Type_location',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Type d'emplacement",
        help_text="Sélectionnez le type d'emplacement"
    )
    zone = models.ForeignKey(
        'Zone',
        on_delete=models.PROTECT,
        null=False,
        blank=False,
        verbose_name="Zone",
        help_text="Référence à la zone à laquelle appartient l'emplacement"
    )
    statut_emplacement = models.CharField(
        max_length=50,
        null=True,
        choices=STATUT_EMPLACEMENT,
        default=STATUT_EMPLACEMENT[0][0]
    )
    capacity = models.IntegerField(
        null=True,
        blank=True,
        verbose_name="Maximum capacity of the location (units, pallets, etc.)",
        help_text="≥ 0",
        default=None
    )
    date_created_emplacement = models.DateTimeField(auto_now_add=True, null=True)
    date_updated_emplacement = models.DateTimeField(auto_now=True, null=True)

    history = HistoricalRecords()

    def __str__(self):
        return self.reference_emplacement

class Article(models.Model):
    """
    Modèle Article - Gestion complète des produits dans le système WMS
    """

    # ==================== CHOICES ====================
    STATUT_ARTICLE = (
        ('ACTIVER', 'ACTIVER'),
        ('DESACTIVER', 'DESACTIVER'),
    )
    
    TRACABILITE_CHOICES = [
        ('AUCUNE', 'Aucune tracabilité'),
        ('LOT', 'Gestion par lot'),
        ('LOT_DLC', 'Gestion par lot + DLC'),
    ]
    
    DLC_TYPE_CHOICES = [
        ('FOURNIE', 'DLC fournie'),
        ('CALCULEE', 'DLC calculée à partir de la date de fabrication'),
    ]

    ROTATION_CHOICES = [
        ('A', 'Rapide'),
        ('B', 'Moyenne'), 
        ('C', 'Lente')
    ]
    
    UNITE_MESURE_CHOICES = [
        ('UVC', 'UVC'),
        ('KG', 'Kilogramme'),
        ('G', 'Gramme'),
        ('L', 'Litre'),
        ('ML', 'Millilitre'),
        ('M', 'Mètre'),
        ('CM', 'Centimètre'),
        ('MM', 'Millimètre'),
        ('M2', 'Mètre carré'),
        ('M3', 'Mètre cube'),
        ('BOITE', 'Boîte'),
        ('CARTON', 'Carton'),
        ('PALETTE', 'Palette'),
    ]

    CONTROLE_LOT_CHOICES = (
        ('PREVU', 'Lot prévu à la réception'),
        ('AUTO', 'Calculer automatiquement'),
    )

    # ==================== IDENTIFICATION ====================
    reference_article = models.CharField(
        max_length=50,
        null=True,
        unique=True, 
        verbose_name="Référence",
        help_text="Référence unique du produit dans le système"
    )

    code_interne = models.CharField(
        max_length=50, 
        null=True,
        blank=True, 
        unique=True, 
        editable=False,
        verbose_name="Code Interne",
        help_text="Code interne généré automatiquement par le système"
    )

    code_externe = models.CharField(
        max_length=50, 
        null=True,
        blank=True, 
        editable=False,
        verbose_name="Code Externe",
        help_text="Code externe pour intégration avec systèmes tiers"
    )

    # ==================== DESCRIPTION ====================
    designation_article = models.CharField(
        max_length=255,
        null=True,
        verbose_name="Description",
        help_text="Description complète du produit"
    )

    famille_article = models.ForeignKey(
        'Famille', 
        null=True, 
        on_delete=models.CASCADE, 
        default=1,
        verbose_name="Famille Produit",
        help_text="Famille de produits à laquelle appartient cet article"
    )

    rotation_type = models.CharField(
        choices=ROTATION_CHOICES,
        default='B',
        null=True,
        blank=True,
        verbose_name="Type de Rotation",
        help_text="Classification ABC de rotation des stocks (A=Rapide, B=Moyenne, C=Lente)"
    )

    # ==================== CODES-BARRES ====================
    cod_bar1 = models.CharField(
        max_length=50,
        verbose_name="Code-barre Principal",
        null=True,
        blank=True,
        help_text="Code-barre principal du produit"
    )

    cod_bar2 = models.CharField(
        max_length=50,
        verbose_name="Code-barre Secondaire",
        null=True,
        blank=True,
        help_text="Code-barre secondaire du produit"
    )

    # ==================== UNITÉS ET MESURES ====================
    unite_mesure = models.CharField(
        max_length=10,
        choices=UNITE_MESURE_CHOICES,
        default='UVC',
        verbose_name="Unité de Mesure",
        help_text="Unité de mesure pour la gestion des stocks"
    )

    unit_weight = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Poids Unitaire (kg)",
        help_text="Poids d'une unité en kilogrammes"
    )
    
    unit_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Volume Unitaire (m³)",
        help_text="Volume d'une unité en mètres cubes"
    )

    # Champs calculés (legacy)
    volume = models.PositiveIntegerField(
        null=True, 
        blank=True, 
        editable=False,
        verbose_name="Volume Calculé (cm³)",
        help_text="Volume calculé automatiquement (legacy)"
    )

    poids = models.PositiveIntegerField(
        null=True, 
        blank=True, 
        editable=False,
        verbose_name="Poids Calculé (g)",
        help_text="Poids calculé automatiquement (legacy)"
    )

    # ==================== EMPLACEMENT ET STATUT ====================
    emplacement_preferer = models.ForeignKey(
        'Emplacement', 
        null=True, 
        blank=True, 
        on_delete=models.SET_NULL,
        verbose_name="Emplacement Préféré",
        help_text="Emplacement de stockage préféré pour ce produit"
    )

    statut_article = models.CharField(
        max_length=10, 
        choices=STATUT_ARTICLE, 
        default='ACTIVER',
        verbose_name="Statut",
        help_text="Statut d'activation du produit"
    )

    # ==================== DATES ====================
    date_created_article = models.DateTimeField(
        auto_now_add=True,
        null=True,
        verbose_name="Date de Création",
        help_text="Date de création de l'article"
    )

    date_updated_article = models.DateTimeField(
        auto_now=True,
        null=True,
        verbose_name="Date de Modification",
        help_text="Date de dernière modification"
    )
    # ==================== TRACABILITÉ ET LOTS ====================
    tracabilite = models.CharField(
        max_length=10,
        choices=TRACABILITE_CHOICES,
        default='AUCUNE',
        verbose_name="Type de Tracabilité",
        null=True,
        help_text="Type de traçabilité appliquée au produit"
    )

    controle_lot_par_prevu = models.CharField(
        max_length=10,
        choices=CONTROLE_LOT_CHOICES,
        null=True,
        blank=True,
        verbose_name="Contrôle des Lots",
        help_text="Méthode de contrôle des lots à la réception"
    )
            
    duree_vie_jours = models.PositiveIntegerField(
        null=True, 
        blank=True,
        verbose_name="Durée de Vie (jours)",
        help_text="Durée de vie en jours pour calculer la DLC à partir de la date de fabrication"
    )
    
    dlc_type = models.CharField(
        max_length=10,
        choices=DLC_TYPE_CHOICES,
        null=True,
        blank=True,
        verbose_name="Type de DLC",
        help_text="Type de gestion de la date limite de consommation"
    )

    # ==================== STOCKAGE ET ENVIRONNEMENT ====================
    storage_type = models.CharField(
        max_length=10,
        default='BLOCK',
        verbose_name="Type de Stockage",
        help_text="Type de stockage : BLOCK, RACK, FLOOR"
    )
    
    storage_area = models.CharField(
        max_length=10,
        default='AREA1',
        verbose_name="Zone de Stockage",
        help_text="Zone de stockage par défaut"
    )
    
    temperature_controlled = models.BooleanField(
        default=False,
        verbose_name="Contrôle Température",
        help_text="Température contrôlée requise"
    )
    
    min_temperature = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name="Température Min (°C)",
        help_text="Température minimale autorisée"
    )
    
    max_temperature = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name="Température Max (°C)",
        help_text="Température maximale autorisée"
    )
    
    humidity_controlled = models.BooleanField(
        default=False,
        verbose_name="Contrôle Humidité",
        help_text="Humidité contrôlée requise"
    )
    
    min_humidity = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name="Humidité Min (%)",
        help_text="Humidité minimale autorisée"
    )
    
    max_humidity = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name="Humidité Max (%)",
        help_text="Humidité maximale autorisée"
    )
    
    hazardous = models.BooleanField(
        default=False,
        verbose_name="Produit Dangereux",
        help_text="Indique si le produit est dangereux"
    )
    
    danger_class = models.CharField(
        max_length=10, 
        blank=True,
        verbose_name="Classe de Danger",
        help_text="Classe de danger (ADR, etc.)"
    )

    # ==================== MÉTHODES DE MOUVEMENT ====================
    picking_sequence = models.IntegerField(
        null=True, 
        blank=True, 
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name="Séquence Picking",
        help_text="Priorité de picking (1-100)"
    )
    
    putaway_sequence = models.IntegerField(
        null=True, 
        blank=True, 
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name="Séquence Rangement",
        help_text="Priorité de rangement (1-100)"
    )
    
    picking_method = models.CharField(
        max_length=10,
        default='FIFO',
        verbose_name="Méthode Picking",
        help_text="Méthode de picking : FIFO, LIFO, FEFO, LOT"
    )
    
    putaway_method = models.CharField(
        max_length=10,
        default='DENSITY',
        verbose_name="Méthode Rangement",
        help_text="Méthode de rangement : DENSITY, PROXIMITY"
    )
    
    auto_replenishment = models.BooleanField(
        default=False,
        verbose_name="Réapprovisionnement Auto",
        help_text="Réapprovisionnement automatique activé"
    )
    
    replenishment_level = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        null=True, 
        blank=True, 
        validators=[MinValueValidator(0)],
        verbose_name="Seuil Réapprovisionnement",
        help_text="Niveau déclencheur de réapprovisionnement"
    )

    # ==================== GESTION DES STOCKS ====================
    min_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Minimum",
        help_text="Stock minimal autorisé"
    )
    
    max_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=1000,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Maximum",
        help_text="Stock maximal autorisé"
    )
    
    safety_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock de Sécurité",
        help_text="Stock de sécurité maintenu"
    )
    
    lead_time_days = models.IntegerField(
        null=True, 
        blank=True, 
        validators=[MinValueValidator(0)],
        verbose_name="Délai Approvisionnement (jours)",
        help_text="Délai d'approvisionnement en jours"
    )
    
    standard_lot_size = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        null=True, 
        blank=True, 
        validators=[MinValueValidator(0)],
        verbose_name="Taille Lot Standard",
        help_text="Quantité standard de commande"
    )
    
    lot_multiple = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        null=True, 
        blank=True, 
        validators=[MinValueValidator(0)],
        verbose_name="Multiple de Lot",
        help_text="Multiple de commande autorisé"
    )

    # ==================== INFORMATIONS FOURNISSEUR ====================
    main_supplier = models.CharField(
        max_length=20,
        default='SUP-0000',
        verbose_name="Fournisseur Principal",
        help_text="Code du fournisseur principal"
    )
    
    supplier_product_code = models.CharField(
        max_length=30,
        default='REF-0000',
        verbose_name="Code Produit Fournisseur",
        help_text="Référence produit du fournisseur"
    )
    
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Prix Unitaire",
        help_text="Prix unitaire standard"
    )
    
    currency = models.CharField(
        max_length=3,
        default='EUR',
        verbose_name="Devise",
        help_text="Devise du prix"
    )
    
    hs_code = models.CharField(
        max_length=12,
        default='0000000000',
        verbose_name="Code HS",
        help_text="Code du système harmonisé"
    )
    
    country_of_origin = models.CharField(
        max_length=2,
        default='FR',
        verbose_name="Pays d'Origine",
        help_text="Code pays d'origine"
    )

    # ==================== INFORMATIONS SÉCURITÉ ====================
    safety_information = models.TextField(
        blank=True,
        null=True,
        verbose_name="Informations Sécurité",
        help_text="Consignes de sécurité et précautions d'emploi"
    )

    # ==================== STOCKS PAR NIVEAU ====================
    # Quantités par niveau
    unit_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Unitaire",
        help_text="Quantité stockée par unité"
    )
    
    package_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Colis",
        help_text="Quantité stockée par colis"
    )
    
    carton_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Carton",
        help_text="Quantité stockée par carton"
    )
    
    pallet_stock = models.DecimalField(
        max_digits=12, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Stock Palette",
        help_text="Quantité stockée par palette"
    )

    # Poids par niveau de stock
    unit_stock_weight = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Poids Stock Unitaire (kg)",
        help_text="Poids par unité en kilogrammes"
    )
    
    package_stock_weight = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Poids Stock Colis (kg)",
        help_text="Poids par colis en kilogrammes"
    )
    
    carton_stock_weight = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Poids Stock Carton (kg)",
        help_text="Poids par carton en kilogrammes"
    )
    
    pallet_stock_weight = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Poids Stock Palette (kg)",
        help_text="Poids par palette en kilogrammes"
    )

    # Volume par niveau de stock
    unit_stock_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Volume Stock Unitaire (m³)",
        help_text="Volume par unité en mètres cubes"
    )
    
    package_stock_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Volume Stock Colis (m³)",
        help_text="Volume par colis en mètres cubes"
    )
    
    carton_stock_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Volume Stock Carton (m³)",
        help_text="Volume par carton en mètres cubes"
    )
    
    pallet_stock_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=3, 
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Volume Stock Palette (m³)",
        help_text="Volume par palette en mètres cubes"
    )

    # Codes-barres par niveau de stock
    unit_stock_barcode = models.CharField(
        max_length=30, 
        blank=True, 
        null=True,
        unique=True,
        verbose_name="Code-barre Unitaire",
        help_text="Code-barre par unité"
    )
    
    package_stock_barcode = models.CharField(
        max_length=30, 
        blank=True, 
        null=True,
        unique=True,
        verbose_name="Code-barre Colis",
        help_text="Code-barre par colis"
    )
    
    carton_stock_barcode = models.CharField(
        max_length=30, 
        blank=True, 
        null=True,
        unique=True,
        verbose_name="Code-barre Carton",
        help_text="Code-barre par carton"
    )
    
    pallet_stock_barcode = models.CharField(
        max_length=30, 
        blank=True, 
        null=True,
        unique=True,
        verbose_name="Code-barre Palette",
        help_text="Code-barre par palette"
    )
    
    # ==================== NUMÉROS DE SÉRIE ====================
    n_serie = models.BooleanField(
        default=False,
        verbose_name="Numéro de série requis",
        help_text="Si True, cet article nécessite la récolte de numéros de série après préparation"
    )

    history = HistoricalRecords()
    
    def clean(self):
        # Validation pour le contrôle des lots
        if self.tracabilite in ['LOT', 'LOT_DLC']:
            if self.controle_lot_par_prevu is None:
                raise ValidationError({
                    'controle_lot_par_prevu': "Vous devez spécifier si le lot est prévu à la réception (True) ou à calculer (False)"
                })
        else:
            if self.controle_lot_par_prevu is not None and self.controle_lot_par_prevu:
                raise ValidationError({
                    'controle_lot_par_prevu': "Le contrôle par lot prévu n'est disponible que pour les traçabilités LOT ou LOT+DLC"
                })

        # Validation DLC existante
        if self.tracabilite == 'LOT_DLC':
            if not self.dlc_type:
                raise ValidationError({'dlc_type': "Le type de DLC doit être choisi si la traçabilité est LOT_DLC."})
        else:
            if self.dlc_type:
                raise ValidationError({'dlc_type': "Le type de DLC doit être vide si la traçabilité n'est pas LOT_DLC."})

    def save(self, *args, **kwargs):
        # Si code_interne est vide ou None, générer automatiquement un code unique basé sur la référence
        if not self.code_interne or self.code_interne == '':
            base_code = self.reference_article if self.reference_article else 'ART'
            i = 1
            # Génère un code_interne unique qui n'existe pas déjà
            unique_code = base_code
            while Article.objects.filter(code_interne=unique_code).exclude(pk=self.pk).exists():
                unique_code = f"{base_code}-{i}"
                i += 1
            self.code_interne = unique_code
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_article}"


class NumeroSerie(models.Model):
    """
    Modèle simplifié pour gérer les numéros de série des articles
    Pas besoin d'emplacement, stock ou statut article - juste traçabilité commande
    """
    
    # Identification
    numero_serie = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Numéro de série",
        help_text="Numéro de série unique de l'article"
    )
    
    # Article associé
    reference_article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='numeros_serie',
        verbose_name="Article",
        help_text="Article auquel appartient ce numéro de série"
    )
    
    # Lot associé (si traçabilité lot + série)
    n_lot = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="N° Lot",
        help_text="Numéro de lot associé (depuis ListCommande.nlot)"
    )
    
    # Traçabilité commande
    commande_preparee = models.ForeignKey(
        'commande.Commande',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='numeros_serie_prepares',
        verbose_name="Commande préparée",
        help_text="Commande pour laquelle ce numéro de série a été récolté"
    )
    
    # Ligne de commande (ListCommande)
    list_commande = models.ForeignKey(
        'commande.ListCommande',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='numeros_serie',
        verbose_name="Ligne de commande",
        help_text="Ligne de commande (ListCommande) associée"
    )
    
    # Tâche de récolte mobile
    detail_recolte_serie_mobile = models.ForeignKey(
        'mobile.Detail_recolteSerieMobile',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='numeros_serie',
        verbose_name="Tâche récolte mobile",
        help_text="Tâche de récolte mobile associée"
    )
    
    # Utilisateur
    user_creation = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='numeros_serie_crees',
        verbose_name="Utilisateur création"
    )
    
    # Dates
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    
    date_modification = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification"
    )
    
    # Observation
    observation = models.TextField(
        null=True,
        blank=True,
        verbose_name="Observation"
    )
    
    class Meta:
        verbose_name = "Numéro de série"
        verbose_name_plural = "Numéros de série"
        indexes = [
            models.Index(fields=['numero_serie']),
            models.Index(fields=['commande_preparee', 'reference_article']),
            models.Index(fields=['list_commande']),
        ]
    
    def __str__(self):
        return f"{self.numero_serie} - {self.reference_article}"


class Fournisseur(models.Model):

    STATUT_FOURNISSEUR = (
        ('ACTIVER', 'ACTIVER'),
        ('DESACTIVER', 'DESACTIVER'),
    )

    TYPE_FOURNISSEUR = (
        ('INTERNE', 'INTERNE'),
        ('EXTERNE', 'EXTERNE'),
    )

    reference_fournisseur = models.CharField(max_length=50, null=True, unique=True)
    nom_fournisseur = models.CharField(max_length=100, null=True, verbose_name="BUSINESS PARTNER")
    type_fournisseur = models.CharField(max_length=50, null=True, choices=TYPE_FOURNISSEUR, default=TYPE_FOURNISSEUR[0][0])
    statut_fournisseur = models.CharField(max_length=50, null=True, choices=STATUT_FOURNISSEUR, default=STATUT_FOURNISSEUR[0][0], editable=False)
    compte_fournisseur = models.ForeignKey(Compte, null=True, on_delete=models.SET_NULL)
    adresse = models.CharField(max_length=255, null=True, blank=True, verbose_name="Adresse")
    ville = models.CharField(max_length=100, null=True, blank=True, verbose_name="Ville")
    pays = models.CharField(max_length=100, null=True, blank=True, verbose_name="Pays")
    code_postal = models.CharField(max_length=20, null=True, blank=True, verbose_name="Code Postal")
    telephone = models.CharField(max_length=50, null=True, blank=True, verbose_name="Téléphone")
    email = models.EmailField(null=True, blank=True, verbose_name="E-mail")
    contact_principal = models.CharField(max_length=100, null=True, blank=True, verbose_name="Contact principal")
    numero_identification_fiscale = models.CharField(max_length=100, null=True, blank=True, verbose_name="N° Identification Fiscale")
    est_fournisseur_logistique = models.BooleanField(default=False, verbose_name="Est un fournisseur logistique")
    est_fournisseur_matiere = models.BooleanField(default=False, verbose_name="Est un fournisseur de matière première")
    est_fournisseur_service = models.BooleanField(default=False, verbose_name="Est un fournisseur de services")
    note = models.TextField(null=True, blank=True, verbose_name="Note / Commentaire")
    date_created_fournisseur = models.DateTimeField(auto_now_add=True, null=True)
    date_updated_fournisseur = models.DateTimeField(auto_now=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = ("Business Partner")
        verbose_name_plural = ("Business Partners")

    def __str__(self):
        return self.nom_fournisseur

class Transporteur(models.Model):

    STATUT_TRANSPORTEUR = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    code_transporteur=models.CharField(max_length=50,null=True,unique=True)
    nom_transporteur=models.CharField(max_length=50,null=True,unique=True)
    statut_transporteur=models.CharField(max_length=50,null=True,choices=STATUT_TRANSPORTEUR,default=STATUT_TRANSPORTEUR[0][0],editable=False)
    date_created_transporteur=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_transporteur=models.DateTimeField(auto_now=True,null=True)
  
    history = HistoricalRecords()
    def __str__(self) :
        return self.nom_transporteur

class Origine(models.Model):

    STATUT_ORIGINE = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    code_origine=models.CharField(max_length=50,null=True,unique=True)
    nom_origine=models.CharField(max_length=50,null=True,unique=True)
    statut_origine=models.CharField(max_length=50,null=True,choices=STATUT_ORIGINE,default=STATUT_ORIGINE[0][0],editable=False)
    date_created_origine=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_origine=models.DateTimeField(auto_now=True,null=True)
  
    history = HistoricalRecords()
    def __str__(self) :
        return self.nom_origine


class LieuReception(models.Model):

    STATUT_LIEU = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )
    code_lieu_reception = models.CharField(max_length=50,null=True,unique=True)
    lieu_reception = models.CharField(max_length=50,null=True,unique=True)
    magasin_reception=models.ForeignKey(Magasin,null=True,on_delete=models.SET_NULL,default=1,editable=False)
    statut_lieu=models.CharField(max_length=50,null=True,choices=STATUT_LIEU,default=STATUT_LIEU[0][0],editable=False)
    date_created_lieu=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_lieu=models.DateTimeField(auto_now=True,null=True)

    history = HistoricalRecords()
    def __str__(self) :
        return self.lieu_reception



class Unite(models.Model):

    STATUT_UNITE = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    code_unite = models.CharField(max_length=50,null=True,unique=True)
    nom_unite = models.CharField(max_length=50,null=True,unique=True)
    statut_unite=models.CharField(max_length=50,null=True,choices=STATUT_UNITE,default=STATUT_UNITE[0][0],editable=False)
    date_created_unite=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_unite=models.DateTimeField(auto_now=True,null=True)

    history = HistoricalRecords()
    def __str__(self) :
        return self.nom_unite

class Stock(models.Model):


    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    quantiter_dispo = models.IntegerField(null=True,verbose_name="QUANTITE Disponible",default= 0,validators=[validate_even])
    quantite_reserver = models.IntegerField(null=True,verbose_name="QUANTITE Reserver",default= 0,validators=[validate_even], help_text="Quantité réservée par les commandes lancées")
    quantite_reserver_transfert = models.IntegerField(
        null=True,
        default=0,
        verbose_name="QUANTITE Reserver Transfert",
        validators=[validate_even],
        help_text="Quantité réservée par les transferts en cours"
    )
    date_created_article=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_article=models.DateTimeField(auto_now=True,editable=False)
    reference_emplacement = models.ForeignKey(Emplacement,on_delete=models.SET_NULL,null=True)
    date_expiration = models.DateField(null=True,blank=True,verbose_name="DLC")
    observation = models.TextField(max_length=250 ,null=True, default='Importer')
    # Traçabilité
    n_lot = models.CharField(max_length=100, null=True, blank=True, verbose_name="N° Lot")
    date_fabrication = models.DateField(null=True, blank=True, verbose_name="Date de fabrication")
    dlc = models.DateField(null=True, blank=True, verbose_name="Date Limite de Consommation")
    lpn = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        validators=[validate_lpn],
        verbose_name="LPN",
        help_text="License Plate Number - Identifiant unique de l'unité logistique"
    )



    history = HistoricalRecords()
    
    class Meta:
        unique_together = ['reference_article', 'n_lot', 'reference_emplacement', 'lpn']
    
    @property
    def quantite_totale(self):
        """Stock total sur l'emplacement"""
        return (self.quantiter_dispo or 0) + (self.quantite_reserver or 0) + (self.quantite_reserver_transfert or 0)
    
    @property
    def quantite_disponible_reelle(self):
        """Quantité réellement disponible (pour nouvelles commandes)"""
        return self.quantiter_dispo or 0
    
    @property
    def quantite_disponible_pour_transfert(self):
        """Quantité disponible pour transfert (disponible - réservé commandes)"""
        return (self.quantiter_dispo or 0) - (self.quantite_reserver or 0)
    
    def clean(self):
        # 1. Vérifie selon le mode de traçabilité de l'article
        # Si aucun article lié, ne pas effectuer ces validations
        if not self.reference_article:
            return

        if self.reference_article.tracabilite == 'LOT' and not self.n_lot:
            raise ValidationError("Le numéro de lot est requis pour cet article.")

        if self.reference_article.tracabilite == 'LOT_DLC':
            if not self.n_lot:
                raise ValidationError("Le numéro de lot est requis pour cet article.")
            if not self.dlc:
                raise ValidationError("La DLC est requise pour cet article.")
    def __str__(self) :
        return str(self.id)

class Preparateur(models.Model):

    STATUT_PREPARATEUR = (
        ('ACTIVER','ACTIVER'),
        ('DESACTIVER','DESACTIVER'),
    )

    code_preparateur=models.CharField(max_length=50,null=True,unique=True)
    nom_preparateur=models.CharField(max_length=50,null=True,unique=True)
    statut_transporteur=models.CharField(max_length=50,null=True,choices=STATUT_PREPARATEUR,default=STATUT_PREPARATEUR[0][0],editable=False)
    date_created_transporteur=models.DateTimeField(auto_now_add=True,null=True)
    date_updated_transporteur=models.DateTimeField(auto_now=True,null=True)
  
    history = HistoricalRecords()
    def __str__(self) :
        return self.nom_preparateur
    
class MouvementStockQuerySet(QuerySet):
    """QuerySet personnalisé pour faciliter l'accès aux mouvements"""
    
    def entrees(self):
        """Retourne uniquement les mouvements d'entrée"""
        return self.filter(type_mouvement='ENTREE')
    
    def sorties(self):
        """Retourne uniquement les mouvements de sortie"""
        return self.filter(type_mouvement='SORTIE')
    
    def transferts(self):
        """Retourne uniquement les transferts internes"""
        return self.filter(type_mouvement='TRANSFERT')
    
    def externes(self):
        """Retourne les mouvements externes (ENTREE + SORTIE)"""
        return self.filter(type_mouvement__in=['ENTREE', 'SORTIE'])
    
    def internes(self):
        """Retourne les mouvements internes (TRANSFERT)"""
        return self.filter(type_mouvement='TRANSFERT')
    
    def par_categorie(self, categorie):
        """Filtre par catégorie (EXTERNE ou INTERNE)"""
        return self.filter(categorie_mouvement=categorie)
    
    def par_article(self, article):
        """Filtre par article"""
        return self.filter(article=article)
    
    def par_emplacement(self, emplacement_code):
        """Filtre par emplacement"""
        return self.filter(emplacement_code=emplacement_code)
    
    def par_periode(self, date_debut, date_fin):
        """Filtre par période"""
        return self.filter(date__gte=date_debut, date__lte=date_fin)


class MouvementStockManager(models.Manager):
    """Manager personnalisé avec les querysets"""
    
    def get_queryset(self):
        return MouvementStockQuerySet(self.model, using=self._db)
    
    def entrees(self):
        return self.get_queryset().entrees()
    
    def sorties(self):
        return self.get_queryset().sorties()
    
    def transferts(self):
        return self.get_queryset().transferts()
    
    def externes(self):
        return self.get_queryset().externes()
    
    def internes(self):
        return self.get_queryset().internes()

    
class MouvementStock(models.Model):
    # 🔗 Lien dynamique vers l'article (optionnel pour l'admin ou historique)
    article = models.ForeignKey('Article', on_delete=models.SET_NULL, null=True, blank=True)

    # 🔒 Données figées issues de l'article (copiées à la création du mouvement)
    reference_article = models.CharField(max_length=50)
    designation_article = models.CharField(max_length=255)
    famille_article = models.CharField(max_length=100, blank=True, null=True)
    rotation_type = models.CharField(max_length=10, blank=True, null=True)
    unite_mesure = models.CharField(max_length=10, blank=True, null=True)
    tracabilite = models.CharField(max_length=10, blank=True, null=True)
    controle_lot_par_prevu = models.CharField(max_length=10, blank=True, null=True)
    dlc_type = models.CharField(max_length=10, blank=True, null=True)
    duree_vie_jours = models.PositiveIntegerField(blank=True, null=True)

    # 🧾 Données de lot
    n_lot = models.CharField(max_length=100)
    dlc = models.DateField(blank=True, null=True)

    # 🔁 Mouvement
    categorie_mouvement = models.CharField(
        max_length=20,
        choices=[
            ('EXTERNE', 'Mouvement Externe'),  # ENTREE/SORTIE
            ('INTERNE', 'Mouvement Interne'),   # TRANSFERT
        ],
        help_text="Catégorie pour distinguer mouvements externes/internes",
        blank=True, null=True
    )
    type_mouvement = models.CharField(
        choices=[('ENTREE', 'Entrée'), ('SORTIE', 'Sortie'), ('TRANSFERT', 'Transfert')],
        max_length=10
    )
    quantite = models.PositiveIntegerField()

    # 🏷️ Emplacement figé
    emplacement_code = models.CharField(max_length=100)  # Emplacement destination (ou emplacement pour ENTREE/SORTIE)
    emplacement_source = models.CharField(max_length=100, blank=True, null=True)  # Emplacement source (pour TRANSFERT uniquement)

    # 🔗 Références pour traçabilité
    reference_reception = models.ForeignKey('reception.Reception', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Référence Réception (pour ENTREE)")
    reference_commande = models.ForeignKey('commande.Commande', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Référence Commande (pour SORTIE)")
    reference_transfert = models.CharField(max_length=50, blank=True, null=True, verbose_name="Référence Transfert")
    
    # ✅ NOUVEAU : Lien vers TransfertMobile
    transfert_mobile = models.ForeignKey(
        'mobile.TransfertMobile',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mouvements',
        verbose_name="Transfert Mobile",
        help_text="Lien vers le transfert mobile si créé via l'application mobile"
    )
    
    # 🏷️ LPN (License Plate Number) - Identifiant unique de l'unité logistique
    lpn = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        validators=[validate_lpn],
        verbose_name="LPN",
        help_text="License Plate Number - Identifiant unique de l'unité logistique"
    )

    # 👤 Infos supplémentaires
    date = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Opérateur")
    
    # Manager personnalisé avec querysets
    objects = MouvementStockManager()
    
    class Meta:
        verbose_name = "Mouvement de Stock"
        verbose_name_plural = "Mouvements de Stock"
        indexes = [
            models.Index(fields=['type_mouvement', 'date']),
            models.Index(fields=['categorie_mouvement', 'date']),
            models.Index(fields=['article', 'date']),
            models.Index(fields=['emplacement_code', 'date']),
            models.Index(fields=['reference_article', 'date']),
            models.Index(fields=['lpn', 'date']),
            models.Index(fields=['lpn']),
        ]
        ordering = ['-date']

    def __str__(self):
        return f"{self.date.strftime('%d-%m-%Y')} - {self.type_mouvement} - {self.reference_article} - {self.quantite}"

    def save(self, *args, **kwargs):
        # Définir automatiquement la catégorie selon le type de mouvement
        if not self.categorie_mouvement:
            if self.type_mouvement == 'TRANSFERT':
                self.categorie_mouvement = 'INTERNE'
            elif self.type_mouvement in ['ENTREE', 'SORTIE']:
                self.categorie_mouvement = 'EXTERNE'
        
        # Si c'est une création ET qu'un article est lié
        if self._state.adding and self.article:
            self.reference_article = self.article.reference_article
            self.designation_article = self.article.designation_article
            self.famille_article = getattr(self.article, 'famille_article', '')
            self.rotation_type = getattr(self.article, 'rotation_type', '')
            self.unite_mesure = getattr(self.article, 'unite_mesure', '')
            self.tracabilite = getattr(self.article, 'tracabilite', '')
            self.controle_lot_par_prevu = getattr(self.article, 'controle_lot_par_prevu', '')
            self.dlc_type = getattr(self.article, 'dlc_type', '')
            self.duree_vie_jours = getattr(self.article, 'duree_vie_jours', None)
        super().save(*args, **kwargs)

class Parametrage(models.Model):
    multiple_lots_autorises = models.BooleanField(default=False, verbose_name="Autoriser plusieurs lots par emplacement")
    rangement_emplacement_preferer = models.BooleanField(default=False, verbose_name="Rangement automatique sur l'emplacement préféré")
    use_prefix_metier = models.BooleanField(
        default=False,
        verbose_name="Utiliser les préfixes métier pour les LPN",
        help_text="Si coché, les LPN utiliseront le préfixe métier (ex: TRAN pour transfert). Sinon, préfixe standard LPN."
    )
    afficher_type_unite_logistique = models.BooleanField(
        default=False,
        verbose_name="Afficher le type d'unité logistique (Palette/Carton/Colis/Conteneur)",
        help_text="Si coché, le champ 'Type d'unité logistique' sera visible lors de la génération de LPN. Par défaut, ce champ est masqué."
    )
    # Ajoute ici d'autres paramètres globaux si besoin

    class Meta:
        verbose_name = "Paramétrage global"
        verbose_name_plural = "Paramétrage global"

    def save(self, *args, **kwargs):
        self.pk = 1  # Force l'ID à 1 pour garantir l'unicité
        super().save(*args, **kwargs)

    def __str__(self):
        return "Paramétrage global"

    @classmethod
    def get_solo(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj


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
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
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


class LpnPool(models.Model):
    """
    Pool de LPN pré-générés (pré-impression / transferts).
    """
    STATUTS = (
        ("DISPONIBLE", "Disponible"),
        ("RESERVE", "Réservé"),
        ("AFFECTE", "Affecté"),
        ("CONSUME", "Consommé"),
        ("EXPIRE", "Expiré"),
    )

    SOURCES = (
        ("PRE_IMPRESSION", "Pré-impression"),
        ("TRANSFERT", "Transfert"),
        ("IMPORT", "Import externe"),
        ("AUTRE", "Autre"),
    )

    UNITE_LOGISTIQUE = (
        ('PALETTE', 'Palette'),
        ('CARTON', 'Carton'),
        ('COLIS', 'Colis'),
        ('CONTENEUR', 'Conteneur'),
    )

    code = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        validators=[validate_lpn],
        verbose_name="Code LPN",
    )
    statut = models.CharField(
        max_length=15,
        choices=STATUTS,
        default="DISPONIBLE",
        db_index=True,
    )
    source = models.CharField(
        max_length=20,
        choices=SOURCES,
        default="PRE_IMPRESSION",
    )
    type_unite_logistique = models.CharField(
        max_length=20,
        choices=UNITE_LOGISTIQUE,
        null=True,
        blank=True,
        help_text="Type d'unité logistique (optionnel)",
    )
    date_generation = models.DateTimeField(auto_now_add=True, db_index=True)
    date_affectation = models.DateTimeField(null=True, blank=True)
    date_consommation = models.DateTimeField(null=True, blank=True)
    date_expiration = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date d'expiration si LPN non utilisé",
    )
    duree_validite_jours = models.IntegerField(
        default=30,
        help_text="Durée de validité en jours (défaut: 30)",
    )
    meta = models.JSONField(
        null=True,
        blank=True,
        help_text="Métadonnées (réservation, import, etc.)",
    )
    
    # Champs impression
    STATUTS_IMPRESSION = (
        ('NON_IMPRIME', 'Non imprimé'),
        ('EN_IMPRESSION', 'En impression'),
        ('IMPRIME', 'Imprimé'),
        ('ERREUR_IMPRESSION', 'Erreur impression'),
    )
    
    FORMATS_ETIQUETTE = (
        ('ZPL', 'ZPL (Zebra)'),
        ('EPL', 'EPL (Epson)'),
        ('PDF', 'PDF'),
        ('HTML', 'HTML'),
    )
    
    statut_impression = models.CharField(
        max_length=20,
        choices=STATUTS_IMPRESSION,
        default='NON_IMPRIME',
        db_index=True,
        verbose_name="Statut impression"
    )
    date_impression = models.DateTimeField(null=True, blank=True)
    imprimante = models.CharField(max_length=100, null=True, blank=True)
    format_etiquette = models.CharField(
        max_length=20,
        choices=FORMATS_ETIQUETTE,
        default='ZPL',
        verbose_name="Format étiquette"
    )
    lot_impression = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text="Identifiant du lot d'impression"
    )
    nombre_impressions = models.IntegerField(default=0, verbose_name="Nombre d'impressions")
    erreur_impression = models.TextField(null=True, blank=True, verbose_name="Erreur impression")

    class Meta:
        verbose_name = "Pool LPN"
        verbose_name_plural = "Pools LPN"
        indexes = [
            models.Index(fields=['statut', 'date_generation']),
            models.Index(fields=['code', 'statut']),
            models.Index(fields=['statut_impression', 'date_impression']),
            models.Index(fields=['lot_impression', 'statut_impression']),
        ]
        ordering = ['-date_generation']

    def __str__(self):
        return f"{self.code} - {self.statut}"

    def affecter(self, user=None):
        if self.statut not in ['DISPONIBLE', 'RESERVE']:
            raise ValidationError(f"Impossible d'affecter un LPN avec le statut {self.statut}")
        ancien_statut = self.statut
        self.statut = 'AFFECTE'
        self.date_affectation = timezone.now()
        self.save()
        LpnAudit.objects.create(
            lpn=self.code,
            operation='AFFECTATION',
            ancien_statut=ancien_statut,
            nouveau_statut='AFFECTE',
            user=user,
        )

    def consommer(self, user=None):
        if self.statut != 'AFFECTE':
            raise ValidationError("Seuls les LPN affectés peuvent être consommés")
        ancien_statut = self.statut
        self.statut = 'CONSUME'
        self.date_consommation = timezone.now()
        self.save()
        LpnAudit.objects.create(
            lpn=self.code,
            operation='CONSOMMATION',
            ancien_statut=ancien_statut,
            nouveau_statut='CONSUME',
            user=user,
        )

    def annuler_affectation(self, user=None):
        if self.statut != 'AFFECTE':
            raise ValidationError("Seuls les LPN affectés peuvent être annulés")
        if Stock.objects.filter(lpn=self.code, quantiter_dispo__gt=0).exists():
            raise ValidationError("Le LPN est déjà utilisé dans le stock, impossible d'annuler")
        ancien_statut = self.statut
        self.statut = 'DISPONIBLE'
        self.date_affectation = None
        self.save()
        LpnAudit.objects.create(
            lpn=self.code,
            operation='ANNULATION',
            ancien_statut=ancien_statut,
            nouveau_statut='DISPONIBLE',
            user=user,
        )

    def reserver(self, reservation_id, user=None):
        if self.statut != 'DISPONIBLE':
            raise ValidationError("Seuls les LPN disponibles peuvent être réservés")
        ancien_statut = self.statut
        self.statut = 'RESERVE'
        self.meta = {'reservation_id': reservation_id}
        self.save()
        LpnAudit.objects.create(
            lpn=self.code,
            operation='RESERVATION',
            ancien_statut=ancien_statut,
            nouveau_statut='RESERVE',
            user=user,
        )

    def valider_compatibilite_ul(self, type_ul_demande):
        if self.type_unite_logistique and self.type_unite_logistique != type_ul_demande:
            return False, f"LPN incompatible : {self.type_unite_logistique} vs {type_ul_demande}"
        return True, "Compatible"

    @classmethod
    def nettoyer_lpn_expires(cls):
        date_limite = timezone.now() - timedelta(days=30)
        expires = cls.objects.filter(
            statut='DISPONIBLE',
            date_generation__lt=date_limite
        )
        count = expires.count()
        for lpn in expires:
            ancien_statut = lpn.statut
            lpn.statut = 'EXPIRE'
            lpn.save()
            LpnAudit.objects.create(
                lpn=lpn.code,
                operation='EXPIRATION',
                ancien_statut=ancien_statut,
                nouveau_statut='EXPIRE',
            )
        return count


class LpnLotImpression(models.Model):
    """
    Regroupe un ensemble de LPN pour impression en lot.
    """
    STATUTS_LOT = (
        ('EN_ATTENTE', 'En attente'),
        ('EN_IMPRESSION', 'En impression'),
        ('IMPRIME', 'Imprimé'),
        ('ERREUR', 'Erreur'),
    )
    
    FORMATS_ETIQUETTE = (
        ('ZPL', 'ZPL (Zebra)'),
        ('EPL', 'EPL (Epson)'),
        ('PDF', 'PDF'),
        ('HTML', 'HTML'),
    )
    
    code_lot = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        verbose_name="Code lot"
    )
    date_creation = models.DateTimeField(auto_now_add=True, db_index=True)
    date_impression = models.DateTimeField(null=True, blank=True)
    createur = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Créateur"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUTS_LOT,
        default='EN_ATTENTE',
        db_index=True
    )
    nombre_lpn = models.IntegerField(default=0, verbose_name="Nombre de LPN")
    nombre_imprime = models.IntegerField(default=0, verbose_name="Nombre imprimé")
    format_etiquette = models.CharField(
        max_length=20,
        choices=FORMATS_ETIQUETTE,
        default='ZPL',
        verbose_name="Format étiquette"
    )
    imprimante = models.CharField(max_length=100, null=True, blank=True, verbose_name="Imprimante")
    meta = models.JSONField(
        null=True,
        blank=True,
        help_text="Métadonnées du lot (filtres, critères, etc.)"
    )
    
    class Meta:
        verbose_name = "Lot d'impression LPN"
        verbose_name_plural = "Lots d'impression LPN"
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['statut', 'date_creation']),
            models.Index(fields=['code_lot', 'statut']),
        ]
    
    def __str__(self):
        return f"{self.code_lot} - {self.statut} ({self.nombre_imprime}/{self.nombre_lpn})"
    
    def calculer_progression(self):
        """Calcule le pourcentage de progression de l'impression"""
        if self.nombre_lpn == 0:
            return 0
        return int((self.nombre_imprime / self.nombre_lpn) * 100)
