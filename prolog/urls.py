"""prolog URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.urls.conf import include
from prolog import views

urlpatterns = [
    # Menu    
    path('',views.DashboardView.as_view(),name='dashboard'),# Dashboard 
    path('dashboard-kpi-data/', views.DashboardKPIDataView.as_view(), name='dashboard_kpi_data'),
      
   
    
    
    
    # Apps 

    path('layouts/',include('layouts.urls')),# Layout
    path('reception/',include('reception.urls')),# reception
    path('rangement/',include('rangement.urls')),# rangement
    path('commande/',include('commande.urls')),# reception
    path('stock/',include('etat_stock.urls')),# etat_stock
    path('mouvement/',include('mouvement.urls')),# mouvement
    path('PTL/',include('PTL.urls')),
    path('mobile/',include('mobile.urls')),
    path('authentication/',include('authentication.urls')),# Authentication
    path('master/',include('master.urls')),# master (LPN pré-impression)
    
    path('admin/', admin.site.urls),# Admin
]
