 
from django.db import models
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
 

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
    quantite_reserver = models.IntegerField(null=True,verbose_name="QUANTITE Reserver",default= 0,validators=[validate_even])
    date_created_article=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_article=models.DateTimeField(auto_now=True,editable=False)
    reference_emplacement = models.ForeignKey(Emplacement,on_delete=models.SET_NULL,null=True)
    date_expiration = models.DateField(null=True,blank=True,verbose_name="DLC")
    observation = models.TextField(max_length=250 ,null=True, default='Importer')
    # Traçabilité
    n_lot = models.CharField(max_length=100, null=True, blank=True, verbose_name="N° Lot")
    date_fabrication = models.DateField(null=True, blank=True, verbose_name="Date de fabrication")
    dlc = models.DateField(null=True, blank=True, verbose_name="Date Limite de Consommation")



    history = HistoricalRecords()
    
    class Meta:
        unique_together = ['reference_article', 'n_lot', 'reference_emplacement']    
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
    type_mouvement = models.CharField(
        choices=[('ENTREE', 'Entrée'), ('SORTIE', 'Sortie')],
        max_length=10
    )
    quantite = models.PositiveIntegerField()

    # 🏷️ Emplacement figé
    emplacement_code = models.CharField(max_length=100)

    # 👤 Infos supplémentaires
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.date.strftime('%d-%m-%Y')} - {self.type_mouvement} - {self.reference_article} - {self.quantite}"

    def save(self, *args, **kwargs):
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
