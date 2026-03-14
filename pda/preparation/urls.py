from django.urls import path
from .views import liste, valider

app_name = 'pda_preparation'

urlpatterns = [
    path('list/', liste, name='list'),
    path('valider/', valider, name='valider'),
]


