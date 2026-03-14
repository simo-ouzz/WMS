from import_export import resources
from .models import Article,Emplacement, Famille,Stock,Compte,Fournisseur, Magasin, Zone, Type_location
from import_export.widgets import ForeignKeyWidget
from import_export.fields import Field

class ArticleResource(resources.ModelResource):
    famille_article = Field(
        column_name='famille_article', 
        attribute = 'famille_article',
        widget = ForeignKeyWidget(Famille,'nom_famille'))

    emplacement_preferer = Field(
        column_name='emplacement_preferer',
        attribute = 'emplacement_preferer', 
        widget = ForeignKeyWidget(Emplacement,'reference_emplacement'))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ignorer les colonnes _id pour éviter les erreurs de validation
        self._meta.skip_unchanged = False

    def before_import_row(self, row, **kwargs):
        """
        Nettoie les données avant l'importation.
        Ignore les colonnes _id et utilise les colonnes sans _id.
        Si le fichier CSV contient des colonnes _id avec des valeurs textuelles,
        elles sont copiées dans les colonnes sans _id.
        """
        # Gérer famille_article_id -> famille_article
        if 'famille_article_id' in row:
            valeur_id = row.get('famille_article_id', '')
            # Si famille_article n'existe pas ou est vide, utiliser la valeur de _id
            if 'famille_article' not in row or not row.get('famille_article', ''):
                row['famille_article'] = valeur_id
            # Supprimer la colonne _id pour éviter les erreurs de validation
            del row['famille_article_id']
        
        # Gérer emplacement_preferer_id -> emplacement_preferer
        if 'emplacement_preferer_id' in row:
            valeur_id = row.get('emplacement_preferer_id', '')
            # Si emplacement_preferer n'existe pas ou est vide, utiliser la valeur de _id
            if 'emplacement_preferer' not in row or not row.get('emplacement_preferer', ''):
                row['emplacement_preferer'] = valeur_id
            # Supprimer la colonne _id pour éviter les erreurs de validation
            del row['emplacement_preferer_id']
        
        return super().before_import_row(row, **kwargs)

    class Meta:
        model = Article
        import_id_fields = ('reference_article',)
        fields=['famille_article','reference_article','designation_article','cod_bar1','emplacement_preferer']

class EmplacementResource(resources.ModelResource):
    magasin_emplacement = Field(
        column_name='magasin',
        attribute='magasin_emplacement',
        widget=ForeignKeyWidget(Magasin, 'nom_magasin')
    )

    zone = Field(
        column_name='zone',
        attribute='zone',
        widget=ForeignKeyWidget(Zone, 'zone_name')
    )

    type_location = Field(
        column_name="type_d_emplacement",
        attribute='type_location',
        widget=ForeignKeyWidget(Type_location, 'name')
    )

    class Meta:
        model = Emplacement
        import_id_fields = (
            'reference_emplacement',
            'code_emplacement',
        )
        fields = [
            'reference_emplacement',
            'code_emplacement',
            'magasin_emplacement',
            'zone',
            'type_location',
            'statut_emplacement',
            'capacity',
            'date_created_emplacement',
            'date_updated_emplacement',
        ]
        export_order = [
            'reference_emplacement',
            'code_emplacement',
            'magasin_emplacement',
            'zone',
            'type_location',
            'statut_emplacement',
            'capacity',
            'date_created_emplacement',
            'date_updated_emplacement',
        ]

class StockResource(resources.ModelResource):
    reference_article = Field(
        column_name='reference_article', 
        attribute = 'reference_article',
        widget = ForeignKeyWidget(Article,'reference_article'))

    reference_emplacement = Field(
        column_name='reference_emplacement',
        attribute = 'reference_emplacement', 
        widget = ForeignKeyWidget(Emplacement,'reference_emplacement'))

    class Meta:
        model = Stock
        import_id_fields = ('reference_article','reference_emplacement')
        fields=['reference_article','quantiter_dispo','reference_emplacement']

class FournisseurResource(resources.ModelResource):
    compte_fournisseur = Field(
        column_name='compte_fournisseur',
        attribute = 'compte_fournisseur', 
        widget = ForeignKeyWidget(Compte, 'name_compte')
    )

    class Meta:
        model = Fournisseur
        import_id_fields = ('reference_fournisseur', 'nom_fournisseur', 'compte_fournisseur')
        fields = [field.name for field in Fournisseur._meta.fields]
