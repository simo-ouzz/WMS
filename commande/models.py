from django.db import models
from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver

from master.models import Preparateur,Compte,Article,Stock,Magasin,Famille,Fournisseur, Transporteur, Emplacement
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)



def validate_even(value):
    # Permettre None (géré par null=True dans le modèle)
    if value is None:
        return
    if value < 0 :
        raise ValidationError(
            ('%(value)s doit etre positive'),
            params={'value': value},
        )
# Create your models here.

class Commande(models.Model):
    STATUT = (
        ('Creer','Creer'),
        ('Suprimer','Suprimer'),
        ('En cours','En cours'),
        ('A Preparer','A Preparer'),
        ('En Preparation','En Preparation'),
        ('Preparer','Preparer'),
        ('Livraison','Livraison'),
        ('Livrer','Livrer'),
        ('Archiver','Archiver'),
    )
    CONDITION = (
        ('BL','BL'),
        ('CHEQUE','CHEQUE'),
        ('TRAITE','TRAITE'),
        ('ESPECE','ESPECE'),
    )
    CONSOLIDER = (
        ('NO','NO'),
        ('CONSOLIDER','CONSOLIDER'),
        ('DISPATCHER','DISPATCHER'),
    )
    n_commande = models.CharField(max_length=50,null=True,verbose_name='N° de Commande')
    n_commande_client = models.CharField(max_length=50,null=True,blank=True,verbose_name='N° Commande Client')
    client=models.ForeignKey(Fournisseur,null=True,on_delete=models.SET_NULL,verbose_name = "Client") 
    famille_commande=models.ForeignKey(Famille,null=True,on_delete=models.SET_NULL)
    compte_commande=models.ForeignKey(Compte,null=True,on_delete=models.CASCADE)
    magasin = models.ForeignKey(Magasin, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Entrepôt")
    sous_client = models.CharField(max_length=50,null=True,blank=True)
    date_prevu_commande=models.DateField(null=True,blank=True,verbose_name="Date Prévue Livraison")
    condition=models.CharField(max_length=50,null=True,choices=CONDITION,default='BL')
    quantite= models.IntegerField(null=True,blank=True,validators=[validate_even],default=0)
    quantite_preparer= models.IntegerField(default= 0,editable=False)
    preparateur=models.ForeignKey(Preparateur,null=True,blank=True,on_delete=models.SET_NULL,verbose_name = "Preparateur") 
    
    
    nom_transporteur = models.ForeignKey(Transporteur,null=True,on_delete=models.SET_NULL,blank=True)
    nbr_carton = models.IntegerField(null=True,blank=True,validators=[validate_even])
    immatriculation=models.CharField(max_length=50,null=True,blank=True)
    date_chargement=models.DateField(null=True,blank=True,verbose_name="Date de Chargement")
    ville = models.CharField(max_length=50,null=True,blank=True)
    desinataire = models.CharField(max_length=50,null=True,blank=True,verbose_name="Destinataire")
    n_bl= models.CharField(max_length=50,null=True,blank=True,verbose_name="Numero de BL Client")
    n_declaration=models.CharField(max_length=50,null=True,blank=True,verbose_name="Numero de Declarationt")
   
    nbr_uvc = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    nbr_palette = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    volume_commande = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    poids_commande = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    chauffeur=models.CharField(max_length=50,null=True,blank=True)
    adresse_livraison = models.CharField(max_length=50,null=True,blank=True)
    telephone = models.IntegerField(null=True,blank=True,validators=[validate_even])

    date_bl=models.DateField(null=True,blank=True,verbose_name="Date BL")
    date_livraison_bl=models.DateField(null=True,blank=True,verbose_name="Date de livraison BL")
    date_livraison=models.DateTimeField(null=True,editable=False)
    date_created_commande=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_commande=models.DateTimeField(auto_now=True,editable=False)
    
    statut_commande=models.CharField(max_length=50,null=True,choices=STATUT,default='Creer')
    statut_CONSOLIDER=models.CharField(max_length=50,null=True,choices=CONSOLIDER,default='NO',editable=False)

    consomable1= models.IntegerField(default=0,validators=[validate_even],verbose_name="Carton 60*30*40")
    consomable2= models.IntegerField(default=0,validators=[validate_even],verbose_name="Carton 40*30*30")
    consomable3= models.IntegerField(default=0,validators=[validate_even],verbose_name="Carton 25*18*22")
    consomable4= models.IntegerField(default=0,validators=[validate_even],verbose_name="Carton 22*10*15")
    consomable5= models.IntegerField(default=0,validators=[validate_even],verbose_name="Carton 20*10*10")

    date_statut_en_cours=models.DateTimeField(null=True,editable=False)
    date_statut_a_preparer=models.DateTimeField(null=True,editable=False)
    date_statut_en_preparation=models.DateTimeField(null=True,editable=False)
    date_statut_preparer=models.DateTimeField(null=True,editable=False)
    date_statut_livraison=models.DateTimeField(null=True,editable=False)
    date_statut_livrer=models.DateTimeField(null=True,editable=False)
    date_statut_archiver=models.DateTimeField(null=True,editable=False)
    date_statut_suprimer=models.DateTimeField(null=True,editable=False)
    date_annuler_analyse=models.DateTimeField(null=True,editable=False)
    date_annuler_preparation=models.DateTimeField(null=True,editable=False)
    history = HistoricalRecords()

    def __str__(self) :
        return self.n_commande or f"Commande #{self.id}"


@receiver(pre_save, sender=Commande)
def generate_commande_reference_signal(sender, instance, **kwargs):
    """
    Génère automatiquement la référence de commande si elle n'est pas fournie.
    Format : CMD-YYYY-XXXXX (séquence globale annuelle)
    """
    # Ne générer que si la référence est vide ou None
    if not instance.n_commande or instance.n_commande.strip() == '':
        from commande.utils import generate_commande_reference
        instance.n_commande = generate_commande_reference(instance)
        logger.info(f"Référence de commande générée automatiquement : {instance.n_commande}")


@receiver(pre_save, sender=Commande)
def calculate_commande_quantite_signal(sender, instance, **kwargs):
    """
    Calcule automatiquement la quantité de la commande en consolidant les quantités prévues des lignes de commande.
    """
    # Si la commande existe déjà (a un ID), calculer la quantité à partir des ListCommande
    if instance.pk:
        from django.db.models import Sum
        from commande.models import ListCommande
        total_quantite = ListCommande.objects.filter(
            reference_commande=instance,
            statut_article__in=['Creer', 'Valider', 'Preparer'],
            quantite_prevue__gt=0  # Exclure les lignes avec quantité 0 ou None
        ).aggregate(total=Sum('quantite_prevue'))['total'] or 0
        
        instance.quantite = total_quantite
        logger.debug(f"Quantité de la commande {instance.id} calculée automatiquement : {instance.quantite}")


    



class ListCommande(models.Model):

    STATUT_ARTICLE = (
        ('Creer','Creer'),
        ('Valider','Valider'),
        ('Suprimer','Suprimer'),
        ('Preparer','Preparer'),
        ('Expedier','Expédier'),
    )

    reference_commande= models.ForeignKey(Commande,null=True,on_delete=models.CASCADE,editable=False)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL,verbose_name="REFERENCE ARTICLE")
    quantite_prevue = models.IntegerField(null=True,blank=True,verbose_name="QUANTITE PREVUE",validators=[validate_even])
    quantite_preparer = models.IntegerField(null=True,verbose_name="QUANTITE PREPARER",default= 0,validators=[validate_even])
    ecart = models.IntegerField(null=True,blank=True,editable=False)
    nlot = models.CharField(max_length=50, null=True, blank=True, verbose_name="N° LOT")
    dlc = models.DateField(null=True, blank=True, verbose_name="DLC")
    date_created_article=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_article=models.DateTimeField(auto_now=True,editable=False)
    preparateur = models.CharField(max_length=50,null=True,blank=True)
    observation = models.CharField(max_length=50,null=True,blank=True)
    statut_article=models.CharField(max_length=50,null=True,choices=STATUT_ARTICLE,default='Creer')
    date_status_expedier = models.DateTimeField(null=True)
    date_status_preparer = models.DateTimeField(null=True)
    

    history = HistoricalRecords()

    def __str__(self) :
        return str(self.id)


# Signaux pour mettre à jour la quantité de commande après modification des lignes
# Définis après la classe ListCommande pour éviter NameError
@receiver(post_save, sender='commande.ListCommande')
def update_commande_quantite_after_save(sender, instance, created, **kwargs):
    """
    Met à jour la quantité de la commande après sauvegarde d'une ligne de commande.
    Calcule la somme des quantites_prevue des lignes avec statut Creer, Valider ou Preparer.
    """
    if instance.reference_commande and instance.reference_commande.pk:
        from django.db.models import Sum
        from commande.models import ListCommande
        total_quantite = ListCommande.objects.filter(
            reference_commande=instance.reference_commande,
            statut_article__in=['Creer', 'Valider', 'Preparer'],
            quantite_prevue__gt=0  # Exclure les lignes avec quantité 0 ou None
        ).aggregate(total=Sum('quantite_prevue'))['total'] or 0
        
        # Utiliser update() pour éviter de déclencher les signaux de Commande
        Commande.objects.filter(pk=instance.reference_commande.pk).update(quantite=total_quantite)
        logger.debug(f"Quantité de la commande {instance.reference_commande.id} mise à jour après sauvegarde ligne : {total_quantite}")


@receiver(post_delete, sender='commande.ListCommande')
def update_commande_quantite_after_delete(sender, instance, **kwargs):
    """
    Met à jour la quantité de la commande après suppression d'une ligne de commande.
    Calcule la somme des quantites_prevue des lignes restantes avec statut Creer, Valider ou Preparer.
    """
    if instance.reference_commande and instance.reference_commande.pk:
        from django.db.models import Sum
        from commande.models import ListCommande
        total_quantite = ListCommande.objects.filter(
            reference_commande=instance.reference_commande,
            statut_article__in=['Creer', 'Valider', 'Preparer'],
            quantite_prevue__gt=0  # Exclure les lignes avec quantité 0 ou None
        ).aggregate(total=Sum('quantite_prevue'))['total'] or 0
        
        # Utiliser update() pour éviter de déclencher les signaux de Commande
        Commande.objects.filter(pk=instance.reference_commande.pk).update(quantite=total_quantite)
        logger.debug(f"Quantité de la commande {instance.reference_commande.id} mise à jour après suppression ligne : {total_quantite}")


class Preparation(models.Model):

    STATUT_ARTICLE = (
        ('Creer','Creer'),
        ('Valider','Valider'),
        ('DISPONIBLE','DISPONIBLE'),
        ('NON DISPONIBLE','NON DISPONIBLE'),
        ('Suprimer','Suprimer'),
        ('PREPARATION','PREPARATION'),
        ('PREPARER','PREPARER'),
    )

    reference_commande= models.ForeignKey(Commande,null=True,on_delete=models.CASCADE)
    reference_detail_commande= models.ForeignKey(ListCommande,null=True,on_delete=models.CASCADE)
    quantite_prevue = models.IntegerField(null=True,verbose_name="QUANTITE PREVUE",default= 0,editable=False)
    quantite_preparer = models.IntegerField(null=True,verbose_name="QUANTITE PREPARER",default= 0)
    ecart = models.IntegerField(null=True,blank=True,default=0,editable=False)
    date_created_article=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_article=models.DateTimeField(auto_now=True,editable=False)
    date_statut_preparer=models.DateTimeField(null=True,editable=False)
    reference_emplacement = models.ForeignKey(Emplacement,on_delete=models.SET_NULL,null=True)
    statut_preparation=models.CharField(max_length=50,null=True,choices=STATUT_ARTICLE,default='Creer',editable=False)
    reference_stock= models.ForeignKey(Stock,null=True,on_delete=models.SET_NULL)


    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)

