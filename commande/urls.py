from django.urls import path
from commande import views

urlpatterns = [
    path('',views.CommandeView.as_view(),name='commande'),# Commande
    path('commande/nouvelle_commande',views.NouvelleCommandeView.as_view(),name='nouvelle_commande'),# Commande
    path('<int:pk>/',views.CommandeDetail.as_view(),name='commande_detail'),# Commande
    path('valider/<int:id>',views.commande_valider,name='commande_valider'),# Commande
    path('preparer/<int:id>',views.commande_cloturer,name='commande_cloturer'),# Commande
    path('delete/<int:id>',views.commande_delete,name='commande_delete'),# Commande
    path('<int:pk>/update',views.CommandeUpdate.as_view(),name='commande_update'),# Commande
    path('<int:article_id>/nouveaux_article',views.ArticleCommandeCreate.as_view(),name='nouveaux_article_commande'),# Commande

    path('article/<int:pk>',views.ArticleCommandeUpdate.as_view(),name='article_update_commande'),# Commande
    
    path('statut_update/<int:id>', views.update_view_commande,name="update_statut_commande"),
    path('statut_delete/<int:id>', views.delete_view_commande,name="delete_statut_commande"),
    path('statut_create/<int:id>', views.create_view_commande,name="create_statut_commande"),
    path('dupliquer_detail/<int:id>', views.dupliquer_detail_commande,name="dupliquer_detail_commande"),
    path('valider_detail_commande/<int:id>', views.valider_detail_commande,name="valider_detail_commande"),

    path('new_commande',views.new_command, name=""),
    path('update_commande',views.update_command, name=""),

    path('data/',views.Commande_list.as_view(),name='commande_data'),
    path('kpi-data/',views.CommandeKPIDataView.as_view(),name='commande_kpi_data'),

    path('<int:pk>/preparation',views.CommandePreparation.as_view(),name='commande_preparation'),# Commande
    path('<int:pk>/recolte-serie',views.CommandeRecolteSerie.as_view(),name='commande_recolte_serie'),# Récolte série
    path('<int:pk>/numeros-serie',views.ListeNumerosSerieCommande.as_view(),name='liste_numeros_serie_commande'),# Liste numéros de série
    path('statut_preparation/<int:id>', views.lancer_preparation,name="lancer_preparation"),
    path('lancer_preparation_pda/<int:id>', views.lancer_preparation_pda,name="lancer_preparation_pda"),# Lancer PDA pour une commande
    path('lancer_recolte_serie_pda/<int:id>', views.lancer_recolte_serie_pda,name="lancer_recolte_serie_pda"),# Lancer récolte série PDA pour une commande
    path('preparation/<int:pk>',views.ArticlePreparationUpdate.as_view(),name='article_update_preparation'),# Commande
    path('preparer_article/<int:id>',views.valider_preparation,name='valider_preparation'),# Commande
    path('valider_tout_preparation/<int:id>',views.valider_tout_preparation,name='valider_tout_preparation'),# Commande
    path('cloturer_preparation/<int:id>',views.cloturer_preparation,name='cloturer_preparation'),# Commande
    path('livrer_commande/<int:pk>',views.LivraisonUpdate.as_view(),name='commande_livrer'),# Commande
    path('commande_livrer/<int:id>', views.commande_livrer_cloturer,name="commande_livrer_cloturer"),

    path('preparation_emplacement/<int:pk>',views.EmplacementPreparationUpdate.as_view(),name='article_update_emplacement'),# Commande

    path('bon_livraison/<int:id>', views.bon_livraison,name="bon_livraison"),
    path('bon_preparation/<int:id>', views.bon_preparation,name="bon_preparation"),
    path('import_santoy/', views.import_commande_santoy,name="import_santoy"),

    path('annuler_analyse/<int:id>', views.annuler_analyse,name="annuler_analyse"),
    path('actualiser_analyse/<int:id>', views.actualiser_analyse,name="actualiser_analyse"),
    path('annuler_preparation/<int:id>', views.annuler_preparation,name="annuler_preparation"),


]
