from django.contrib import admin
from .models import (
    ReceptionMobile,
    ReceptionPdaMobile,
    CommandeMobile,
    Detail_commandeMobile,
    TransfertMobile
)


@admin.register(ReceptionMobile)
class ReceptionMobileAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'reference_reception',
        'reference_reception_2',
        'compte_reception',
        'nom_fournisseur',
        'statut_reception_pda',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    list_filter = ['statut_reception_pda', 'date_statut_en_attente', 'date_statut_en_cours', 'date_statut_cloturer']
    search_fields = ['reference_reception', 'reference_reception_2', 'nom_fournisseur', 'compte_reception']
    readonly_fields = [
        'statut_reception_pda',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    fieldsets = (
        ('Informations de base', {
            'fields': ('reference_reception', 'reference_reception_2', 'compte_reception', 'nom_fournisseur')
        }),
        ('Statut', {
            'fields': (
                'statut_reception_pda',
                'date_statut_en_attente',
                'date_statut_en_cours',
                'date_statut_cloturer',
            )
        }),
    )


@admin.register(ReceptionPdaMobile)
class ReceptionPdaMobileAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'reception',
        'reference_article',
        'reference_emplacement',
        'suggeree_reference_emplacement',
        'quantite_ranger',
        'statut_rangement_pda',
        'n_lot',
        'lpn',
        'user_pda',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_ranger',
        'date_statut_cloturer',
        'date_created_reception_pda',
        'date_updated_reception_pda',
    ]
    list_filter = [
        'statut_rangement_pda',
        'reception',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_ranger',
        'user_pda',
    ]
    search_fields = [
        'reception__reference_reception',
        'reference_article__reference_article',
        'reference_emplacement__reference_emplacement',
        'n_lot',
        'lpn',
        'user_pda__username',
    ]
    readonly_fields = [
        'date_created_reception_pda',
        'date_updated_reception_pda',
        'statut_rangement_pda',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_ranger',
        'date_statut_cloturer',
    ]
    fieldsets = (
        ('Réception', {
            'fields': ('reception',)
        }),
        ('Article', {
            'fields': ('reference_article', 'quantite_ranger', 'n_lot', 'lpn')
        }),
        ('Emplacements', {
            'fields': ('reference_emplacement', 'suggeree_reference_emplacement')
        }),
        ('Statut', {
            'fields': (
                'statut_rangement_pda',
                'date_statut_en_attente',
                'date_statut_en_cours',
                'date_statut_ranger',
                'date_statut_cloturer',
            )
        }),
        ('Utilisateur PDA', {
            'fields': ('user_pda',)
        }),
        ('Dates système', {
            'fields': ('date_created_reception_pda', 'date_updated_reception_pda')
        }),
    )
    raw_id_fields = ['reception', 'reference_article', 'reference_emplacement', 'suggeree_reference_emplacement', 'user_pda']


@admin.register(CommandeMobile)
class CommandeMobileAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'reference_commande',
        'client',
        'statut_commande',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
        'date_created_commande',
        'date_updated_commande',
    ]
    list_filter = [
        'statut_commande',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    search_fields = ['reference_commande', 'client']
    readonly_fields = [
        'date_created_commande',
        'date_updated_commande',
        'statut_commande',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    fieldsets = (
        ('Informations de base', {
            'fields': ('reference_commande', 'client')
        }),
        ('Statut', {
            'fields': (
                'statut_commande',
                'date_statut_en_attente',
                'date_statut_en_cours',
                'date_statut_cloturer',
            )
        }),
        ('Dates système', {
            'fields': ('date_created_commande', 'date_updated_commande')
        }),
    )


@admin.register(Detail_commandeMobile)
class DetailCommandeMobileAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'commande',
        'preparation',
        'reference_article',
        'reference_emplacement',
        'quantite_a_preparer',
        'quantite_preparer',
        'n_lot',
        'statut_detail_commande',
        'user_pda',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_preparer',
        'date_statut_cloturer',
        'date_created_detail_commande',
        'date_updated_detail_commande',
    ]
    list_filter = [
        'statut_detail_commande',
        'commande',
        'preparation',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_preparer',
        'date_statut_cloturer',
        'user_pda',
    ]
    search_fields = [
        'commande__reference_commande',
        'preparation__id',
        'reference_article__reference_article',
        'reference_emplacement__reference_emplacement',
        'n_lot',
        'user_pda__username',
    ]
    readonly_fields = [
        'date_created_detail_commande',
        'date_updated_detail_commande',
        'statut_detail_commande',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_preparer',
        'date_statut_cloturer',
    ]
    fieldsets = (
        ('Commande', {
            'fields': ('commande',)
        }),
        ('Préparation', {
            'fields': ('preparation',)
        }),
        ('Article', {
            'fields': ('reference_article', 'quantite_a_preparer', 'quantite_preparer', 'n_lot')
        }),
        ('Emplacement', {
            'fields': ('reference_emplacement',)
        }),
        ('Statut', {
            'fields': (
                'statut_detail_commande',
                'date_statut_en_attente',
                'date_statut_en_cours',
                'date_statut_preparer',
                'date_statut_cloturer',
            )
        }),
        ('Utilisateur PDA', {
            'fields': ('user_pda',)
        }),
        ('Dates système', {
            'fields': ('date_created_detail_commande', 'date_updated_detail_commande')
        }),
    )
    raw_id_fields = ['commande', 'preparation', 'reference_article', 'reference_emplacement', 'user_pda']


@admin.register(TransfertMobile)
class TransfertMobileAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'reference_article',
        'ancien_reference_emplacement',
        'nouveau_reference_emplacement',
        'ancien_stock_id',
        'nouveaux_stock_id',
        'quantite_transferer',
        'statut_transfert',
        'date_debut_transfert',
        'date_fin_transfert',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    list_filter = [
        'statut_transfert',
        'date_debut_transfert',
        'date_fin_transfert',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    search_fields = [
        'reference_article__reference_article',
        'ancien_reference_emplacement__reference_emplacement',
        'nouveau_reference_emplacement__reference_emplacement',
    ]
    readonly_fields = [
        'statut_transfert',
        'date_debut_transfert',
        'date_fin_transfert',
        'date_statut_en_attente',
        'date_statut_en_cours',
        'date_statut_cloturer',
    ]
    fieldsets = (
        ('Article', {
            'fields': ('reference_article', 'quantite_transferer')
        }),
        ('Emplacements', {
            'fields': ('ancien_reference_emplacement', 'nouveau_reference_emplacement')
        }),
        ('Stocks', {
            'fields': ('ancien_stock_id', 'nouveaux_stock_id')
        }),
        ('Statut', {
            'fields': (
                'statut_transfert',
                'date_debut_transfert',
                'date_fin_transfert',
                'date_statut_en_attente',
                'date_statut_en_cours',
                'date_statut_cloturer',
            )
        }),
    )
    raw_id_fields = [
        'reference_article',
        'ancien_reference_emplacement',
        'nouveau_reference_emplacement',
        'ancien_stock_id',
        'nouveaux_stock_id',
    ]
