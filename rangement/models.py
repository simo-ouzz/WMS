from django.db import models
from reception.models import Reception,ListProduct,Emplacement
from master.models import Stock,Article
from simple_history.models import HistoricalRecords
from django.core.exceptions import ValidationError
from django.db.models.signals import post_save
from django.dispatch import receiver
from mobile.models import ReceptionMobile, ReceptionPdaMobile
from django.contrib.auth.models import User



def validate_even(value):
    if value < 0 :
        raise ValidationError(
            ('%(value)s doit etre positive'),
            params={'value': value},
        )

# Create your models here.

class Rangement(models.Model):

    STATUT_ARTICLE = (
        ('Rangement','Rangement'),
        ('A Ranger','A Ranger'),
        ('Ranger','Ranger'),
        ('Transfer','Transfer'),
    )
    QUALITE = (
        ('COMFORME','COMFORME'),
        ('Non COMFORME','NON COMFORME'),
    )
    reference_reception= models.ForeignKey(Reception,null=True,on_delete=models.CASCADE)
    reference_detail_reception= models.ForeignKey(ListProduct,null=True,on_delete=models.SET_NULL)
    reference_article = models.ForeignKey(Article,null=True,on_delete=models.SET_NULL)
    quantite_ranger = models.IntegerField(null=True,verbose_name="QUANTITE PREVUE",validators=[validate_even])
    date_created_article=models.DateTimeField(auto_now_add=True,editable=False)
    date_updated_article=models.DateTimeField(auto_now=True,editable=False)
    reference_emplacement = models.ForeignKey(Emplacement,on_delete=models.SET_NULL,null=True)
    statut_rangement=models.CharField(max_length=50,null=True,choices=STATUT_ARTICLE,default='A Ranger')
    reference_stock = models.ForeignKey(Stock, null=True, blank=True, on_delete=models.SET_NULL)
    controle_qualite = models.CharField(max_length=50,null=True,blank=True,choices=QUALITE,default='COMFORME')
    emplacement_precedent = models.CharField(max_length=50,null=True,blank=True,editable=False)
    lpn = models.CharField(max_length=40, null=True, blank=True, verbose_name="LPN", help_text="License Plate Number")
    source_choices = (
        ('web', 'WEB'),
        ('pda', 'PDA')
    )
    source_rangement = models.CharField(max_length=10, choices=source_choices, default='web')
    user_pda = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='rangement_user_pda')
    date_rangement_pda = models.DateTimeField(null=True, blank=True)


    history = HistoricalRecords()
    
    def __str__(self) :
        return str(self.reference_detail_reception)


@receiver(post_save, sender=Rangement)
def sync_rangement_to_pda(sender, instance: Rangement, created, **kwargs):
    """Auto-crée la tâche PDA si la réception est déjà lancée sur PDA."""
    if not created:
        return
    reception = instance.reference_reception
    if not reception:
        return
    # Chercher la réception mobile déjà lancée
    rec_mobile = ReceptionMobile.objects.filter(reference_reception=getattr(reception, 'reference_reception', None)).first()
    if not rec_mobile:
        return
    # Eviter doublons par article+emplacement (ou sans emplacement)
    exists = ReceptionPdaMobile.objects.filter(
        reception=rec_mobile,
        reference_article=instance.reference_article,
        reference_emplacement=instance.reference_emplacement,
    ).exists()
    if exists:
        return
    rpm = ReceptionPdaMobile.objects.create(
        reception=rec_mobile,
        reference_article=instance.reference_article,
        reference_emplacement=instance.reference_emplacement,
        quantite_ranger=instance.quantite_ranger or 0,
        lpn=instance.lpn if instance.lpn and instance.lpn.strip() else None,  # Copier le LPN si présent
    )
    # Suggestion par défaut
    if not rpm.suggeree_reference_emplacement:
        if instance.reference_emplacement:
            rpm.suggeree_reference_emplacement = instance.reference_emplacement
        elif getattr(instance.reference_article, 'emplacement_preferer', None):
            rpm.suggeree_reference_emplacement = instance.reference_article.emplacement_preferer
        rpm.save(update_fields=['suggeree_reference_emplacement'])