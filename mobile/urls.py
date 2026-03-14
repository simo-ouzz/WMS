from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)
from .views import (
    PreparerDetailCommandeAPIView, ClotureToReceptionPdaAPIView, CommandesListAPIView,
    DetailCommandesListAPIView, GetCommandeByIdAPIView, GetReceptionByIdAPIView,
    ReceptionPdaListAPIView, ReceptionsListAPIView, LancerReceptionAPIView,
    LancerCommandeAPIView, TransfertListAPIView, TransfertView, AnnulerTransfertAPIView,
    AnnulerTransfertMobileAPIView, AddTransfertView, RangementTasksAPIView,
    RangementSuggestionsAPIView, RangementAffecterAPIView, RangementSetLpnAPIView,
    RangementAffecterMasseAPIView, DemarrerTachePreparationAPIView, TransfertArticleMobileAPIView,
    TransfertLpnMobileAPIView, CommandesRecolteSerieAPIView, TachesRecolteSerieAPIView,
    ScannerNumeroSerieAPIView, ValiderRecolteTacheAPIView, ListeSeriesTacheAPIView,
    SupprimerNumeroSerieAPIView,
    # APIs Réception Mobile
    ReceptionsMobileReceptionListAPIView, LancerReceptionMobileAPIView,
    ArticlesReceptionMobileListAPIView, EnregistrerTransactionReceptionMobileAPIView,
    TransactionsReceptionMobileListAPIView, CloturerLigneReceptionMobileAPIView,
    CloturerReceptionMobileAPIView,
    # API Consultation Stock
    StockConsultationAPIView
)

urlpatterns = [
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),

    
    path('receptions/', ReceptionsListAPIView.as_view(), name='receptions-list'),
    path('reception/<int:id>/', GetReceptionByIdAPIView.as_view(), name='reception-by-id'),
    path('receptions/lancer/<int:id>/', LancerReceptionAPIView.as_view(), name='lancer-reception'),
    path('receptionsPda/<int:id>/', ReceptionPdaListAPIView.as_view(), name='receptionsPda-list'),
    
    path('commandes/', CommandesListAPIView.as_view(), name='commandes-list'),
    path('commande/<int:id>/', GetCommandeByIdAPIView.as_view(), name='commande-by-id'),
    path('commandes/lancer/<int:id>/', LancerCommandeAPIView.as_view(), name='lancer-commande'),
    path('Detailcommandes/<int:id>/', DetailCommandesListAPIView.as_view(), name='Detail_commandes-list'),

    path('reception/cloturer/<int:id>/', ClotureToReceptionPdaAPIView.as_view(), name='cloture_reception'),
    path('preparation/demarrer/<int:id>/', DemarrerTachePreparationAPIView.as_view(), name='demarrer_tache_preparation'),
    path('preparation/valider/<int:id>/', PreparerDetailCommandeAPIView.as_view(), name='preparer_detail_commande'),
    
    path('transfert/List', TransfertListAPIView.as_view(), name='transfert-list'),
    path('transfert/', TransfertView.as_view(), name='debut_transfert'),
    path('transfert/ajouter', AddTransfertView.as_view(), name='add_transfert'),
    path('transfert/annuler/<int:codebarre>/', AnnulerTransfertAPIView.as_view(), name='annuler_transfert'),
    
    # Nouvelles APIs transferts (workflow en 2 étapes conforme SAP WM)
    path('transfert/article/', TransfertArticleMobileAPIView.as_view(), name='transfert_article_mobile'),
    path('transfert/lpn/', TransfertLpnMobileAPIView.as_view(), name='transfert_lpn_mobile'),
    
    # API améliorée d'annulation par transfert_id
    path('transfert/annuler-mobile/<int:transfert_id>/', AnnulerTransfertMobileAPIView.as_view(), name='annuler_transfert_mobile'),
    # Rangement PDA guiding
    path('rangement/tasks/<int:id>/', RangementTasksAPIView.as_view(), name='rangement_tasks'),
    path('rangement/suggestions', RangementSuggestionsAPIView.as_view(), name='rangement_suggestions'),
    path('rangement/affecter', RangementAffecterAPIView.as_view(), name='rangement_affecter'),
    path('rangement/lpn', RangementSetLpnAPIView.as_view(), name='rangement_set_lpn'),
    path('rangement/affecter_masse', RangementAffecterMasseAPIView.as_view(), name='rangement_affecter_masse'),
    
    # APIs Récolte Numéros de Série
    path('recolte-serie/commandes/', CommandesRecolteSerieAPIView.as_view(), name='recolte-serie-commandes'),
    path('recolte-serie/taches/<int:recolte_id>/', TachesRecolteSerieAPIView.as_view(), name='recolte-serie-taches'),
    path('recolte-serie/taches/<int:tache_id>/scanner/', ScannerNumeroSerieAPIView.as_view(), name='recolte-serie-scanner'),
    path('recolte-serie/taches/<int:tache_id>/valider/', ValiderRecolteTacheAPIView.as_view(), name='recolte-serie-valider'),
    path('recolte-serie/taches/<int:tache_id>/series/', ListeSeriesTacheAPIView.as_view(), name='recolte-serie-liste'),
    path('recolte-serie/taches/<int:tache_id>/series/<str:numero_serie>/', SupprimerNumeroSerieAPIView.as_view(), name='recolte-serie-supprimer'),
    
    # APIs Réception Mobile (séparées du rangement)
    path('reception-mobile/receptions/', ReceptionsMobileReceptionListAPIView.as_view(), name='reception-mobile-receptions-list'),
    path('reception-mobile/lancer/<int:id>/', LancerReceptionMobileAPIView.as_view(), name='reception-mobile-lancer'),
    path('reception-mobile/articles/<int:reception_id>/', ArticlesReceptionMobileListAPIView.as_view(), name='reception-mobile-articles-list'),
    path('reception-mobile/enregistrer/', EnregistrerTransactionReceptionMobileAPIView.as_view(), name='reception-mobile-enregistrer'),
    path('reception-mobile/transactions/<int:ligne_id>/', TransactionsReceptionMobileListAPIView.as_view(), name='reception-mobile-transactions-list'),
    path('reception-mobile/cloturer_ligne/<int:ligne_id>/', CloturerLigneReceptionMobileAPIView.as_view(), name='reception-mobile-cloturer-ligne'),
    path('reception-mobile/cloturer/<int:reception_id>/', CloturerReceptionMobileAPIView.as_view(), name='reception-mobile-cloturer'),
    
    # API Consultation Stock Mobile
    path('stock/consultation/', StockConsultationAPIView.as_view(), name='stock-consultation'),
]
