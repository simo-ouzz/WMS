from django.db import models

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
    statut_reception_pda=models.CharField(max_length=50,null=True,choices=STATUT_RECEPTION_PDA,default='Creer',editable=False)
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

    reception = models.ForeignKey(ReceptionMobile,null=True,on_delete=models.SET_NULL)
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
    sscc = models.CharField(max_length=40, null=True, blank=True)




class CommandeMobile(models.Model):

    STATUT_COMMANDE = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    
    reference_commande = models.CharField()
    date_created_commande=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_commande=models.DateTimeField(auto_now=True,editable=False)
    statut_commande=models.CharField(max_length=50,null=True,choices=STATUT_COMMANDE,default='Creer',editable=False)
    client = models.CharField()
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    
    
    
class Detail_commandeMobile(models.Model):
    STATUT_DETAIL_COMMANDE = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    
    commande = models.ForeignKey(CommandeMobile,null=True,on_delete=models.SET_NULL)
    date_created_detail_commande=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_detail_commande=models.DateTimeField(auto_now=True,editable=False)
    statut_detail_commande=models.CharField(max_length=50,null=True,choices=STATUT_DETAIL_COMMANDE,default='Creer',editable=False)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    reference_emplacement = models.ForeignKey(Emplacement,null=True,on_delete=models.SET_NULL)
    quantite_a_preparer = models.IntegerField(null=True)
    quantite_preparer = models.IntegerField(null=True)
    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    user_pda = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    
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

