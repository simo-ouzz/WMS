from cmath import e
from dataclasses import Field, field, fields
from django import forms
from django.forms import ModelForm
from master.models import Stock,Emplacement
from crispy_forms.helper import FormHelper
from django.core.exceptions import ValidationError

class TransfereLpnForm(forms.Form):
    """
    Formulaire pour transférer un LPN complet.
    """
    reference_emplacement = forms.ModelChoiceField(
        queryset=Emplacement.objects.none(),
        label="Emplacement destination",
        widget=forms.Select(attrs={'class': 'selectpicker', 'data-live-search': 'true'})
    )
    
    def __init__(self, *args, **kwargs):
        stock_source = kwargs.pop('stock_source', None)
        super().__init__(*args, **kwargs)
        
        if stock_source and stock_source.reference_emplacement:
            # Exclure l'emplacement source du queryset
            self.fields['reference_emplacement'].queryset = Emplacement.objects.exclude(
                id=stock_source.reference_emplacement.id
            ).filter(statut_emplacement='ACTIVER')

class TrasfereArticleForm(ModelForm):
    generer_nouveau_lpn = forms.BooleanField(
        required=False,
        initial=False,
        label="Générer un nouveau LPN (transfert partiel)",
        help_text="Si coché et stock source avec LPN, crée un nouveau LPN pour la partie transférée."
    )
    class Meta:
        model = Stock
        
        fields = ['reference_emplacement','quantiter_dispo','id', 'generer_nouveau_lpn']
        
        widgets = {
            'reference_emplacement': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }), 
               
        }
    def __init__(self, *args, **kwargs):
        # Add a reference to transfere to the form instance
        self.transfere = kwargs.pop('transfere', None)
        super().__init__(*args, **kwargs)
        # Exclude transfere.reference_emplacement from the queryset
        if self.transfere:
            self.fields['reference_emplacement'].queryset = Emplacement.objects.exclude(
                id=self.transfere.reference_emplacement.id
            )

    def clean(self):
        cleaned_data = super().clean()
        quantiter_dispo = cleaned_data.get('quantiter_dispo')
        generer_nouveau_lpn = cleaned_data.get('generer_nouveau_lpn')

        # Check if quantiter_dispo is greater than transfere.quantiter_dispo
        if quantiter_dispo is not None and self.transfere is not None:
            if quantiter_dispo > self.transfere.quantiter_dispo:
                raise ValidationError('Quantité supérieur aux disponible.')

        # Si pas de LPN source, ignorer la demande de génération
        if generer_nouveau_lpn and (not self.transfere or not getattr(self.transfere, 'lpn', None)):
            cleaned_data['generer_nouveau_lpn'] = False

        return cleaned_data

    
       
