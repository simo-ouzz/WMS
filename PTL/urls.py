from django.urls import path
from PTL import views


urlpatterns = [
    
    path('consolider/',views.ConsoliderIndexView.as_view(),name='consolider'),# Commande
    path('Consolider/ajouter/',views.ajouter_commande,name='consolider_ajout'),# Commande
    path('Consolider/<int:pk>/',views.CommandeConsoliderDetail.as_view(),name='consolider_detail'),# Commande
    path('ajout_commande/<int:id>', views.ajout_commande,name="ajout_commande"),
    path('lancer/<int:id>', views.lancer,name="lancer"),
    path('consoliderlist/<int:id>', views.ConsoliderListView.as_view(),name="consolider_list"),
    path('consolider_list_data/', views.ConsoliderListDataView.as_view(), name='consolider_list_data'),
    path('dispatchlist/<int:id>', views.DispatchListView.as_view(),name="dispatch_list"),
    path('dispatch_list_data/', views.DispatchListDataView.as_view(), name='dispatch_list_data'),
    path('dispatch_details/<int:id>', views.DispatchDetailsView.as_view(),name="dispatch_details"),
    path('dispatch_list_details/<int:id>', views.DispatchListDetailView.as_view(),name="dispatch_list_details"),
    path('get_dispatch_details/<int:dispatch_id>/', views.get_dispatch_details, name='get_dispatch_details'),
    path('dispatch_ptl/<int:dispatch_id>/', views.dispatch_ptl, name='dispatch_ptl'),
    path('cloturer_consolider/<int:id>', views.cloturer_consolider,name="cloturer_consolider"),
    

    path('deletecommandedispatch/<int:id>', views.deletecommandedispatch,name="deletecommandedispatch"),
    path('deletedispatch/<int:id>',views.deletedispatch,name='deletedispatch'),# Commande
    
    path('bon_preparation_consolider/<int:id>', views.bon_preparation_consolider,name="bon_preparation_consolider"),



]
