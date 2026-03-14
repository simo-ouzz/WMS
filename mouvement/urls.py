from django.urls import path
from . import views

urlpatterns = [
    path('mouvement', views.MouvementView.as_view(), name='mouvement'),
    path('mouvement_list/', views.MouvementList.as_view(), name='mouvement_list'),
    path('kpi-data/', views.MouvementKPIDataView.as_view(), name='mouvement_kpi_data'),
]

