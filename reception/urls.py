from django.urls import path
from reception import views

urlpatterns = [
    path('',views.ReceptionListe.as_view(),name='reception'),# Reception
    path('nouvelle_reception',views.ReceptionCreate.as_view(),name='nouvelle_reception'),# Reception
    path('<int:pk>/',views.ReceptionDetail.as_view(),name='reception_detail'),# Reception
    path('<int:pk>/update',views.ReceptionUpdate.as_view(),name='reception_update'),# Reception
    path('valider/<int:id>',views.reception_valider,name='reception_valider'),# Reception
    path('cloturer/<int:id>',views.reception_cloturer,name='reception_cloturer'),# Reception
    path('delete/<int:id>',views.reception_delete,name='reception_delete'),# Reception
    path('<int:article_id>/nouveaux_article',views.ArticleCreate.as_view(),name='nouveaux_article'),# Reception
    path('article/<int:pk>',views.ArticleUpdate.as_view(),name='article_update'),# Reception

    path('create_product',views.create_producte,name=''),
    path('update_product',views.update_producte,name=''),
    path('valider_tout_reception/<int:id>',views.valider_tout_reception,name='valider_tout_reception'),# Reception
    path('statut_update/<int:id>', views.update_view,name="update_statut"),
    path('statut_delete/<int:id>', views.delete_view,name="delete_statut"),
    path('statut_create/<int:id>', views.create_view,name="create_statut"),
    path('dupliquer_detail/<int:id>', views.dupliquer_detail,name="dupliquer_detail"),

    path('bon_reception/<int:id>', views.bon_reception,name="bon_reception"),
    path('bon_reception_dechargement/<int:id>', views.bon_reception_dechargement,name="bon_reception_dechargement"),
    path('import_reception/', views.import_reception,name="import_reception"),
    path('data/', views.Reception_list.as_view(),name='data'),
    path('kpi-data/', views.ReceptionKPIDataView.as_view(),name='reception_kpi_data'),
    path('controle/<int:pk>/', views.controle_detail, name='controle_detail'),
    path('<int:pk>/lancer-mobile-pda/', views.lancer_reception_mobile_pda, name='lancer_reception_mobile_pda'),
    path('<int:pk>/mobile-detail/', views.ReceptionMobileDetailView.as_view(), name='reception_mobile_detail'),
]
