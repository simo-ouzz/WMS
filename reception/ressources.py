from dataclasses import fields
from import_export import resources
from .models import ListProduct,Reception

class ArticleList(resources.ModelResource):
    class Meta:
        model = ListProduct
        import_id_fields = ('reference_article',)
        fields=['reference_article','magasin_article','date_prod_article','dlc_article','prix_product','n_lot']

class ReceptionResource(resources.ModelResource):
    class Meta:
        model = Reception
        fields=['id',
                    'reference_reception',
                    'compte_reception__name_compte',
                    'category_reception',
                    'nom_fournisseur__nom_fournisseur',
                    'date_created_reception',
                    'date_updated_reception',
                    'date_cloture_reception',
                    'statut_reception',
                    'nbr_palette',
                    'total_quantiter',
                    'total_quantiter_recue']