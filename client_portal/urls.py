from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CompteViewSet, MagasinViewSet, FamilleViewSet, EmplacementViewSet, ArticleViewSet, FournisseurViewSet, TransporteurViewSet, StockViewSet

router = DefaultRouter()
router.register(r'comptes', CompteViewSet)
router.register(r'magasins', MagasinViewSet)
router.register(r'familles', FamilleViewSet)
router.register(r'emplacements', EmplacementViewSet)
router.register(r'articles', ArticleViewSet)
router.register(r'fournisseurs', FournisseurViewSet)
router.register(r'transporteurs', TransporteurViewSet)
router.register(r'stocks', StockViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
]
