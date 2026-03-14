from django.db import models
from commande.models import Commande,Preparation
from master.models import Preparateur,Compte,Article,Stock,Magasin,Famille,Fournisseur, Transporteur, Origine , LieuReception, Unite, Emplacement
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError
class ConsoliderIndex(models.Model):

    STATUT_CONSOLIDER = (
        ('Creer','Creer'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    
    date_created_consolider=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_consolider=models.DateTimeField(auto_now=True,editable=False)
    nbr =models.IntegerField(null=True,default= 0)
    statut_consolider=models.CharField(max_length=50,null=True,choices=STATUT_CONSOLIDER,default='Creer',editable=False)
    


    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)


class ConsoliderDetails(models.Model):

    STATUT_DISPATCH = (
        ('Creer','Creer'),
        ('DISPATCH','DISPATCH'),
        ('TERMINER','TERMINER'),
    )
    consolider_id= models.ForeignKey(ConsoliderIndex,null=True,on_delete=models.CASCADE)
    reference_commande_consolider= models.ForeignKey(Commande,null=True,on_delete=models.SET_NULL)
    ptl_id =models.IntegerField(null=True,default= 0)
    statut_ptl=models.CharField(max_length=50,null=True,choices=STATUT_DISPATCH,default='Creer',editable=False)
    date_created_consolider_detail=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_consolider_detail=models.DateTimeField(auto_now=True,editable=False)

    


    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)

class ConsoliderList(models.Model):
    consolider_id= models.ForeignKey(ConsoliderIndex,null=True,on_delete=models.CASCADE)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    emplacement= models.ForeignKey(Emplacement,null=True,on_delete=models.SET_NULL)
    quantiter = models.IntegerField(null=True,default= 0)
    date_created_consolider_list=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_consolider_list=models.DateTimeField(auto_now=True,editable=False)

    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)
    
class DispatchList(models.Model):
    STATUT_DISPATCH = (
        ('Creer','Creer'),
        ('DISPATCH','DISPATCH'),
        ('TERMINER','TERMINER'),
    )
    consolider_id= models.ForeignKey(ConsoliderIndex,null=True,on_delete=models.CASCADE)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    quantiter = models.IntegerField(null=True,default= 0)
    date_created_dispatch_list=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_dispatch_list=models.DateTimeField(auto_now=True,editable=False)
    statut_dispatch=models.CharField(max_length=50,null=True,choices=STATUT_DISPATCH,default='Creer',editable=False)

    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)

class DispatchListDetail(models.Model):
    STATUT_DISPATCH_DETAIL = (
        ('Creer','Creer'),
        ('DISPATCH','DISPATCH'),
        ('TERMINER','TERMINER'),
    )
    consolider_id= models.ForeignKey(ConsoliderIndex,null=True,on_delete=models.CASCADE)
    commande_id = models.ForeignKey(Commande,null=True,on_delete=models.SET_NULL)
    dispatch_list=models.ForeignKey(DispatchList,null=True,on_delete=models.SET_NULL)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    quantiter = models.IntegerField(null=True,default= 0)
    quantiter_preparer=models.IntegerField(null=True,default= 0)
    preparation_id = models.CharField(max_length=100,null=True,default="")
    date_created_dispatch_list_detail=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_dispatch_list_detail=models.DateTimeField(auto_now=True,editable=False)
    statut_dispatch_detail=models.CharField(max_length=50,null=True,choices=STATUT_DISPATCH_DETAIL,default='Creer',editable=False)
    date_dispatch=models.DateTimeField(null=True,editable=False)

    consolider_commande=models.ForeignKey(ConsoliderDetails,null=True,on_delete=models.SET_NULL)
    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)

    
