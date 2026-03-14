from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone

# Create your models here.
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.auth.models import Group, Permission
from master.models import Article,Emplacement,Stock


from django.contrib.auth.models import User



class ReceptionMobile(models.Model):
    STATUT_RECEPTION_PDA = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    statut_reception_pda=models.CharField(max_length=50,null=True,choices=STATUT_RECEPTION_PDA,default='En attente',editable=False)
    reference_reception=models.CharField()
    reference_reception_2=models.CharField()
    compte_reception=models.CharField()
    nom_fournisseur=models.CharField()
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    
class ReceptionPdaMobile(models.Model):

    
    STATUT_RANGEMENT_PDA = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('RANGER','RANGER'),
    )

    reception = models.ForeignKey(ReceptionMobile,null=True,on_delete=models.CASCADE)
    date_created_reception_pda=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_reception_pda=models.DateTimeField(auto_now=True,editable=False)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    reference_emplacement = models.ForeignKey(Emplacement,null=True,on_delete=models.SET_NULL)
    suggeree_reference_emplacement = models.ForeignKey(Emplacement, null=True, blank=True, on_delete=models.SET_NULL, related_name='pda_suggestions')
    quantite_ranger = models.IntegerField(null=True)
    date_statut_ranger = models.DateTimeField(null=True,blank=True,editable=False)
    statut_rangement_pda=models.CharField(max_length=50,null=True,choices=STATUT_RANGEMENT_PDA,default='Creer',editable=False)
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    user_pda = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    n_lot = models.CharField(max_length=50, null=True, blank=True)
    lpn = models.CharField(max_length=40, null=True, blank=True, verbose_name="LPN", help_text="License Plate Number")




class CommandeMobile(models.Model):

    STATUT_COMMANDE = (
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    
    reference_commande = models.CharField()
    date_created_commande=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_commande=models.DateTimeField(auto_now=True,editable=False)
    statut_commande=models.CharField(max_length=50,null=True,choices=STATUT_COMMANDE,default='En attente',editable=False)
    client = models.CharField()
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    
    
    
class Detail_commandeMobile(models.Model):
    STATUT_DETAIL_COMMANDE = (
        ('En attente','En attente'),
        ('Preparer','Preparer'),
    )
    
    commande = models.ForeignKey(CommandeMobile,null=True,on_delete=models.CASCADE)
    preparation = models.OneToOneField('commande.Preparation', null=True, blank=True, on_delete=models.SET_NULL, related_name='detail_commande_mobile')
    date_created_detail_commande=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_detail_commande=models.DateTimeField(auto_now=True,editable=False)
    statut_detail_commande=models.CharField(max_length=50,null=True,choices=STATUT_DETAIL_COMMANDE,default='En attente',editable=False)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    reference_emplacement = models.ForeignKey(Emplacement,null=True,on_delete=models.SET_NULL, related_name='preparation_emplacement')
    quantite_a_preparer = models.IntegerField(null=True)
    quantite_preparer = models.IntegerField(null=True)
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_preparer = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    user_pda = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    n_lot = models.CharField(max_length=50, null=True, blank=True)
    
class TransfertMobile(models.Model):
    STATUT_Transfert = (
        ('Creer', 'Creer'),
        ('En attente', 'En attente'),
        ('En cours', 'En cours'),
        ('Transferer', 'Transferer'),
    )
    
    reference_article = models.ForeignKey(Article, null=True, on_delete=models.SET_NULL)
    ancien_reference_emplacement = models.ForeignKey(Emplacement, null=True, on_delete=models.SET_NULL, related_name='transferts_ancien')
    nouveau_reference_emplacement = models.ForeignKey(Emplacement, null=True, on_delete=models.SET_NULL, related_name='transferts_nouveau')
    ancien_stock_id = models.ForeignKey(Stock, null=True, on_delete=models.SET_NULL, related_name='tstock_ancien')
    nouveaux_stock_id = models.ForeignKey(Stock, null=True, on_delete=models.SET_NULL, related_name='ctock_nouveaux')
    quantite_transferer = models.IntegerField(null=True)
    date_debut_transfert = models.DateTimeField(null=True, blank=True, editable=False)
    date_fin_transfert = models.DateTimeField(null=True, blank=True, editable=False)
    statut_transfert = models.CharField(max_length=50, null=True, choices=STATUT_Transfert, default='Creer', editable=False)
    date_statut_en_attente = models.DateTimeField(null=True, blank=True, editable=False)
    date_statut_en_cours = models.DateTimeField(null=True, blank=True, editable=False)
    date_statut_cloturer = models.DateTimeField(null=True, blank=True, editable=False)
    
    # Champs pour support LPN
    lpn = models.CharField(max_length=40, null=True, blank=True, verbose_name="LPN")
    is_lpn_transfert = models.BooleanField(default=False, verbose_name="Transfert LPN complet")
    generer_nouveau_lpn = models.BooleanField(default=False, verbose_name="Générer nouveau LPN (transfert partiel)")
    observation = models.TextField(null=True, blank=True, verbose_name="Observation")
    
    # Traçabilité utilisateur
    user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Utilisateur",
        help_text="Utilisateur ayant créé le transfert"
    )


class RecolteSerieMobile(models.Model):
    """
    Modèle d'en-tête pour la récolte de numéros de série sur PDA
    TOTALEMENT SÉPARÉ de CommandeMobile (préparation)
    """
    
    STATUT_RECOLTE = (
        ('En attente', 'En attente'),
        ('En cours', 'En cours'),
        ('Cloturer', 'Cloturer'),
    )
    
    # Référence à la commande (pas CommandeMobile)
    reference_commande = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Référence Commande",
        help_text="N° de commande (n_commande)"
    )
    
    # Lien vers la commande web
    commande_web = models.ForeignKey(
        'commande.Commande',
        null=True,
        on_delete=models.CASCADE,
        related_name='recoltes_serie_mobile_header',
        verbose_name="Commande Web"
    )
    
    # Client
    client = models.CharField(
        max_length=255,
        verbose_name="Client"
    )
    
    # Statut
    statut_recolte = models.CharField(
        max_length=50,
        choices=STATUT_RECOLTE,
        default='En attente',
        editable=False,
        verbose_name="Statut Récolte"
    )
    
    # Dates
    date_created = models.DateTimeField(
        auto_now_add=True,
        editable=False
    )
    date_updated = models.DateTimeField(
        auto_now=True,
        editable=False
    )
    date_statut_en_attente = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_en_cours = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_cloturer = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    
    class Meta:
        verbose_name = "En-tête récolte série mobile"
        verbose_name_plural = "En-têtes récolte série mobile"
        indexes = [
            models.Index(fields=['reference_commande', 'statut_recolte']),
        ]
    
    def __str__(self):
        return f"Récolte {self.reference_commande} - {self.statut_recolte}"


class Detail_recolteSerieMobile(models.Model):
    """
    Modèle pour les tâches de récolte de numéros de série sur PDA
    TOTALEMENT SÉPARÉ de Detail_commandeMobile (préparation)
    """
    
    STATUT_RECOLTE = (
        ('En attente', 'En attente'),
        ('Recolter', 'Recolter'),
    )
    
    # En-tête récolte série (séparé de CommandeMobile)
    recolte_serie = models.ForeignKey(
        RecolteSerieMobile,
        null=True,
        on_delete=models.CASCADE,
        related_name='details_recolte',
        verbose_name="En-tête récolte série"
    )
    
    # Ligne de commande (ListCommande)
    list_commande = models.ForeignKey(
        'commande.ListCommande',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='recoltes_serie_mobile',
        verbose_name="Ligne de commande",
        help_text="Ligne de commande (ListCommande) nécessitant récolte série"
    )
    
    # Article
    reference_article = models.ForeignKey(
        Article,
        null=True,
        on_delete=models.SET_NULL,
        verbose_name="Article"
    )
    
    # Quantité à récolter (depuis ListCommande.quantite_preparer)
    quantite_a_recolter = models.IntegerField(
        null=True,
        verbose_name="Quantité à récolter"
    )
    
    # Quantité récoltée (nombre de n° série scannés)
    quantite_recoltee = models.IntegerField(
        null=True,
        default=0,
        verbose_name="Quantité récoltée"
    )
    
    # N° lot (depuis ListCommande.nlot)
    n_lot = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="N° Lot"
    )
    
    # Statut
    statut_recolte = models.CharField(
        max_length=50,
        choices=STATUT_RECOLTE,
        default='En attente',
        editable=False,
        verbose_name="Statut récolte"
    )
    
    # Dates
    date_created = models.DateTimeField(
        auto_now_add=True,
        editable=False
    )
    date_updated = models.DateTimeField(
        auto_now=True,
        editable=False
    )
    date_statut_en_attente = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_recolter = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    
    # Utilisateur PDA
    user_pda = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Utilisateur PDA"
    )
    
    class Meta:
        verbose_name = "Tâche récolte série mobile"
        verbose_name_plural = "Tâches récolte série mobile"
        indexes = [
            models.Index(fields=['recolte_serie', 'statut_recolte']),
            models.Index(fields=['list_commande']),
        ]
    
    def __str__(self):
        return f"Tâche {self.id} - {self.reference_article} ({self.statut_recolte})"


# ==================== MODÈLES RÉCEPTION MOBILE (SÉPARÉS DU RANGEMENT) ====================

class ReceptionMobileReception(models.Model):
    """
    En-tête de réception mobile sur PDA.
    SÉPARÉ de ReceptionMobile (utilisé pour le rangement).
    """
    
    STATUT_RECEPTION_MOBILE = (
        ('En attente', 'En attente'),
        ('En cours', 'En cours'),
        ('Cloturer', 'Cloturer'),
    )
    
    # Lien vers la réception web
    reception_web = models.ForeignKey(
        'reception.Reception',
        on_delete=models.CASCADE,
        related_name='receptions_mobile_header',
        verbose_name="Réception Web"
    )
    
    # Informations de la réception
    reference_reception = models.CharField(
        max_length=100,
        verbose_name="Référence Réception"
    )
    reference_reception_2 = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="N° BL"
    )
    compte_reception = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )
    nom_fournisseur = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Fournisseur"
    )
    
    # Statut
    statut_reception_mobile = models.CharField(
        max_length=50,
        choices=STATUT_RECEPTION_MOBILE,
        default='En attente',
        editable=False,
        verbose_name="Statut Réception Mobile"
    )
    
    # Dates
    date_created = models.DateTimeField(
        auto_now_add=True,
        editable=False
    )
    date_updated = models.DateTimeField(
        auto_now=True,
        editable=False
    )
    date_statut_en_attente = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_en_cours = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_cloturer = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    
    class Meta:
        verbose_name = "Réception mobile"
        verbose_name_plural = "Réceptions mobiles"
        indexes = [
            models.Index(fields=['reference_reception', 'statut_reception_mobile']),
            models.Index(fields=['reception_web']),
        ]
    
    def __str__(self):
        return f"{self.reference_reception} - {self.statut_reception_mobile}"


class ReceptionPdaMobileReception(models.Model):
    """
    Ligne de réception mobile (article à réceptionner).
    SÉPARÉ de ReceptionPdaMobile (utilisé pour le rangement).
    """
    
    STATUT_RECEPTION_MOBILE = (
        ('En attente', 'En attente'),
        ('En cours', 'En cours'),
        ('Receptionner', 'Receptionner'),
    )
    
    STATUT_ARTICLE = (
        ('Prevu', 'Prévu'),
        ('Ajoute', 'Ajouté'),
    )
    
    # Lien vers l'entête
    reception_mobile = models.ForeignKey(
        ReceptionMobileReception,
        on_delete=models.CASCADE,
        related_name='lignes_reception',
        verbose_name="Réception Mobile"
    )
    
    # Lien vers la ligne ListProduct (si article prévu)
    # Note: Seules les lignes ListProduct avec statut_product="Creer" sont utilisées
    list_product = models.ForeignKey(
        'reception.ListProduct',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receptions_mobile',
        verbose_name="Ligne Réception Web",
        help_text="Lien vers ListProduct (uniquement lignes avec statut='Creer')"
    )
    
    # Article
    reference_article = models.ForeignKey(
        Article,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Article"
    )
    
    # Quantités
    quantite_prevue = models.IntegerField(
        default=0,
        verbose_name="Quantité Prévue"
    )
    quantite_recue = models.IntegerField(
        default=0,
        verbose_name="Quantité Reçue"
    )
    quantite_conforme = models.IntegerField(
        default=0,
        verbose_name="Quantité Conforme"
    )
    quantite_non_conforme = models.IntegerField(
        default=0,
        verbose_name="Quantité Non Conforme"
    )
    
    # Statut
    statut_reception_mobile = models.CharField(
        max_length=50,
        choices=STATUT_RECEPTION_MOBILE,
        default='En attente',
        editable=False,
        verbose_name="Statut Réception Mobile"
    )
    
    # Distinction article prévu vs ajouté
    statut_article = models.CharField(
        max_length=50,
        choices=STATUT_ARTICLE,
        default='Prevu',
        verbose_name="Statut Article"
    )
    
    # Traçabilité
    n_lot = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="N° Lot",
        help_text="Numéro de lot copié depuis ListProduct.n_lot (si présent)"
    )
    
    # Indicateur de vérification n_lot
    n_lot_verifie = models.BooleanField(
        default=False,
        verbose_name="N° Lot Vérifié",
        help_text="Indique si le n_lot a été vérifié lors d'une transaction"
    )
    
    # Indicateur si n_lot est requis (basé sur Article.tracabilite)
    n_lot_requis = models.BooleanField(
        default=False,
        verbose_name="N° Lot Requis",
        help_text="Indique si un n_lot est requis (basé sur Article.tracabilite)"
    )
    
    # Dates
    date_created = models.DateTimeField(
        auto_now_add=True,
        editable=False
    )
    date_updated = models.DateTimeField(
        auto_now=True,
        editable=False
    )
    date_statut_en_attente = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_en_cours = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    date_statut_receptionner = models.DateTimeField(
        null=True,
        blank=True,
        editable=False
    )
    
    # Utilisateur PDA
    user_pda = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Utilisateur PDA"
    )
    
    class Meta:
        verbose_name = "Ligne réception mobile"
        verbose_name_plural = "Lignes réception mobile"
        indexes = [
            models.Index(fields=['reception_mobile', 'statut_reception_mobile']),
            models.Index(fields=['reference_article']),
            models.Index(fields=['statut_article']),
        ]
    
    def __str__(self):
        return f"Ligne {self.id} - {self.reference_article} - {self.statut_reception_mobile}"


class ReceptionTransactionMobile(models.Model):
    """
    Enregistre chaque transaction de réception d'un article.
    Une ligne ReceptionPdaMobileReception peut avoir plusieurs transactions.
    """
    
    STATUT_QUALITE = (
        ('Conforme', 'Conforme'),
        ('Non Conforme', 'Non Conforme'),
    )
    
    # Lien vers la ligne de réception mobile
    reception_pda_mobile_reception = models.ForeignKey(
        ReceptionPdaMobileReception,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name="Ligne Réception Mobile"
    )
    
    # Article réceptionné
    reference_article = models.ForeignKey(
        Article,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Article"
    )
    
    # Quantité et qualité
    quantite = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantité"
    )
    statut_qualite = models.CharField(
        max_length=50,
        choices=STATUT_QUALITE,
        verbose_name="Statut Qualité"
    )
    
    # Statut article (prévu ou ajouté)
    statut_article = models.CharField(
        max_length=50,
        choices=[('Prevu', 'Prévu'), ('Ajoute', 'Ajouté')],
        default='Prevu',
        verbose_name="Statut Article"
    )
    
    # Traçabilité
    n_lot = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="N° Lot",
        help_text="Numéro de lot scanné lors de la transaction"
    )
    user_pda = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
        verbose_name="Utilisateur PDA"
    )
    date_transaction = models.DateTimeField(
        auto_now_add=True,
        editable=False
    )
    
    # Observations
    observation = models.TextField(
        null=True,
        blank=True,
        verbose_name="Observation"
    )
    
    class Meta:
        verbose_name = "Transaction réception mobile"
        verbose_name_plural = "Transactions réception mobile"
        indexes = [
            models.Index(fields=['reception_pda_mobile_reception', 'date_transaction']),
            models.Index(fields=['reference_article']),
        ]
        ordering = ['-date_transaction']
    
    def __str__(self):
        return f"Transaction {self.id} - {self.reference_article} - {self.quantite} {self.statut_qualite}"
