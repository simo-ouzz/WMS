from email.policy import default
from sre_constants import CATEGORY
from django.db import models
from django.urls import reverse
from master.models import Compte,Article,Magasin,Famille,Fournisseur, Transporteur, Origine , LieuReception, Unite, Emplacement
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError



def validate_even(value):
    if value < 0 :
        raise ValidationError(
            ('%(value)s doit etre positive'),
            params={'value': value},
        )
# Create your models here.



class Reception(models.Model):
    STATUT = (
        ('Creer','Creer'),
        ('Suprimer','Suprimer'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
        ('Archiver','Archiver'),
    )
    CATEGORY = (
        ('Reception','Reception'),
        ('Retour','Retour'),
        ('Refus','Refus'),
    )
    reference_reception=models.CharField(max_length=50,null=True,verbose_name="Reference de Reception")
    reference_reception_2=models.CharField(max_length=50,null=True,verbose_name="N de BL")
    compte_reception=models.ForeignKey(Compte,null=True,on_delete=models.CASCADE,default=1,editable=False)
    lieu_reception = models.ForeignKey(LieuReception,null=True,on_delete=models.SET_NULL,default=1,editable=False)
    category_reception = models.CharField(max_length=50,null=True,choices=CATEGORY,default='Reception')
    nom_fournisseur=models.ForeignKey(Fournisseur,null=True,on_delete=models.SET_NULL,verbose_name="Fournisseur")
    date_cloture_reception= models.DateTimeField(null=True,editable=False)
    date_created_reception=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_reception=models.DateTimeField(auto_now=True,editable=False)
    total_quantiter = models.IntegerField(null=True,blank=True,validators=[validate_even])
    statut_reception=models.CharField(max_length=50,null=True,choices=STATUT,default='Creer')
   
    volume_reception = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    poids_reception = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    nbr_uvc = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    nbr_carton = models.IntegerField(null=True,blank=True,editable=False,validators=[validate_even])
    nbr_palette = models.IntegerField(default=0,validators=[validate_even])
    nom_transporteur = models.ForeignKey(Transporteur,null=True,on_delete=models.SET_NULL,blank=True,editable=False)
    chauffeur=models.CharField(max_length=50,null=True,blank=True,editable=False)
    cin_chauffeur=models.CharField(max_length=50,null=True,blank=True,editable=False)
    immatriculation=models.CharField(max_length=50,null=True,blank=True,editable=False)
    n_scelle = models.CharField(max_length=50,null=True,blank=True,editable=False)
    
    date_prevu_reception=models.DateField(null=True,blank=True,verbose_name="Date prevue ")
    date_reception=models.DateTimeField(null=True,blank=True,verbose_name="Date de reception réelle ")
    total_quantiter_recue = models.IntegerField(default=0,editable=False)
    observation=models.CharField(max_length=50,null=True,blank=True)
    origine_reception = models.ForeignKey(Origine,null=True,on_delete=models.SET_NULL,blank=True,default=1)
    magasin = models.ForeignKey(Magasin, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Entrepôt")

    date_statut_en_cours=models.DateTimeField(null=True,editable=False)
    date_statut_cloturer=models.DateTimeField(null=True,editable=False)
    date_statut_archiver=models.DateTimeField(null=True,editable=False)
    date_statut_suprimer=models.DateTimeField(null=True,editable=False)
    history = HistoricalRecords()

    def __str__(self) :
        return self.reference_reception


    

class ListProduct(models.Model):
    QUALITE = (
        ('COMFORME','COMFORME'),
        ('Non COMFORME','NON COMFORME'),
    )

    STATUT_ARTICLE = (
        ('Creer','Creer'),
        ('Suprimer','Suprimer'),
        ('Valider','Valider'),
    )
    reference_reception_index = models.ForeignKey(Reception,null=True,on_delete=models.CASCADE)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL,verbose_name="REFERENCE ARTICLE")
    n_lot = models.CharField(max_length=50,null=True,blank=True)
    dlc_article = models.DateField(null=True,blank=True,verbose_name="DLC")
    date_prod_article = models.DateField(null=True,blank=True,verbose_name="DATE PRODUCTION",editable=False)
    quantite_prevue = models.IntegerField(null=True,verbose_name="QUANTITE PREVUE",default= 0,validators=[validate_even])
    quantite_recue = models.IntegerField(null=True,blank=True,default=0,validators=[validate_even])
    ecart_product = models.IntegerField(null=True,blank=True,editable=False,verbose_name="Ecart")
    unite_article = models.ForeignKey(Unite,on_delete=models.SET_NULL,null=True,blank=True, default=1)
    prix_product = models.FloatField(null=True,blank=True)
    controle_qualite = models.CharField(max_length=50,null=True,blank=True,choices=QUALITE,default='COMFORME')
    date_created_product = models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_product = models.DateTimeField(auto_now=True,editable=False)
    statut_product = models.CharField(max_length=50,choices=STATUT_ARTICLE,default='Creer')

    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.reference_article)