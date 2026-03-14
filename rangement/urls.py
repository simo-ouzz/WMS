from django.urls import path
from . import views

urlpatterns = [
     path('rangement',views.RangementView.as_view(),name='rangement'),# Rangement
     path('update',views.emplacement_upload,name='update'),# Rangement
     path('update2',views.emplacement_upload2,name='update2'),# Rangement
     path('valider_rangement/<int:id>',views.valider_rangement,name='valider_rangement'),# Rangement
     path('valider_rangement2/<int:id>',views.valider_rangement2,name='valider_rangement2'),# Rangement
     path('valider_rangement_reception/<int:id>',views.valider_rangement_reception,name='valider_rangement_reception'),# Rangement
     path('<int:pk>/',views.RangementDetail.as_view(),name='rangement_detail'),# Reception
     path('valider_rangement_reception2/<int:id>',views.valider_rangement_reception2,name='valider_rangement_reception2'),# Rangement
     path('rangement_masse',views.rangement_masse,name='rangement_masse'),# Rangement
     path('rangement_masse_preferer/<int:id>',views.rangement_masse_preferer,name='rangement_masse_preferer'),# Rangement en masse preferer
     path('transfer_list/',views.Transfer_list.as_view(),name='transfer_list'),# Rangement
     path('lancer_pda/<int:id>',views.lancer_rangement_pda,name='lancer_rangement_pda'),# Lancer PDA pour une réception

]
