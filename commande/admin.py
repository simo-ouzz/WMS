from re import A
from django.contrib import admin
from django.forms import ModelChoiceField
from import_export.admin import ImportExportModelAdmin
from .models import ListCommande, Commande, Preparation
from .ressources import ArticleList,PreparationResource,CommandeResource
from simple_history.admin import SimpleHistoryAdmin
from rangefilter.filters import DateRangeFilter
from import_export.admin import ExportMixin

# Register your models here.




class CommandeAdmin(SimpleHistoryAdmin,ImportExportModelAdmin):
    search_fields = ['n_commande']
    resource_class = CommandeResource
    list_filter = ('client',
                   'compte_commande',
                   'magasin',
                   'sous_client',
                   'condition',
                   'date_prevu_commande',
                   'desinataire',
                   ('date_created_commande',DateRangeFilter),
                   ('date_livraison',DateRangeFilter),
                   'date_updated_commande',
                   'nom_transporteur',
                   'statut_commande')
    
    list_display = ('id','n_commande','client','sous_client','compte_commande','magasin','condition','date_prevu_commande','quantite','quantite_preparer','desinataire','nom_transporteur','date_created_commande','date_updated_commande','date_livraison','statut_commande','consomable1','consomable2','consomable3','consomable4','consomable5')
     

class ListCommandeAdmin(SimpleHistoryAdmin,ImportExportModelAdmin):
    search_fields = ['reference_article__reference_article', 'reference_commande__n_commande']
    list_filter = ('reference_article__reference_article', 'reference_article__designation_article', 'quantite_prevue','quantite_preparer','statut_article','reference_commande','reference_commande__n_commande','reference_commande__compte_commande', ('date_created_article',DateRangeFilter), ('date_updated_article',DateRangeFilter), ('date_status_expedier',DateRangeFilter), ('date_status_preparer',DateRangeFilter))
    resource_class = ArticleList
    list_display = ('id','reference_commande','reference_article','designation','nlot','dlc','quantite_prevue','quantite_preparer','preparateur','statut_article','date_created_article','date_updated_article','date_status_expedier','date_status_preparer')
    
    def designation(self, obj):
        return obj.reference_article.designation_article
    designation.short_description = 'Designation'

class PreparationAdmin(SimpleHistoryAdmin,ImportExportModelAdmin):
    search_fields = 'reference_detail_commande__reference_article__reference_article',
    list_filter = ('reference_detail_commande__reference_article__reference_article', 'quantite_prevue','quantite_preparer','statut_preparation','reference_emplacement','reference_detail_commande__reference_commande','reference_detail_commande__reference_commande__statut_commande',('date_created_article',DateRangeFilter),('date_updated_article',DateRangeFilter))
    resource_class = PreparationResource
    list_display = ('id','get_ref','reference_commande','get_statut','get_client','get_destination','get_commande','reference_detail_commande','quantite_prevue','quantite_preparer','statut_preparation','reference_emplacement','date_created_article','date_updated_article')
    
    def get_ref(self, obj):
        try:
            return obj.reference_detail_commande.reference_article
        except : return None
    get_ref.short_description = 'Referance article'
    def get_commande(self, obj):
        try :
            return obj.reference_commande.n_commande
        except : return None
    get_commande.short_description = 'Numero Commande'
    def get_client(self, obj):
        try :
            return obj.reference_detail_commande.reference_commande.client.reference_fournisseur
        except : return None
    get_client.short_description = 'Client'
    def get_destination(self, obj):
        try :
            return obj.reference_detail_commande.reference_commande.sous_client
        except: return None
    get_destination.short_description = 'Destination'
    def get_statut(self, obj):
        try:
            return obj.reference_detail_commande.reference_commande.statut_commande
        except : return None
    get_statut.short_description = 'Statut Commande'


     


admin.site.register(Commande,CommandeAdmin)
admin.site.register(ListCommande,ListCommandeAdmin)
admin.site.register(Preparation,PreparationAdmin)