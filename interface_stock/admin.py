from django.contrib import admin
from .models import InterfaceStock

class InterfaceStockAdmin(admin.ModelAdmin):  # Création d'une classe d'administration personnalisée
    list_display = [field.name for field in InterfaceStock._meta.fields]  # Affichage de tous les champs

admin.site.register(InterfaceStock, InterfaceStockAdmin)  # Enregistrement du modèle avec la classe personnalisée
