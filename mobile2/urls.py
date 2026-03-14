from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)
from .views import  ClotureToDetailCommandeAPIView, ClotureToReceptionPdaAPIView,  CommandesListAPIView,  DetailCommandesListAPIView, GetCommandeByIdAPIView,  GetReceptionByIdAPIView, ReceptionPdaListAPIView,  ReceptionsListAPIView, TransfertListAPIView, TransfertView,AnnulerTransfertAPIView,AddTransfertView, RangementTasksAPIView, RangementSuggestionsAPIView, RangementAffecterAPIView, RangementSetSsccAPIView, RangementAffecterMasseAPIView

urlpatterns = [
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),

    
    path('receptions/', ReceptionsListAPIView.as_view(), name='receptions-list'),
    path('reception/<int:id>/', GetReceptionByIdAPIView.as_view(), name='reception-by-id'),
    path('receptionsPda/<int:id>/', ReceptionPdaListAPIView.as_view(), name='receptionsPda-list'),
    
    path('commandes/', CommandesListAPIView.as_view(), name='commandes-list'),
    path('Detailcommandes/<int:id>/', DetailCommandesListAPIView.as_view(), name='Detail_commandes-list'),
    path('commande/<int:id>/', GetCommandeByIdAPIView.as_view(), name='commande-by-id'),

    path('cloture_reception/<int:id>/', ClotureToReceptionPdaAPIView.as_view(), name='cloture_reception'),
    path('cloture_commande/<int:id>/', ClotureToDetailCommandeAPIView.as_view(), name='cloture_commande'),
    
    path('transfert/List', TransfertListAPIView.as_view(), name='transfert-list'),
    path('transfert/', TransfertView.as_view(), name='debut_transfert'),
    path('transfert/ajouter', AddTransfertView.as_view(), name='add_transfert'),
    path('transfert/annuler/<int:codebarre>/', AnnulerTransfertAPIView.as_view(), name='annuler_transfert'),
    # Rangement PDA guiding
    path('rangement/tasks/<int:id>/', RangementTasksAPIView.as_view(), name='rangement_tasks'),
    path('rangement/suggestions', RangementSuggestionsAPIView.as_view(), name='rangement_suggestions'),
    path('rangement/affecter', RangementAffecterAPIView.as_view(), name='rangement_affecter'),
    path('rangement/sscc', RangementSetSsccAPIView.as_view(), name='rangement_set_sscc'),
    path('rangement/affecter_masse', RangementAffecterMasseAPIView.as_view(), name='rangement_affecter_masse'),
]
