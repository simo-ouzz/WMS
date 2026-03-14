from cmath import e
from dataclasses import Field, field, fields
from django import forms
from django.forms import ModelForm
from .models import ListProduct, Reception,Article
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Div, Fieldset
from master.models import Origine

class DateInput(forms.DateInput):
    input_type = 'date'

class ReceptionForms(ModelForm):
    class Meta:
        model = Reception
        fields = '__all__'
        exclude = [
            'statut_reception', 'compte_reception', 'lieu_reception', 'date_cloture_reception',
            'total_quantiter_recue', 'volume_reception', 'poids_reception', 'nbr_uvc', 'nbr_carton',
            'nbr_palette', 'nom_transporteur', 'chauffeur', 'cin_chauffeur', 'immatriculation',
            'n_scelle', 'date_statut_en_cours', 'date_statut_cloturer', 'date_statut_archiver',
            'date_statut_suprimer', 'date_created_reception', 'date_updated_reception'
        ]
        widgets = {
            'date_prevu_reception': DateInput(attrs={'class': 'form-control'}),
            'date_reception': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'nom_fournisseur': forms.Select(attrs={'class': 'selectpicker form-control', 'data-live-search': 'true'}),
            'category_reception': forms.Select(attrs={'class': 'form-control'}),
            'origine_reception': forms.Select(attrs={'class': 'selectpicker form-control', 'data-live-search': 'true'}),
            'reference_reception': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Référence de réception'}),
            'reference_reception_2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'N° de BL'}),
            'observation': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Observations...'}),
            'total_quantiter': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Quantité totale'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_class = 'needs-validation'
        self.helper.form_id = 'reception-form'
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Fieldset(
                'Informations de référence',
                Row(
                    Column('reference_reception', css_class='col-md-6 mb-3'),
                    Column('reference_reception_2', css_class='col-md-6 mb-3'),
                ),
                Row(
                    Column('magasin', css_class='col-md-6 mb-3'),
                ),
                css_class='mb-4'
            ),
            Fieldset(
                'Informations fournisseur',
                Row(
                    Column('nom_fournisseur', css_class='col-md-6 mb-3'),
                    Column('origine_reception', css_class='col-md-6 mb-3'),
                ),
                css_class='mb-4'
            ),
            Fieldset(
                'Catégorie de réception',
                Row(
                    Column('category_reception', css_class='col-md-6 mb-3'),
                    Column('total_quantiter', css_class='col-md-6 mb-3'),
                ),
                css_class='mb-4'
            ),
            Fieldset(
                'Dates',
                Row(
                    Column('date_prevu_reception', css_class='col-md-6 mb-3'),
                    Column('date_reception', css_class='col-md-6 mb-3'),
                ),
                css_class='mb-4'
            ),
            Fieldset(
                'Observations',
                Row(
                    Column('observation', css_class='col-md-12 mb-3'),
                ),
                css_class='mb-4'
            )
        )
        # Champs obligatoires
        self.fields['reference_reception'].required = True
        self.fields['reference_reception_2'].required = True
        self.fields['nom_fournisseur'].required = True
        self.fields['category_reception'].required = True
        self.fields['observation'].required = False
        self.fields['magasin'].required = True
        # Labels personnalisés
        self.fields['reference_reception'].label = 'Référence de réception'
        self.fields['reference_reception_2'].label = 'N° de BL'
        self.fields['total_quantiter'].label = 'Quantité totale prévue'
        # Help texts
        self.fields['reference_reception'].help_text = 'Identifiant unique de la réception'
        self.fields['reference_reception_2'].help_text = 'Numéro de bon de livraison'
        self.fields['total_quantiter'].help_text = 'Quantité totale attendue'

class ArticleForms(ModelForm):
    class Meta:
        model = ListProduct
        fields = ['reference_article','quantite_prevue']
        widgets = {
            'reference_article': forms.Select(attrs={ 'class': 'selectpicker','data-live-search':'true'}),

            
        }

class UploadFileForm(forms.Form):
    file = forms.FileField(widget=forms.FileInput(attrs={'class': "form-control"}))

