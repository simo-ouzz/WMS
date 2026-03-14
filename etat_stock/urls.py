from django.urls import path
from . import views

urlpatterns = [
    path('etat_stock',views.EtatStockView.as_view(),name='etat_stock'),# etat stock
    path('<int:pk>/transfere',views.TransfereArticle.as_view(),name='transfere'),# transfert
    path('<int:pk>/transfere-lpn',views.TransfereLpn.as_view(),name='transfere_lpn'),# transfert LPN
    path('data/', views.Stock_list.as_view(),name='data'),
    path('generer_lpn/', views.GenerateLpnView.as_view(), name='generer_lpn'),
    path('kpi-data/', views.StockKPIDataView.as_view(), name='stock_kpi_data'),
]
