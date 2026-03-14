from dataclasses import fields
from import_export import resources
from .models import Rangement
from master.models import Emplacement,Article
from import_export.widgets import ForeignKeyWidget
from import_export.fields import Field



class RangementResource(resources.ModelResource):
    
    reference_article = Field(
        column_name='reference_article', 
        attribute = 'reference_article',
        widget = ForeignKeyWidget(Article,'reference_article'))

    reference_emplacement = Field(
        column_name='reference_emplacement',
        attribute = 'reference_emplacement', 
        widget = ForeignKeyWidget(Emplacement,'reference_emplacement'))

    class Meta:
        model = Rangement
        import_id_fields = ('reference_reception',)
        fields=['id','reference_reception','reference_reception__reference_reception','reference_reception__statut_reception','reference_article','date_created_article','date_updated_article','quantite_ranger','reference_emplacement','statut_rangement','reference_stock']