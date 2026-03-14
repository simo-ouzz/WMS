from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from import_export.admin import ImportExportModelAdmin
from .models import ListProduct, Reception
from .ressources import ArticleList,ReceptionResource
from simple_history.admin import SimpleHistoryAdmin
from rangefilter.filters import DateRangeFilter
# Register your models here.




class ReceptionAdmin(SimpleHistoryAdmin,ImportExportModelAdmin):
    search_fields = 'reference_reception',
    resource_class = ReceptionResource
    list_filter =   ('id',
                    'reference_reception',
                    'compte_reception',
                    'magasin',
                    'category_reception',
                    'nom_fournisseur',
                    ('date_created_reception',DateRangeFilter),
                    ('date_updated_reception',DateRangeFilter),
                    'statut_reception' )
    list_display = ('id',
                    'reference_reception',
                    'compte_reception',
                    'magasin',
                    'category_reception',
                    'nom_fournisseur',
                    'date_created_reception',
                    'date_updated_reception',
                    'date_cloture_reception',
                    'statut_reception',
                    'nbr_palette',
                    'total_quantiter',
                    'total_quantiter_recue', )

class ListProductAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):


    # 2. Méthode générique pour les autres ForeignKey
    def get_relation_display(self, field_name):
        def display(obj):
            related = getattr(obj, field_name)
            return str(related) if related else "-"
        display.short_description = field_name.replace('_', ' ').title()
        display.admin_order_field = field_name
        return display

    # 3. Construction de la liste des champs à afficher
    def get_list_fields(self):
        fields = []
        for field in ListProduct._meta.fields:
            fields.append(field.name)
        # Ajouter le champ 'tracabilite' depuis l'article lié
        fields.append('tracabilite_article')
        return fields

    def tracabilite_article(self, obj):
        # Récupère la tracabilité depuis l'article lié
        if obj.reference_article and hasattr(obj.reference_article, 'tracabilite'):
            return obj.reference_article.tracabilite
        return "-"
    tracabilite_article.short_description = "Tracabilité Article"

    # 4. Configuration admin
    list_display = property(get_list_fields)
    search_fields = ['reference_article__reference_article', 'n_lot']
    list_select_related = ['reference_article']
    resource_class = ArticleList
    list_per_page = 50

    # Filtre personnalisé pour la tracabilité de l'article lié
    class TracabiliteArticleFilter(SimpleListFilter):
        title = 'Tracabilité Article'
        parameter_name = 'reference_article__tracabilite'

        def lookups(self, request, model_admin):
            from master.models import Article
            return Article.TRACABILITE_CHOICES

        def queryset(self, request, queryset):
            value = self.value()
            if value:
                return queryset.filter(reference_article__tracabilite=value)
            return queryset

    # Champs filtrables valides + filtre personnalisé
    list_filter = (
        'reference_reception_index',
        'reference_article',
        'n_lot',
        'dlc_article',
        'statut_product',
        TracabiliteArticleFilter,
    )


admin.site.register(Reception,ReceptionAdmin)
admin.site.register(ListProduct, ListProductAdmin)

