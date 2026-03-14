from django.urls import path
from .views import list_transferts, cloturer, annuler

app_name = 'pda_transfer'

urlpatterns = [
    path('list/', list_transferts, name='list'),
    path('cloturer/', cloturer, name='cloturer'),
    path('annuler/', annuler, name='annuler'),
]


