from cmath import e
from dataclasses import Field, field, fields
from django import forms
from django.forms import ModelForm
from commande.models import Commande
from.models import ConsoliderDetails
from crispy_forms.helper import FormHelper
from master.models import Stock,Emplacement
from django.db.models import Subquery

class DateInput(forms.DateInput):
    input_type = 'date'




class NewFileForm(ModelForm):
    
    class Meta:
        model = ConsoliderDetails
        fields = ['reference_commande_consolider', 'ptl_id']
        widgets = {
            'reference_commande_consolider': forms.Select(attrs={
                'class': 'selectpicker', 
                'data-live-search': 'true'
            }),
        }

    def __init__(self, *args, **kwargs):
        consolider_id = kwargs.pop('initial', {}).get('consolider_id', [])
        super(NewFileForm, self).__init__(*args, **kwargs)
        print(consolider_id)
        # Filtrer les commandes en préparation
        self.fields['reference_commande_consolider'].queryset = Commande.objects.filter(
            statut_commande="En Preparation"
        ).exclude(
            id__in=Subquery(ConsoliderDetails.objects.values('reference_commande_consolider_id'))
        )
        
        # Récupérer les valeurs utilisées pour ptl_id
        used_ptl_ids = ConsoliderDetails.objects.filter(
                consolider_id=consolider_id
            ).values_list('ptl_id', flat=True)
        
        # Générer les choix pour ptl_id avec les numéros non utilisés
        available_ptl_ids = [(i, str(i)) for i in range(1, 22) if i not in used_ptl_ids]
        self.fields['ptl_id'].widget = forms.Select(choices=available_ptl_ids)


        




