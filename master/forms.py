from django import forms
from master.models import LpnPool, Parametrage
from master.utils_lpn import generate_unique_lpn_metier

class GenererLpnPreimpressionForm(forms.Form):
    """Formulaire pour la page dédiée de génération LPN pré-impression"""
    nombre = forms.IntegerField(
        label="Nombre de LPN à générer",
        min_value=1,
        max_value=1000,
        initial=100,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 1000}),
        help_text="Entre 1 et 1000 LPN"
    )
    prefix = forms.CharField(
        label="Préfixe",
        max_length=10,
        required=False,
        initial="LPNP",
        widget=forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        help_text="Préfixe figé à LPNP pour la pré-impression"
    )
    type_unite_logistique = forms.ChoiceField(
        label="Type d'unité logistique",
        choices=[('', '---------')] + list(LpnPool.UNITE_LOGISTIQUE),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="Optionnel : Palette, Carton, Colis, Conteneur"
    )
    duree_validite_jours = forms.IntegerField(
        label="Durée de validité (jours)",
        min_value=1,
        max_value=365,
        initial=30,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 365}),
        help_text="Nombre de jours avant expiration si non utilisé (défaut: 30)"
    )
    
    def __init__(self, *args, **kwargs):
        """Initialise le formulaire et masque le champ type_unite_logistique si nécessaire"""
        super().__init__(*args, **kwargs)
        try:
            param = Parametrage.get_solo()
            afficher_type = getattr(param, 'afficher_type_unite_logistique', False)
            if not afficher_type:
                # Masquer le champ si le paramètre est False
                self.fields['type_unite_logistique'].widget = forms.HiddenInput()
        except Exception:
            # En cas d'erreur, masquer par défaut
            self.fields['type_unite_logistique'].widget = forms.HiddenInput()

