from django.contrib import admin
from .models import Rangement
from simple_history.admin import SimpleHistoryAdmin
from .ressources import RangementResource
from import_export.admin import ImportExportModelAdmin



# Register your models here.
class RangementAdmin(SimpleHistoryAdmin,ImportExportModelAdmin):
    search_fields = 'reference_article__reference_article',
    resource_class = RangementResource
    list_filter = (
        'reference_article__reference_article',
        'reference_article__famille_article__compte__name_compte',
        'statut_rangement',
        'source_rangement',
    )

    def get_list_display(self, request):
        # Afficher tous les champs concrets du modèle + le statut de réception calculé
        fields = [
            f.name for f in Rangement._meta.get_fields()
            if getattr(f, 'concrete', False) and not getattr(f, 'many_to_many', False) and not getattr(f, 'one_to_many', False)
        ]
        # Ajoute la colonne calculée à la fin
        return fields + ['get_statut']

    def get_statut(self, obj):
        if obj.reference_article is not None:
            try:
                return obj.reference_reception.statut_reception
            except Exception:
                return None
        return None
    get_statut.short_description = 'Statut Reception'
    

admin.site.register(Rangement,RangementAdmin)