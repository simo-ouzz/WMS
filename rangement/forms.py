
from dataclasses import Field, field, fields
from django import forms
from django.forms import ModelForm
from master.models import Emplacement

       
class EmplacementForms(ModelForm):
    class Meta:
        model = Emplacement
        fields = ['reference_emplacement',]
       
        



