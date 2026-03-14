"""
Script pour créer 30 commandes avec des détails de commande
Références d'articles utilisées : MLGL06, MLGL05, MLGL04
"""

import os
import sys
import django
from datetime import datetime, timedelta
import random

# Configuration Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from commande.models import Commande, ListCommande
from master.models import Article, Fournisseur, Famille, Compte, Magasin

def create_commandes():
    """Crée 30 commandes avec des détails utilisant les références MLGL06, MLGL05, MLGL04"""
    
    # Vérifier que les articles existent
    references = ['MLGL06', 'MLGL05', 'MLGL04']
    articles = {}
    
    for ref in references:
        try:
            article = Article.objects.get(reference_article=ref)
            articles[ref] = article
            print(f"✓ Article {ref} trouvé")
        except Article.DoesNotExist:
            print(f"✗ ERREUR: Article {ref} n'existe pas dans la base de données")
            return
    
    # Récupérer ou créer des données de base nécessaires
    # Client (Fournisseur)
    client = Fournisseur.objects.first()
    if not client:
        print("✗ ERREUR: Aucun client (Fournisseur) trouvé dans la base de données")
        return
    
    # Famille
    famille = Famille.objects.first()
    if not famille:
        print("✗ ERREUR: Aucune famille trouvée dans la base de données")
        return
    
    # Compte
    compte = Compte.objects.first()
    if not compte:
        print("✗ ERREUR: Aucun compte trouvé dans la base de données")
        return
    
    # Magasin (optionnel)
    magasin = Magasin.objects.first()
    
    print(f"\n✓ Client: {client.nom_fournisseur if hasattr(client, 'nom_fournisseur') else client}")
    print(f"✓ Famille: {famille.nom_famille if hasattr(famille, 'nom_famille') else famille}")
    print(f"✓ Compte: {compte.name_compte if hasattr(compte, 'name_compte') else compte}")
    if magasin:
        print(f"✓ Magasin: {magasin.nom_magasin if hasattr(magasin, 'nom_magasin') else magasin}")
    
    # Créer 30 commandes
    commandes_creees = []
    date_base = datetime.now()
    
    print(f"\n{'='*60}")
    print("Création de 30 commandes...")
    print(f"{'='*60}\n")
    
    for i in range(1, 31):
        try:
            # Numéro de commande unique
            n_commande = f"CMD-{date_base.strftime('%Y%m%d')}-{i:03d}"
            
            # Vérifier si la commande existe déjà
            if Commande.objects.filter(n_commande=n_commande).exists():
                print(f"⚠ Commande {n_commande} existe déjà, passage à la suivante...")
                continue
            
            # Date prévue de livraison (entre 1 et 30 jours)
            date_prevu = date_base + timedelta(days=random.randint(1, 30))
            
            # Créer la commande
            commande = Commande.objects.create(
                n_commande=n_commande,
                client=client,
                famille_commande=famille,
                compte_commande=compte,
                magasin=magasin,
                date_prevu_commande=date_prevu.date(),
                statut_commande='Creer',
                condition='BL'
            )
            
            # Créer 1 à 3 détails de commande par commande (en utilisant les 3 références)
            nb_details = random.randint(1, 3)
            references_utilisees = random.sample(references, nb_details)
            
            for ref in references_utilisees:
                article = articles[ref]
                quantite_prevue = random.randint(5, 50)  # Quantité entre 5 et 50
                
                ListCommande.objects.create(
                    reference_commande=commande,
                    reference_article=article,
                    quantite_prevue=quantite_prevue,
                    quantite_preparer=0,
                    ecart=-quantite_prevue,
                    statut_article='Creer'
                )
            
            commandes_creees.append({
                'n_commande': n_commande,
                'nb_details': nb_details,
                'references': references_utilisees
            })
            
            print(f"✓ Commande {n_commande} créée avec {nb_details} détail(s) - Références: {', '.join(references_utilisees)}")
            
        except Exception as e:
            print(f"✗ ERREUR lors de la création de la commande {i}: {str(e)}")
            continue
    
    # Résumé
    print(f"\n{'='*60}")
    print("RÉSUMÉ")
    print(f"{'='*60}")
    print(f"Total de commandes créées: {len(commandes_creees)}")
    print(f"Total de détails créés: {sum(c['nb_details'] for c in commandes_creees)}")
    
    # Statistiques par référence
    print(f"\nStatistiques par référence d'article:")
    for ref in references:
        count = sum(1 for c in commandes_creees if ref in c['references'])
        print(f"  - {ref}: utilisée dans {count} commande(s)")
    
    print(f"\n✓ Script terminé avec succès!")

if __name__ == '__main__':
    try:
        create_commandes()
    except Exception as e:
        print(f"\n✗ ERREUR FATALE: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

