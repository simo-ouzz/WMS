from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .ressources import ArticleResource, EmplacementResource,StockResource,FournisseurResource
from .models import Zone,ZoneType,Preparateur, Stock, Article, Emplacement, Compte, Famille, Fournisseur, Magasin, Transporteur, Origine, Parametrage, MouvementStock, Type_location, LpnPool, LpnAudit, LpnLotImpression

from simple_history.admin import SimpleHistoryAdmin

from django.urls import reverse
from django.http import HttpResponseRedirect, HttpResponse
from django.shortcuts import render
from django.contrib import messages
from django.utils import timezone
from datetime import datetime, timedelta
from master.utils_lpn import generate_batch_lpn_pool
import csv

from rangefilter.filters import DateRangeFilter
from django import forms
from django.utils.html import format_html

class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Section 1: Identification
        self.fields['reference_article'].label = '🆔 Référence'
        self.fields['designation_article'].label = '📝 Désignation'
        self.fields['famille_article'].label = '🏷️ Famille'
        self.fields['rotation_type'].label = '🔄 Rotation'

        # Section 2: Codes-barres
        self.fields['cod_bar1'].label = '📦 Code-barre Principal'
        self.fields['cod_bar2'].label = '🏷️ Code-barre Secondaire'

        # Section 3: Unités et mesures
        self.fields['unite_mesure'].label = '🪙 Unité'
        self.fields['unit_weight'].label = '⚖️ Poids'
        self.fields['unit_volume'].label = '🧪 Volume'

        # Section 4: Emplacement et statut
        self.fields['emplacement_preferer'].label = '📍 Emplacement préféré'
        self.fields['statut_article'].label = '🔓 Statut'

        # Section 5: Traçabilité et lots
        self.fields['tracabilite'].label = '🔎 Traçabilité'
        self.fields['n_serie'].label = '🔢 Numéro de série requis'
        self.fields['controle_lot_par_prevu'].label = '📦 Contrôle lot'
        self.fields['duree_vie_jours'].label = '⏳ Durée de vie'
        self.fields['dlc_type'].label = '🏷️ Type DLC'

        # Section 6: Stockage et environnement
        self.fields['storage_type'].label = '🗄️ Type'
        self.fields['storage_area'].label = '🗺️ Zone'
        self.fields['temperature_controlled'].label = '🌡️ Température contrôlée'
        self.fields['min_temperature'].label = '❄️ Min Temp.'
        self.fields['max_temperature'].label = '🔥 Max Temp.'
        self.fields['humidity_controlled'].label = '💧 Humidité contrôlée'
        self.fields['min_humidity'].label = '💦⇩ Min Hum.'
        self.fields['max_humidity'].label = '💦⇧ Max Hum.'
        self.fields['hazardous'].label = '☠️ Dangereux'
        self.fields['danger_class'].label = '⚠️ Classe de danger'

        # Section 7: Méthodes de mouvement
        self.fields['picking_sequence'].label = '🔢 Séquence Picking'
        self.fields['putaway_sequence'].label = '🔃 Séquence Rangement'
        self.fields['picking_method'].label = '➡️ Méthode Picking'
        self.fields['putaway_method'].label = '⬅️ Méthode Rangement'
        self.fields['auto_replenishment'].label = '🔁 Réappro automatique'
        self.fields['replenishment_level'].label = '📉 Seuil réappro'

        # Section 8: Gestion des stocks
        self.fields['min_stock'].label = '📉 Min'
        self.fields['max_stock'].label = '📈 Max'
        self.fields['safety_stock'].label = '🛡️ Sécurité'
        self.fields['lead_time_days'].label = '⏱️ Leadtime'
        self.fields['standard_lot_size'].label = '📏 Lot Std'
        self.fields['lot_multiple'].label = '🔢 Multiple'

        # Section 9: Informations fournisseur
        self.fields['main_supplier'].label = '🏢 Fournisseur'
        self.fields['supplier_product_code'].label = '🆔 Code produit'
        self.fields['unit_price'].label = '💶 Prix'
        self.fields['currency'].label = '💱 Devise'
        self.fields['hs_code'].label = '🛃 Code HS'
        self.fields['country_of_origin'].label = '🌍 Pays origine'

        # Section 10: Stocks par niveau
        self.fields['unit_stock'].label = '🧊 Unité'
        self.fields['package_stock'].label = '📦 Pack'
        self.fields['carton_stock'].label = '🗳️ Carton'
        self.fields['pallet_stock'].label = '🧱 Palette'
        self.fields['unit_stock_weight'].label = '⚖️ Poids unité'
        self.fields['package_stock_weight'].label = '⚖️ Poids pack'
        self.fields['carton_stock_weight'].label = '⚖️ Poids carton'
        self.fields['pallet_stock_weight'].label = '⚖️ Poids palette'
        self.fields['unit_stock_volume'].label = '🧪 Volume unité'
        self.fields['package_stock_volume'].label = '🧪 Volume pack'
        self.fields['carton_stock_volume'].label = '🧪 Volume carton'
        self.fields['pallet_stock_volume'].label = '🧪 Volume palette'
        self.fields['unit_stock_barcode'].label = '🏷️ Code-barre unité'
        self.fields['package_stock_barcode'].label = '🏷️ Code-barre pack'
        self.fields['carton_stock_barcode'].label = '🏷️ Code-barre carton'
        self.fields['pallet_stock_barcode'].label = '🏷️ Code-barre palette'

        # Section 11: Informations sécurité
        self.fields['safety_information'].label = '🛡️ Consignes & Sécurité'




# ---------------------------
# Admin complet
# ---------------------------
@admin.register(Article)
class ArticleAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):
    form = ArticleAdminForm
    resource_class = ArticleResource

    list_display = [
        'reference_article', 'code_interne', 'code_externe', 'designation_article', 'famille_article',
        'rotation_type', 'cod_bar1', 'cod_bar2', 'unite_mesure', 'unit_weight', 'unit_volume', 'volume', 'poids',
        'emplacement_preferer', 'statut_article', 'tracabilite', 'n_serie', 'controle_lot_par_prevu', 'duree_vie_jours',
        'dlc_type', 'storage_type', 'storage_area', 'temperature_controlled', 'min_temperature', 'max_temperature',
        'humidity_controlled', 'min_humidity', 'max_humidity', 'hazardous', 'danger_class', 'picking_sequence',
        'putaway_sequence', 'picking_method', 'putaway_method', 'auto_replenishment', 'replenishment_level',
        'min_stock', 'max_stock', 'safety_stock', 'lead_time_days', 'standard_lot_size', 'lot_multiple',
        'main_supplier', 'supplier_product_code', 'unit_price', 'currency', 'hs_code', 'country_of_origin',
        'unit_stock', 'package_stock', 'carton_stock', 'pallet_stock', 'unit_stock_weight', 'package_stock_weight',
        'carton_stock_weight', 'pallet_stock_weight', 'unit_stock_volume', 'package_stock_volume',
        'carton_stock_volume', 'pallet_stock_volume', 'unit_stock_barcode', 'package_stock_barcode',
        'carton_stock_barcode', 'pallet_stock_barcode', 'safety_information', 'date_created_article', 'date_updated_article'
    ]

    list_filter = (
        'reference_article', 'cod_bar1', 'famille_article', 'statut_article', 'rotation_type', 'tracabilite', 'n_serie', 'controle_lot_par_prevu', 'dlc_type',
        'unite_mesure', 'storage_type', 'storage_area', 'temperature_controlled', 'humidity_controlled',
        'hazardous', 'danger_class', 'picking_method', 'putaway_method', 'auto_replenishment', 'currency',
        'country_of_origin', 'main_supplier', 'emplacement_preferer',
        ('date_created_article', DateRangeFilter),
        ('date_updated_article', DateRangeFilter)
    )

    search_fields = (
        'reference_article', 'code_interne', 'code_externe', 'designation_article', 'famille_article__nom_famille',
        'cod_bar1', 'cod_bar2', 'main_supplier', 'supplier_product_code', 'hs_code', 'safety_information',
        'unit_stock_barcode', 'package_stock_barcode', 'carton_stock_barcode', 'pallet_stock_barcode'
    )

    readonly_fields = ('date_created_article', 'date_updated_article')
    list_per_page = 100
    list_select_related = ('famille_article', 'emplacement_preferer')
    list_display_links = ('reference_article', 'designation_article')
    ordering = ('-date_created_article', 'reference_article')
    list_editable = ()

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('famille_article', 'emplacement_preferer')

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if obj:
            readonly.extend(['code_interne', 'code_externe', 'volume', 'poids'])
        return readonly

    fieldsets = (
        ('🔍 Identification', {'fields': ('reference_article', 'designation_article', 'famille_article', 'rotation_type'), 'classes': ('wide',)}),
        ('🏷️ Codes-barres', {'fields': ('cod_bar1', 'cod_bar2'), 'classes': ('wide',)}),
        ('📏 Unités et Mesures', {'fields': ('unite_mesure', 'unit_weight', 'unit_volume'), 'classes': ('wide',)}),
        ('📍 Emplacement et Statut', {'fields': ('emplacement_preferer', 'statut_article'), 'classes': ('wide',)}),
        ('🔬 Traçabilité et Lots', {'fields': ('tracabilite', 'n_serie', 'controle_lot_par_prevu', 'duree_vie_jours', 'dlc_type'), 'classes': ('wide',)}),
        ('🏭 Stockage et Environnement', {'fields': ('storage_type', 'storage_area', 'temperature_controlled', 'min_temperature', 'max_temperature', 'humidity_controlled', 'min_humidity', 'max_humidity', 'hazardous', 'danger_class'), 'classes': ('wide',)}),
        ('🚚 Méthodes de Mouvement', {'fields': ('picking_sequence', 'putaway_sequence', 'picking_method', 'putaway_method', 'auto_replenishment', 'replenishment_level'), 'classes': ('wide',)}),
        ('📦 Gestion des Stocks', {'fields': ('min_stock', 'max_stock', 'safety_stock', 'lead_time_days', 'standard_lot_size', 'lot_multiple'), 'classes': ('wide',)}),
        ('🏢 Informations Fournisseur', {'fields': ('main_supplier', 'supplier_product_code', 'unit_price', 'currency', 'hs_code', 'country_of_origin'), 'classes': ('wide',)}),
        ('📊 Stocks par Niveau', {'fields': ('unit_stock', 'package_stock', 'carton_stock', 'pallet_stock', 'unit_stock_weight', 'package_stock_weight', 'carton_stock_weight', 'pallet_stock_weight', 'unit_stock_volume', 'package_stock_volume', 'carton_stock_volume', 'pallet_stock_volume', 'unit_stock_barcode', 'package_stock_barcode', 'carton_stock_barcode', 'pallet_stock_barcode'), 'classes': ('wide',)}),
        ('⚠️ Informations Sécurité', {'fields': ('safety_information',), 'classes': ('wide',)}),
        ('📅 Dates', {'fields': ('date_created_article', 'date_updated_article'), 'classes': ('wide', 'collapse')}),
    )

class StockAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):

    search_fields = 'reference_article__reference_article',
    list_filter = (
        'reference_article__reference_article', 
        'reference_article__famille_article__compte__name_compte',
        ('date_created_article', DateRangeFilter),
        ('date_updated_article', DateRangeFilter)
    )
    resource_class = StockResource
    list_display = [
        'id',
        'reference_article',
        'n_lot',
        'dlc',
        'date_created_article',
        'date_updated_article',
        'quantiter_dispo',
        'quantite_reserver',
        'reference_emplacement',
        'get_compte',
        'get_designation'
    ]
    history_list_display = [
        'reference_article',
        'n_lot',
        'dlc',
        'lpn',
        'quantiter_dispo',
        'quantite_reserver',
        'reference_emplacement',
        'observation'
    ]

    def get_compte(self, obj):
        if obj.reference_article is not None:
            return obj.reference_article.famille_article.compte.name_compte
        else:
            return None
    get_compte.short_description = 'Compte'

    def get_designation(self, obj):
        if obj.reference_article is not None:
            return obj.reference_article.famille_article.nom_famille
        else:
            return None
    get_designation.short_description = 'Famille'
    
class ZoneTypeAdmin(SimpleHistoryAdmin, admin.ModelAdmin):
    list_display = ('type_code', 'type_name', 'description', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at', 'updated_at')
    search_fields = ('type_code', 'type_name')

class ZoneAdmin(SimpleHistoryAdmin, admin.ModelAdmin):
    list_display = ('zone_code', 'zone_name', 'warehouse', 'zone_type', 'description', 'zone_status', 'created_at', 'updated_at')
    list_filter = ('zone_status', 'warehouse', 'zone_type', 'created_at', 'updated_at')
    search_fields = ('zone_code', 'zone_name', 'warehouse__nom_magasin', 'zone_type__type_code', 'zone_type__type_name')

admin.site.register(ZoneType, ZoneTypeAdmin)
admin.site.register(Zone, ZoneAdmin)

class Type_locationAdmin(SimpleHistoryAdmin, admin.ModelAdmin):
    list_display = ('code', 'name', 'description', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'created_at', 'updated_at')
    search_fields = ('code', 'name')

admin.site.register(Type_location, Type_locationAdmin)
class EmplacementAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):
    search_fields = (
        'reference_emplacement', 'code_emplacement', 'magasin_emplacement__nom_magasin', 'zone__zone_name'
    )
    resource_class = EmplacementResource
    list_display = (
        'reference_emplacement', 
        'code_emplacement', 
        'magasin_emplacement_link', 
        'zone_link',
        'type_location_link', 
        'statut_emplacement',
        'capacity',
        'date_created_emplacement',
        'date_updated_emplacement',
    )
    list_filter = (
        'magasin_emplacement', 
        'zone', 
        'type_location', 
        'statut_emplacement', 
        'date_created_emplacement',
        'date_updated_emplacement',
    )

    def magasin_emplacement_link(self, obj):
        if obj.magasin_emplacement:
            url = reverse("admin:master_magasin_change", args=[obj.magasin_emplacement.pk])
            return format_html('<a href="{}">{}</a>', url, obj.magasin_emplacement)
        return "-"
    magasin_emplacement_link.short_description = 'Magasin'

    def zone_link(self, obj):
        if obj.zone:
            url = reverse("admin:master_zone_change", args=[obj.zone.pk])
            return format_html('<a href="{}">{}</a>', url, obj.zone)
        return "-"
    zone_link.short_description = 'Zone'

    def type_location_link(self, obj):
        if obj.type_location:
            url = reverse("admin:master_type_location_change", args=[obj.type_location.pk])
            return format_html('<a href="{}">{}</a>', url, obj.type_location)
        return "-"
    type_location_link.short_description = 'Type d\'emplacement'

class FournisseurAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):
    search_fields = (
        'nom_fournisseur',
        'reference_fournisseur',
        'type_fournisseur',
        'statut_fournisseur',
        'compte_fournisseur__nom_compte',
        'adresse',
        'ville',
        'pays',
        'code_postal',
        'telephone',
        'email',
        'contact_principal',
        'numero_identification_fiscale',
        'note',
    )
    resource_class = FournisseurResource
    list_display = [f.name for f in Fournisseur._meta.fields]
    list_filter = (
        'type_fournisseur',
        'statut_fournisseur',
        'compte_fournisseur',
        'est_fournisseur_logistique',
        'est_fournisseur_matiere',
        'est_fournisseur_service',
        'pays',
        'ville',
        'date_created_fournisseur',
        'date_updated_fournisseur',
    )

@admin.register(Parametrage)
class ParametrageAdmin(admin.ModelAdmin):
    readonly_fields = ('description',)

    def description(self, obj):
        return (
            
            "Modifiez ici les paramètres principaux du système. Les changements s'appliquent à toute l'application."
        )
    description.allow_tags = True
    description.short_description = " "

    def has_add_permission(self, request):
        return not Parametrage.objects.exists()

    def changelist_view(self, request, extra_context=None):
        obj = Parametrage.get_solo()
        return HttpResponseRedirect(
            reverse('admin:master_parametrage_change', args=[obj.pk])
        )
 

class MouvementStockAdmin(admin.ModelAdmin):
    # Afficher tous les champs du modèle
    list_display = [f.name for f in MouvementStock._meta.fields]
    list_filter = (
        'type_mouvement',
        'famille_article',
        'tracabilite',
        'n_lot',
        'dlc',
        'emplacement_code',
        ('date', DateRangeFilter),
    )
    search_fields = (
        'reference_article',
        'designation_article',
        'famille_article',
        'n_lot',
        'emplacement_code',
    )
    date_hierarchy = 'date'

admin.site.register(MouvementStock, MouvementStockAdmin)

# Register your models here.

admin.site.register(Compte,SimpleHistoryAdmin)


admin.site.register(Emplacement,EmplacementAdmin)
admin.site.register(Fournisseur,FournisseurAdmin)
#admin.site.register(LieuReception)
admin.site.register(Magasin,SimpleHistoryAdmin)
admin.site.register(Famille,SimpleHistoryAdmin)
#admin.site.register(Unite)
admin.site.register(Transporteur,SimpleHistoryAdmin)
admin.site.register(Origine,SimpleHistoryAdmin)
admin.site.register(Stock,StockAdmin)
admin.site.register(Preparateur,SimpleHistoryAdmin)

class GenererLpnForm(forms.Form):
    """Formulaire pour générer un lot de LPN pré-impression"""
    nombre = forms.IntegerField(
        label="Nombre de LPN à générer",
        min_value=1,
        max_value=1000,
        initial=100,
        help_text="Entre 1 et 1000 LPN"
    )
    prefix = forms.CharField(
        label="Préfixe",
        max_length=10,
        required=False,
        initial="LPNP",
        widget=forms.TextInput(attrs={'value': 'LPNP', 'readonly': 'readonly'}),
        help_text="Préfixe figé pour la pré-impression (LPNP)"
    )
    type_unite_logistique = forms.ChoiceField(
        label="Type d'unité logistique",
        choices=LpnPool.UNITE_LOGISTIQUE,
        required=False,
        help_text="Optionnel"
    )
    duree_validite_jours = forms.IntegerField(
        label="Durée de validité (jours)",
        min_value=1,
        max_value=365,
        initial=30,
        help_text="Nombre de jours avant expiration si non utilisé"
    )
    
    def __init__(self, *args, **kwargs):
        """Initialise le formulaire et masque le champ type_unite_logistique si nécessaire"""
        super().__init__(*args, **kwargs)
        try:
            from master.models import Parametrage
            param = Parametrage.get_solo()
            afficher_type = getattr(param, 'afficher_type_unite_logistique', False)
            if not afficher_type:
                # Masquer le champ si le paramètre est False
                self.fields['type_unite_logistique'].widget = forms.HiddenInput()
        except Exception:
            # En cas d'erreur, masquer par défaut
            self.fields['type_unite_logistique'].widget = forms.HiddenInput()

class LpnPoolAdmin(SimpleHistoryAdmin):
    list_display = ['code', 'statut', 'statut_impression', 'source', 'type_unite_logistique', 'lot_impression', 'date_generation', 'date_expiration']
    list_filter = ['statut', 'statut_impression', 'source', 'type_unite_logistique', 'format_etiquette', 'date_generation']
    search_fields = ['code', 'lot_impression']
    readonly_fields = ['date_generation', 'date_affectation', 'date_consommation', 'date_impression']
    
    actions = ['generer_lot_lpn_action']
    
    @admin.action(description='📦 Générer un lot de LPN pour pré-impression')
    def generer_lot_lpn_action(self, request, queryset):
        """Action admin pour générer un lot de LPN"""
        if 'apply' in request.POST:
            form = GenererLpnForm(request.POST)
            if form.is_valid():
                nb = form.cleaned_data['nombre']
                prefix = 'LPNP'  # Préfixe figé pour la pré-impression
                type_ul = form.cleaned_data['type_unite_logistique'] or None
                duree_validite = form.cleaned_data['duree_validite_jours']
                
                try:
                    # Génération atomique pour le pool (utilise generate_batch_lpn_pool qui vérifie LpnPool)
                    codes = generate_batch_lpn_pool(nb=nb, prefix=prefix)
                    
                    # Calcul de la date d'expiration
                    date_expiration = timezone.now() + timedelta(days=duree_validite)
                    
                    # Créer un lot d'impression automatiquement
                    # Format attendu : LOT-YY-000001 (YY : 2 chiffres année, numérotation auto sur 6 chiffres)
                    from django.db.models import Max

                    year_suffix = timezone.now().strftime('%y')
                    last_lot = LpnLotImpression.objects.filter(code_lot__startswith=f"LOT-{year_suffix}-").aggregate(Max('code_lot'))
                    # Extrait max séquence déjà utilisé pour l'année courante
                    last_code_lot = last_lot.get('code_lot__max')
                    if last_code_lot:
                        try:
                            last_number = int(last_code_lot.split('-')[-1])
                        except Exception:
                            last_number = 0
                    else:
                        last_number = 0
                    code_lot = f"LOT-{year_suffix}-{str(last_number+1).zfill(6)}"
                    lot_impression = LpnLotImpression.objects.create(
                        code_lot=code_lot,
                        createur=request.user,
                        format_etiquette='ZPL',  # Par défaut pour pré-impression
                        nombre_lpn=nb,
                        statut='EN_ATTENTE'
                    )
                    
                    # Création des LpnPool avec association au lot
                    lpn_created = []
                    for code in codes:
                        lpn = LpnPool.objects.create(
                            code=code,
                            statut='DISPONIBLE',
                            source='PRE_IMPRESSION',
                            type_unite_logistique=type_ul,
                            duree_validite_jours=duree_validite,
                            date_expiration=date_expiration,
                            lot_impression=code_lot  # Associer au lot d'impression
                        )
                        lpn_created.append(lpn)
                    
                    # Mettre à jour le nombre réel de LPN créés dans le lot
                    lot_impression.nombre_lpn = len(lpn_created)
                    lot_impression.save()
                    
                    # Préparer les détails (LPN de départ et de fin)
                    lpn_debut = codes[0] if codes else ''
                    lpn_fin = codes[-1] if codes else ''
                    
                    # Export CSV
                    response = HttpResponse(content_type='text/csv; charset=utf-8')
                    filename = f"lpn_preimpression_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    response['Content-Disposition'] = f'attachment; filename="{filename}"'
                    writer = csv.writer(response)
                    writer.writerow(['Code LPN', 'Lot Impression', 'Statut', 'Type UL', 'Date Génération', 'Date Expiration'])
                    for lpn in lpn_created:
                        writer.writerow([
                            lpn.code,
                            lpn.lot_impression or '',
                            lpn.statut,
                            lpn.type_unite_logistique or '',
                            lpn.date_generation.strftime('%Y-%m-%d %H:%M:%S'),
                            lpn.date_expiration.strftime('%Y-%m-%d %H:%M:%S') if lpn.date_expiration else ''
                        ])
                    
                    message_success = (
                        f"<strong>{len(lpn_created)} LPN générés avec succès. Fichier CSV téléchargé.</strong><br>"
                        f"<div class='mt-2'><i class='mdi mdi-file-document-multiple-outline me-1'></i><strong>Lot d'impression :</strong> <span class='badge bg-info'>{code_lot}</span></div>"
                        f"<div class='mt-2'><i class='mdi mdi-play-circle-outline me-1'></i><strong>LPN de départ :</strong> <span class='badge bg-primary'>{lpn_debut}</span></div>"
                        f"<div class='mt-1'><i class='mdi mdi-stop-circle-outline me-1'></i><strong>LPN de fin :</strong> <span class='badge bg-primary'>{lpn_fin}</span></div>"
                    )
                    self.message_user(request, message_success, messages.SUCCESS)
                    return response
                except Exception as e:
                    self.message_user(request, f"Erreur lors de la génération : {str(e)}", messages.ERROR)
        
        form = GenererLpnForm()
        return render(request, 'admin/master/lpnpool/generer_lot_lpn.html', {
            'form': form,
            'title': 'Générer un lot de LPN pour pré-impression',
            'opts': self.model._meta,
            'has_view_permission': self.has_view_permission(request),
        })

admin.site.register(LpnPool, LpnPoolAdmin)
admin.site.register(LpnAudit, SimpleHistoryAdmin)

@admin.register(LpnLotImpression)
class LpnLotImpressionAdmin(SimpleHistoryAdmin):
    list_display = ['code_lot', 'statut', 'nombre_lpn', 'nombre_imprime', 'format_etiquette', 'date_creation', 'date_impression', 'createur']
    list_filter = ['statut', 'format_etiquette', 'date_creation']
    search_fields = ['code_lot']
    readonly_fields = ['date_creation', 'nombre_lpn', 'nombre_imprime']
    date_hierarchy = 'date_creation'
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('code_lot', 'statut', 'createur', 'date_creation', 'date_impression')
        }),
        ('Impression', {
            'fields': ('format_etiquette', 'imprimante', 'nombre_lpn', 'nombre_imprime')
        }),
        ('Métadonnées', {
            'fields': ('meta',),
            'classes': ('collapse',)
        }),
    )


