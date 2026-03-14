from django.urls import path, include
from pda.login.views import login_view
from pda.reception.views import ReceptionPdaDetailsCreerListAPIView,reception_pda

urlpatterns = [
    path('api/login/', login_view, name='login'),
    path('reception_pda/<int:id>/<int:user_id>/', reception_pda, name='reception_pda'),
    path('api/reception/', ReceptionPdaDetailsCreerListAPIView.as_view(), name='reception-api'),
    # Modules PDA organisés
    path('rangement/', include('pda.rangement.urls')),
    path('preparation/', include('pda.preparation.urls')),
    path('transfer/', include('pda.transfer.urls')),
    
]
