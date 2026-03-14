from django.urls import path
from master import views

urlpatterns = [
    path('generer-lpn-preimpression/', views.GenererLpnPreimpressionView.as_view(), name='generer_lpn_preimpression'),
    path('gestion-pool-lpn/', views.GestionPoolLpnView.as_view(), name='gestion_pool_lpn'),
    path('gestion-pool-lpn/data/', views.GestionPoolLpnDataView.as_view(), name='gestion_pool_lpn_data'),
    path('gestion-pool-lpn/creer-lot/', views.CreerLotImpressionView.as_view(), name='creer_lot_impression'),
    path('gestion-pool-lpn/marquer-imprime/', views.MarquerImprimeView.as_view(), name='marquer_imprime'),
    path('gestion-pool-lpn/exporter-lot/<int:lot_id>/', views.ExporterLotView.as_view(), name='exporter_lot'),
    path('gestion-pool-lpn/modifier-format/', views.ModifierFormatLpnView.as_view(), name='modifier_format_lpn'),
    path('gestion-pool-lpn/exporter-lpn/<int:lpn_id>/', views.ExporterLpnView.as_view(), name='exporter_lpn'),
    path('gestion-pool-lpn/exporter-selection/', views.ExporterSelectionView.as_view(), name='exporter_selection'),
]

