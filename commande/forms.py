from cmath import e
from dataclasses import Field, field, fields
from django import forms
from django.forms import ModelForm
from .models import ListCommande, Commande,Article, Preparation
from crispy_forms.helper import FormHelper
from master.models import Stock,Emplacement


class DateInput(forms.DateInput):
    input_type = 'date'

class CommandeForms(ModelForm):
    class Meta:
        model = Commande
        
        fields = ['n_commande','n_commande_client','compte_commande','magasin','client','sous_client','date_prevu_commande',
                 'nom_transporteur','nbr_carton','immatriculation','date_chargement','ville','desinataire','n_bl',
                 'n_declaration','condition','consomable1','consomable2','consomable3','consomable4','consomable5']
        
        widgets = {
            'date_prevu_commande':  DateInput(),
            'date_chargement': DateInput(),
            
            'client': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }),
            'compte_commande': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }),
            'nom_transporteur': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }),
        }

    def __init__(self, *args, **kwargs):
        """
        Surcharge de l'initialisation du formulaire
        """
        super().__init__(*args, **kwargs)
        # Tu modifies le label de la date de naissance pour rajouter le format
        # Tu utilises FormHelper pour customiser ton formulaire
        self.helper = FormHelper()
        # Tu définis l'id et la classe bootstrap de ton formulaire
        self.helper.form_class = 'form-horizontal'
        self.helper.form_id = 'registration-form'
        # Tu définis la taille des labels et des champs sur la grille
        self.helper.label_class = 'col-md-2'
        self.helper.field_class = 'col-md-8'
        
        # Si c'est une nouvelle commande (pas d'instance), cacher complètement le champ n_commande
        if not self.instance.pk:
            self.fields['n_commande'].required = False
            self.fields['n_commande'].widget = forms.HiddenInput()
        else:
            # Pour une commande existante, rendre en lecture seule (affiché pour information)
            self.fields['n_commande'].widget.attrs.update({
                'readonly': True
            })
        
        # Définir les champs requis
        self.fields['compte_commande'].required = True
        self.fields['client'].required = True
        self.fields['date_prevu_commande'].required = True
        self.fields['magasin'].required = True
        
        # Définir les champs optionnels (avec valeurs par défaut dans le modèle)
        self.fields['n_commande_client'].required = False
        self.fields['condition'].required = False
        self.fields['consomable1'].required = False
        self.fields['consomable2'].required = False
        self.fields['consomable3'].required = False
        self.fields['consomable4'].required = False
        self.fields['consomable5'].required = False
       
class ArticleForms(ModelForm):
    class Meta:
        model = ListCommande
        fields = ['reference_article','nlot','quantite_prevue','observation']
        
        widgets = {
            'reference_article': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }),
            
            
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Permettre quantite_prevue d'être None (optionnel)
        self.fields['quantite_prevue'].required = False


class PreparationForms(ModelForm):
    class Meta:
        model = Preparation
        fields = ['quantite_preparer']
        
class LivraisonForms(ModelForm):
    class Meta:
        model = Commande
        #fields = ['reference_reception','designation','fournisseur_externe','date_reception']
        fields = ['nom_transporteur','nbr_carton','immatriculation','date_chargement','ville','desinataire','n_bl','n_declaration','condition','consomable1','consomable2','consomable3','consomable4','consomable5']
        
        widgets = {
            
            'date_chargement':DateInput(),
            'nom_transporteur': forms.Select(attrs={'class': 'selectpicker', 'data-live-search':'true' }),
            
        }

    def __init__(self, *args, **kwargs):
        """
        Surcharge de l'initialisation du formulaire
        """
        super().__init__(*args, **kwargs)
        # Tu modifies le label de la date de naissance pour rajouter le format
        # Tu utilises FormHelper pour customiser ton formulaire
        self.helper = FormHelper()
        # Tu définis l'id et la classe bootstrap de ton formulaire
        self.helper.form_class = 'form-horizontal'
        self.helper.form_id = 'registration-form'
        # Tu définis la taille des labels et des champs sur la grille
        self.helper.label_class = 'col-md-2'
        self.helper.field_class = 'col-md-8'
        
        # Définir les champs optionnels (avec valeurs par défaut dans le modèle)
        self.fields['condition'].required = False
        self.fields['consomable1'].required = False
        self.fields['consomable2'].required = False
        self.fields['consomable3'].required = False
        self.fields['consomable4'].required = False
        self.fields['consomable5'].required = False

class UploadFileForm(forms.Form):
    file = forms.FileField(widget=forms.FileInput(attrs={'class': "form-control"}))

class EmplacementForms(ModelForm):
    class Meta:
        model = Preparation
        fields = ['reference_emplacement']
    
    def __init__(self, *args, **kwargs):
        
        self.request = kwargs.pop('article_id')
        super(EmplacementForms, self).__init__(*args, **kwargs)
        preparation =Preparation.objects.get(id=self.request)
        # this is pseudo code but you should get all variants
        # then get the product related to each variant
        variants = Stock.objects.filter(reference_article=preparation.reference_detail_commande.reference_article)
        emplacements= Emplacement.objects.none()
        # Gérer le cas où quantite_prevue est None
        quantite_prevue = preparation.quantite_prevue or 0
        for j in variants :
            if j.quantiter_dispo >= quantite_prevue and j!= preparation.reference_stock :
                emp = Emplacement.objects.filter(id=j.reference_emplacement.id)
                emplacements= emplacements | emp
            
        
        
        
            
        
        print(emplacements.count)
        
        self.fields['reference_emplacement'].queryset = emplacements


