from django.db import models
from reception.models import Reception
from rangement.models import Rangement
from simple_history.models import HistoricalRecords
from django.contrib.auth.models import User
from master.models import Article,Emplacement

# Create your models here.
class ReceptionPdaDetails(models.Model):

    STATUT_RECEPTION_PDA = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('Cloturer','Cloturer'),
    )
    STATUT_RANGEMENT_PDA = (
        ('Creer','Creer'),
        ('En attente','En attente'),
        ('En cours','En cours'),
        ('RANGER','RANGER'),
    )
     
    reception = models.ForeignKey(Reception,null=True,on_delete=models.CASCADE)
    date_created_reception_pda=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_reception_pda=models.DateTimeField(auto_now=True,editable=False)
    statut_reception_pda=models.CharField(max_length=50,null=True,choices=STATUT_RECEPTION_PDA,default='Creer',editable=False)
    rangement = models.ForeignKey(Rangement,null=True,on_delete=models.SET_NULL)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    reference_emplacement = models.ForeignKey(Emplacement,on_delete=models.SET_NULL,null=True)

    quantite_ranger = models.IntegerField(null=True)
    date_statut_ranger = models.DateTimeField(null=True,blank=True,editable=False)
    statut_rangement_pda=models.CharField(max_length=50,null=True,choices=STATUT_RANGEMENT_PDA,default='Creer',editable=False)

    date_statut_en_attente = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_en_cours = models.DateTimeField(null=True,blank=True,editable=False)
    date_statut_cloturer = models.DateTimeField(null=True,blank=True,editable=False)
    user_pda = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    
    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)
    
    

