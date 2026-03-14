from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import (
    ConsoliderIndex,
    ConsoliderDetails,
    ConsoliderList,
    DispatchList,
    DispatchListDetail,
)

@admin.register(ConsoliderIndex)
class ConsoliderIndexAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'nbr', 'statut_consolider', 'date_created_consolider', 'date_updated_consolider')
    readonly_fields = [field.name for field in ConsoliderIndex._meta.fields]
    list_filter = ('statut_consolider', 'date_created_consolider')
    search_fields = ('id', 'nbr')
    def has_add_permission(self, request):
        return False  # Désactive l'ajout


@admin.register(ConsoliderDetails)
class ConsoliderDetailsAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'consolider_id', 'reference_commande_consolider', 'statut_ptl', 'date_created_consolider_detail', 'date_updated_consolider_detail')
    readonly_fields = [field.name for field in ConsoliderDetails._meta.fields]
    list_filter = ('statut_ptl', 'date_created_consolider_detail')
    search_fields = ('id', 'consolider_id__id', 'reference_commande_consolider__id')
    def has_add_permission(self, request):
        return False  # Désactive l'ajout


@admin.register(ConsoliderList)
class ConsoliderListAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'consolider_id', 'reference_article', 'emplacement', 'quantiter', 'date_created_consolider_list', 'date_updated_consolider_list')
    readonly_fields = [field.name for field in ConsoliderList._meta.fields]
    list_filter = ('date_created_consolider_list',)
    search_fields = ('id', 'consolider_id__id', 'reference_article__id')
    def has_add_permission(self, request):
        return False  # Désactive l'ajout


@admin.register(DispatchList)
class DispatchListAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'consolider_id', 'reference_article', 'quantiter', 'statut_dispatch', 'date_created_dispatch_list', 'date_updated_dispatch_list')
    readonly_fields = [field.name for field in DispatchList._meta.fields]
    list_filter = ('statut_dispatch', 'date_created_dispatch_list')
    search_fields = ('id', 'consolider_id__id', 'reference_article__id')
    def has_add_permission(self, request):
        return False  # Désactive l'ajout


@admin.register(DispatchListDetail)
class DispatchListDetailAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'consolider_id', 'commande_id', 'dispatch_list','preparation_id', 'reference_article', 'quantiter', 'quantiter_preparer', 'statut_dispatch_detail', 'date_dispatch','date_updated_dispatch_list_detail')
    readonly_fields = [field.name for field in DispatchListDetail._meta.fields]
    list_filter = ('statut_dispatch_detail', 'commande_id','consolider_id')
    search_fields = ('id', 'consolider_id__id', 'commande_id__id', 'reference_article__id')
    def has_add_permission(self, request):
        return False  # Désactive l'ajout
