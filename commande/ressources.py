from dataclasses import fields
from import_export import resources
from .models import ListCommande,Preparation,Commande
from master.models import Emplacement
from import_export.widgets import ForeignKeyWidget
from import_export.fields import Field


class ArticleList(resources.ModelResource):
    class Meta:
        model = ListCommande
        import_id_fields = ('reference_article',)
        fields=['reference_article']

class PreparationResource(resources.ModelResource):
    reference_article = Field(
        column_name='reference_detail_commande', 
        attribute = 'reference_detail_commande',
        widget = ForeignKeyWidget(ListCommande,'reference_article'))

    reference_emplacement = Field(
        column_name='reference_emplacement',
        attribute = 'reference_emplacement', 
        widget = ForeignKeyWidget(Emplacement,'reference_emplacement'))

    reference_emplacement = Field(
        column_name='reference_emplacement',
        attribute = 'reference_emplacement', 
        widget = ForeignKeyWidget(Emplacement,'reference_emplacement'))

    class Meta:
        model = Preparation
        import_id_fields = ('reference_article','quantite_preparer')
        fields=['id','reference_detail_commande__reference_article__reference_article','reference_detail_commande__reference_article__designation_article','reference_detail_commande__reference_article__famille_article','reference_commande','reference_detail_commande__reference_commande__statut_commande','reference_detail_commande__reference_commande__client__reference_fournisseur','reference_detail_commande__reference_commande__sous_client','reference_detail_commande','quantite_prevue','quantite_preparer','statut_preparation','reference_emplacement','date_created_article','date_updated_article']

class CommandeResource(resources.ModelResource):

    class Meta:
        model = Commande
        fields=['id','n_commande','client__nom_fournisseur','sous_client','compte_commande__name_compte','condition','date_prevu_commande','quantite','quantite_preparer','desinataire','nom_transporteur__nom_transporteur','date_created_commande','date_updated_commande','date_livraison','statut_commande','consomable1','consomable2','consomable3','consomable4','consomable5']

