"""
Script pour mettre à jour les enregistrements existants de MouvementStock
avec la catégorie_mouvement basée sur le type_mouvement
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from master.models import MouvementStock

def update_categories():
    """Met à jour categorie_mouvement pour tous les enregistrements existants"""
    print("Mise à jour des catégories de mouvement...")
    
    # Mettre à jour les TRANSFERT
    transferts = MouvementStock.objects.filter(type_mouvement='TRANSFERT', categorie_mouvement__isnull=True)
    count_transfert = transferts.update(categorie_mouvement='INTERNE')
    print(f"✅ {count_transfert} transferts mis à jour avec catégorie INTERNE")
    
    # Mettre à jour les ENTREE
    entrees = MouvementStock.objects.filter(type_mouvement='ENTREE', categorie_mouvement__isnull=True)
    count_entree = entrees.update(categorie_mouvement='EXTERNE')
    print(f"✅ {count_entree} entrées mises à jour avec catégorie EXTERNE")
    
    # Mettre à jour les SORTIE
    sorties = MouvementStock.objects.filter(type_mouvement='SORTIE', categorie_mouvement__isnull=True)
    count_sortie = sorties.update(categorie_mouvement='EXTERNE')
    print(f"✅ {count_sortie} sorties mises à jour avec catégorie EXTERNE")
    
    total = count_transfert + count_entree + count_sortie
    print(f"\n✅ Total: {total} enregistrements mis à jour")
    
    return total

if __name__ == '__main__':
    update_categories()

