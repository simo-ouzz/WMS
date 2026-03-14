from django.core.exceptions import ValidationError
from django.db import models
from master.models import Compte,Magasin,Famille
from simple_history.models import HistoricalRecords


class InterfaceStock(models.Model):
    STATUT_TRANSFER = (
        ('CREER','CREER'),
        ('TRANSFER','TRANSFER'),
        ('DESACTIVER','DESACTIVER'),
    )

    compte = models.ForeignKey(Compte, on_delete=models.CASCADE, null=True)
    status_magasin = models.BooleanField(default=False)
    magasin = models.ForeignKey(Magasin, on_delete=models.CASCADE, null=True, blank=True)
    status_famille = models.BooleanField(default=False)
    famille = models.ForeignKey(Famille, on_delete=models.CASCADE, null=True, blank=True)
    date_stock = models.TimeField(null=True, verbose_name='Time Transfer Stock')
    status = models.BooleanField(default=True)
    date_created_stock=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_stock=models.DateTimeField(auto_now=True,editable=False)
    status_transfer = models.CharField(max_length=50,null=True,choices=STATUT_TRANSFER,default='CREER',editable=False)
    date_dernier_transfer=models.DateTimeField(null=True,editable=False)
    status_dernier_transfer = models.BooleanField(default=False,editable=False)

    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.id)

    def clean(self):
        # Vérifier si un enregistrement existe déjà avec le même compte, status_magasin et status_famille
        existing_record = InterfaceStock.objects.filter(compte=self.compte, status_magasin=self.status_magasin, status_famille=self.status_famille).first()
        if existing_record:
            raise ValidationError(f"Un enregistrement avec ce compte ({self.compte}), status_magasin ({self.status_magasin}) et status_famille ({self.status_famille}) existe déjà. ID: {existing_record.id}")
        
        # Vérifier si un enregistrement existe déjà avec le même compte, status_magasin=False et status_famille=False
        existing_record = InterfaceStock.objects.filter(compte=self.compte, status_magasin=False, status_famille=False).first()
        if existing_record:
            raise ValidationError(f"Un enregistrement avec ce compte ({self.compte}) existe déjà avec status magasin = False et status famille = False. ID: {existing_record.id}")
        
        # Vérifier si un enregistrement existe déjà avec le même compte, status_magasin et status_famille=False
        existing_record = InterfaceStock.objects.filter(compte=self.compte, status_magasin=self.status_magasin, status_famille=False).first()
        if existing_record:
            raise ValidationError(f"Un enregistrement avec ce compte ({self.compte}), status magasin ({self.status_magasin}) et status famille = False existe déjà. ID: {existing_record.id}")
        
        # Vérifier si un enregistrement existe déjà avec le même compte, status_magasin=False et status_famille
        existing_record = InterfaceStock.objects.filter(compte=self.compte, status_magasin=False, status_famille=self.status_famille).first()
        if existing_record:
            raise ValidationError(f"Un enregistrement avec ce compte ({self.compte}), status magasin=False et status famille ({self.status_famille}) existe déjà. ID: {existing_record.id}")



