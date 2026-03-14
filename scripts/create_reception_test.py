"""
Script pour créer une réception de test avec les articles réels
Utilise les articles définis dans tests/articles_test_reception.py

Usage:
    python scripts/create_reception_test.py

Ce script crée:
- Une réception (Reception) avec statut "En cours"
- Les lignes ListProduct avec les articles de la liste
- La réception mobile (ReceptionMobileReception) avec statut "En cours"
- Les lignes ReceptionPdaMobileReception pour chaque article

La réception créée sera immédiatement disponible pour les tests PDA.
"""

import os
import sys
import django
from datetime import datetime, date

# Configuration Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from django.utils import timezone
from reception.models import Reception, ListProduct
from master.models import Article, Fournisseur
from mobile.models import ReceptionMobileReception, ReceptionPdaMobileReception
from tests.articles_test_reception import ARTICLES_TEST

def get_or_create_article(reference_article, cod_barre=None, designation=None):
    """Récupère ou crée un article"""
    try:
        # Chercher par référence
        article = Article.objects.filter(reference_article=reference_article).first()
        if article:
            return article
        
        # Chercher par code-barres si fourni
        if cod_barre:
            article = Article.objects.filter(cod_bar1=cod_barre).first()
            if article:
                return article
        
        # Créer l'article s'il n'existe pas
        print(f"⚠️  Article {reference_article} non trouvé, création...")
        article = Article(
            reference_article=reference_article,
            designation_article=designation or f"Article {reference_article}",
            cod_bar1=cod_barre or "",
            tracabilite='LOT' if cod_barre else 'AUCUNE'  # Par défaut avec traçabilité si code-barres
        )
        article.save()
        print(f"✅ Article {reference_article} créé")
        return article
    except Exception as e:
        print(f"❌ Erreur lors de la récupération/création de l'article {reference_article}: {e}")
        return None

def get_or_create_fournisseur(nom_fournisseur="SANTOY"):
    """Récupère ou crée un fournisseur"""
    fournisseur, created = Fournisseur.objects.get_or_create(
        nom_fournisseur=nom_fournisseur,
        defaults={'code_fournisseur': nom_fournisseur[:10]}
    )
    if created:
        print(f"✅ Fournisseur {nom_fournisseur} créé")
    return fournisseur

def create_reception_with_articles():
    """Crée une réception avec les articles de test"""
    
    print("="*80)
    print("CRÉATION D'UNE RÉCEPTION DE TEST")
    print("="*80)
    
    # 1. Créer ou récupérer le fournisseur
    print("\n1. Fournisseur...")
    fournisseur = get_or_create_fournisseur("SANTOY")
    print(f"   Fournisseur: {fournisseur.nom_fournisseur}")
    
    # 2. Créer la réception
    print("\n2. Création de la réception...")
    reference_reception = f"REC-TEST-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    reception = Reception(
        reference_reception=reference_reception,
        reference_reception_2=f"BL-{datetime.now().strftime('%Y%m%d')}",
        nom_fournisseur=fournisseur,
        statut_reception='En cours',  # Statut "En cours" pour être disponible sur PDA
        category_reception='Reception'
    )
    reception.save()
    print(f"✅ Réception créée: {reference_reception} (ID: {reception.id})")
    
    # 3. Créer les lignes ListProduct
    print("\n3. Création des lignes d'articles...")
    lignes_crees = 0
    
    for i, art_data in enumerate(ARTICLES_TEST, 1):
        print(f"\n   Article {i}/{len(ARTICLES_TEST)}: {art_data['reference_article']}")
        
        # Récupérer ou créer l'article
        article = get_or_create_article(
            art_data['reference_article'],
            art_data.get('cod_barre'),
            art_data.get('designation')
        )
        
        if not article:
            print(f"   ⚠️  Impossible de créer/récupérer l'article, passage au suivant")
            continue
        
        # Parser la DLC si présente
        dlc = None
        if art_data.get('dlc'):
            try:
                dlc = datetime.strptime(art_data['dlc'], '%Y-%m-%d').date()
            except:
                pass
        
        # Créer la ligne ListProduct
        list_product = ListProduct(
            reference_reception_index=reception,
            reference_article=article,
            quantite_prevue=art_data.get('quantite_stock', 100),
            quantite_recue=0,  # Initialisé à 0 pour la réception mobile
            n_lot=art_data.get('n_lot') if art_data.get('n_lot') else None,
            dlc_article=dlc,
            statut_product='Creer'  # Statut requis pour être inclus dans la réception mobile
        )
        list_product.save()
        lignes_crees += 1
        
        print(f"   ✅ Ligne créée: {article.reference_article} - Qté: {list_product.quantite_prevue} - Lot: {list_product.n_lot or 'N/A'}")
    
    print(f"\n✅ {lignes_crees} ligne(s) créée(s)")
    
    # 4. Créer la réception mobile
    print("\n4. Création de la réception mobile...")
    rec_mobile_reception, created = ReceptionMobileReception.objects.get_or_create(
        reception_web=reception,
        defaults={
            'reference_reception': reception.reference_reception,
            'reference_reception_2': reception.reference_reception_2,
            'nom_fournisseur': fournisseur.nom_fournisseur,
            'statut_reception_mobile': 'En cours',
            'date_statut_en_cours': timezone.now()
        }
    )
    
    if created:
        print(f"✅ Réception mobile créée (ID: {rec_mobile_reception.id})")
    else:
        print(f"ℹ️  Réception mobile existe déjà (ID: {rec_mobile_reception.id})")
        # Mettre à jour le statut si nécessaire
        if rec_mobile_reception.statut_reception_mobile != 'En cours':
            rec_mobile_reception.statut_reception_mobile = 'En cours'
            rec_mobile_reception.date_statut_en_cours = timezone.now()
            rec_mobile_reception.save()
            print(f"✅ Statut mis à jour: En cours")
    
    # 5. Créer les lignes ReceptionPdaMobileReception
    print("\n5. Création des lignes réception mobile...")
    lignes_mobile_crees = 0
    lignes_mobile_reinitialisees = 0
    
    list_products = ListProduct.objects.filter(
        reference_reception_index=reception,
        statut_product='Creer'
    )
    
    for list_product in list_products:
        # Vérifier si la ligne existe déjà
        ligne_existante = ReceptionPdaMobileReception.objects.filter(
            reception_mobile=rec_mobile_reception,
            list_product=list_product
        ).first()
        
        if ligne_existante:
            # Réinitialiser les quantités
            ligne_existante.quantite_recue = 0
            ligne_existante.quantite_conforme = 0
            ligne_existante.quantite_non_conforme = 0
            ligne_existante.statut_reception_mobile = 'En attente'
            ligne_existante.n_lot = list_product.n_lot  # Copier le n_lot
            ligne_existante.save()
            lignes_mobile_reinitialisees += 1
            print(f"   ℹ️  Ligne réinitialisée: {list_product.reference_article.reference_article}")
        else:
            # Créer la ligne
            ligne_mobile = ReceptionPdaMobileReception(
                reception_mobile=rec_mobile_reception,
                list_product=list_product,
                reference_article=list_product.reference_article,
                quantite_prevue=list_product.quantite_prevue,
                quantite_recue=0,
                quantite_conforme=0,
                quantite_non_conforme=0,
                statut_reception_mobile='En attente',
                statut_article='Prevu',
                n_lot=list_product.n_lot,  # Copier le n_lot depuis ListProduct
                n_lot_requis=list_product.reference_article.tracabilite in ['LOT', 'LOT_DLC'] if list_product.reference_article else False,
                n_lot_verifie=False
            )
            ligne_mobile.save()
            lignes_mobile_crees += 1
            print(f"   ✅ Ligne créée: {list_product.reference_article.reference_article}")
    
    print(f"\n✅ {lignes_mobile_crees} ligne(s) créée(s), {lignes_mobile_reinitialisees} ligne(s) réinitialisée(s)")
    
    # Résumé
    print("\n" + "="*80)
    print("RÉSUMÉ")
    print("="*80)
    print(f"✅ Réception créée: {reception.reference_reception} (ID: {reception.id})")
    print(f"✅ Réception mobile: ID {rec_mobile_reception.id}")
    print(f"✅ Statut: {rec_mobile_reception.statut_reception_mobile}")
    print(f"✅ {lignes_crees} article(s) dans la réception")
    print(f"✅ {lignes_mobile_crees + lignes_mobile_reinitialisees} ligne(s) réception mobile")
    print("\n📋 La réception est maintenant disponible pour les tests PDA")
    print(f"   URL: /reception/{reception.id}/")
    print("="*80)
    
    return reception, rec_mobile_reception

if __name__ == "__main__":
    try:
        reception, rec_mobile = create_reception_with_articles()
        print(f"\n✅ Réception de test créée avec succès!")
        print(f"   Réception ID: {reception.id}")
        print(f"   Réception Mobile ID: {rec_mobile.id}")
    except Exception as e:
        print(f"\n❌ Erreur lors de la création: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

