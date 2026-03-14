from django.urls import path
from .views import tasks, affecter, suggestions

app_name = 'pda_rangement'

urlpatterns = [
    path('tasks/<int:reception_mobile_id>/', tasks, name='tasks'),
    path('affecter/', affecter, name='affecter'),
    path('suggestions/', suggestions, name='suggestions'),
]


