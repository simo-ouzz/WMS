#!/usr/bin/env python
"""
Script de test complet pour simuler le flux PDA de transfert mobile
Basé sur les données de stock SANTOY

Usage: python run_test_transfert_mobile_santoy.py
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from mobile.models import TransfertMobile
from master.models import Article, Emplacement, Stock
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from master.models import MouvementStock

try:
    print("=" * 60)
    print("TEST COMPLET - SIMULATION PDA TRANSFERT MOBILE (SANTOY)")
    print("=" * 60)
    
    # Configuration basée sur les données réelles de stock SANTOY
    # Article MESP08 : 100 unités disponibles à E-01-03-00 (LPN-20251209-00001)
    ARTICLE_CODEBARRE = "6647581811113"  # Code-barres de MESP08
    EMPLACEMENT_SOURCE = "E-01-03-00"  # Emplacement source (ACTIVER)
    EMPLACEMENT_DEST = "A-02-02-02"  # Emplacement destination (ACTIVER)
    QUANTITE = 20  # Quantité à transférer (disponible: 100)
    USERNAME = 'userpda'  # Nom d'utilisateur PDA
    PASSWORD = 'Adminadmin@2025'  # Mot de passe
    
    # Alternatives pour tester d'autres articles :
    # 705328 : "0676800124424" - 200 unités à A-02-02-02 (LPN-20251211-00001)
    # T0392-0085 : "45665465445564646" - 130 unités à E-01-03-00 (LPN-20251209-00001)
    # T0392-0085 : "45665465445564646" - 100 unités à E-01-03-01 (LPN-20251209-00002)
    # MLGL06 : "2654048970748" - 4 unités à D-04-02-02 (sans LPN)
    
    # ÉTAPE 1: Authentification JWT
    print("\n[ETAPE 1] Authentification JWT...")
    client = APIClient()
    
    try:
        user = User.objects.get(username=USERNAME)
        print(f"OK - Utilisateur trouve: {user.username}")
    except User.DoesNotExist:
        print(f"ERREUR - Utilisateur '{USERNAME}' non trouve!")
        print("INFO - Veuillez creer l'utilisateur ou modifier USERNAME dans le script")
        sys.exit(1)
    
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    print(f"OK - Token JWT genere et configure")
    
    # ÉTAPE 2: Vérifier/Créer les données de test
    print("\n[ETAPE 2] Verification des donnees de test...")
    
    # Vérifier l'article
    try:
        article = Article.objects.get(cod_bar1=ARTICLE_CODEBARRE)
        print(f"OK - Article trouve: {article.reference_article} - {article.designation_article}")
    except Article.DoesNotExist:
        print(f"ERREUR - Article avec code-barres '{ARTICLE_CODEBARRE}' non trouve!")
        print("INFO - Veuillez creer l'article ou modifier ARTICLE_CODEBARRE dans le script")
        sys.exit(1)
    
    # Vérifier l'emplacement source
    try:
        emp_source = Emplacement.objects.get(reference_emplacement=EMPLACEMENT_SOURCE)
        print(f"OK - Emplacement source trouve: {emp_source.reference_emplacement}")
    except Emplacement.DoesNotExist:
        print(f"ERREUR - Emplacement source '{EMPLACEMENT_SOURCE}' non trouve!")
        print("INFO - Veuillez creer l'emplacement ou modifier EMPLACEMENT_SOURCE dans le script")
        sys.exit(1)
    
    # Vérifier l'emplacement destination
    try:
        emp_dest = Emplacement.objects.get(reference_emplacement=EMPLACEMENT_DEST)
        print(f"OK - Emplacement destination trouve: {emp_dest.reference_emplacement}")
    except Emplacement.DoesNotExist:
        print(f"ERREUR - Emplacement destination '{EMPLACEMENT_DEST}' non trouve!")
        print("INFO - Veuillez creer l'emplacement ou modifier EMPLACEMENT_DEST dans le script")
        sys.exit(1)
    
    # Vérifier le stock source
    stock_source = Stock.objects.filter(
        reference_article=article,
        reference_emplacement=emp_source,
        quantiter_dispo__gt=0
    ).first()
    
    if not stock_source:
        print(f"ERREUR - Aucun stock disponible pour {article.reference_article} a {emp_source.reference_emplacement}!")
        print("INFO - Veuillez creer un stock ou modifier les parametres dans le script")
        sys.exit(1)
    
    print(f"OK - Stock source trouve:")
    print(f"   - Stock ID: {stock_source.id}")
    print(f"   - Quantite disponible: {stock_source.quantiter_dispo}")
    print(f"   - Quantite reservee commandes: {stock_source.quantite_reserver or 0}")
    print(f"   - Quantite reservee transferts: {stock_source.quantite_reserver_transfert or 0}")
    print(f"   - Quantite disponible pour transfert: {stock_source.quantite_disponible_pour_transfert}")
    if stock_source.lpn:
        print(f"   - LPN: {stock_source.lpn}")
    
    if stock_source.quantite_disponible_pour_transfert < QUANTITE:
        print(f"ATTENTION - Quantite disponible ({stock_source.quantite_disponible_pour_transfert}) < quantite demandee ({QUANTITE})")
        print(f"INFO - Le test peut echouer si la quantite est insuffisante")
    
    # ÉTAPE 3: GET - Récupérer détails article et emplacements
    print(f"\n[ETAPE 3] GET - Recuperer details article et emplacements...")
    response = client.get(
        '/mobile/transfert/article/',
        {'cod_barre': ARTICLE_CODEBARRE},
        format='json'
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"OK - Reponse 200 - Article trouve")
        print(f"   - Reference: {data.get('article', {}).get('reference')}")
        print(f"   - Designation: {data.get('article', {}).get('designation')}")
        print(f"   - Nombre d'emplacements: {len(data.get('emplacements', []))}")
        
        # Afficher les emplacements disponibles
        for emp in data.get('emplacements', [])[:3]:  # Afficher les 3 premiers
            print(f"   - Emplacement: {emp.get('reference_emplacement')}, Qte: {emp.get('quantite_disponible_pour_transfert')}")
    elif response.status_code == 404:
        print(f"ERREUR - Article non trouve (404)")
        print(f"   Reponse: {response.json()}")
        sys.exit(1)
    else:
        print(f"ERREUR - Status code inattendu: {response.status_code}")
        print(f"   Reponse: {response.json()}")
        sys.exit(1)
    
    # ÉTAPE 4: POST - Créer transfert (action: "creer")
    print(f"\n[ETAPE 4] POST - Creer transfert (quantite: {QUANTITE})...")
    
    # Sauvegarder l'état initial du stock
    quantite_dispo_avant = stock_source.quantiter_dispo
    quantite_reservee_transfert_avant = stock_source.quantite_reserver_transfert or 0
    
    response = client.post(
        '/mobile/transfert/article/',
        {
            'action': 'creer',
            'cod_barre': ARTICLE_CODEBARRE,
            'emplacement_source': EMPLACEMENT_SOURCE,
            'quantite': QUANTITE,
            'generer_nouveau_lpn': False,
            'observation': 'Test automatique PDA - SANTOY'
        },
        format='json'
    )
    
    if response.status_code == 201:
        data = response.json()
        transfert_id = data.get('transfert', {}).get('id')
        print(f"OK - Transfert cree avec succes")
        print(f"   - Transfert ID: {transfert_id}")
        print(f"   - Statut: {data.get('transfert', {}).get('statut_transfert')}")
        print(f"   - Timeout: {data.get('transfert', {}).get('timeout')} secondes")
        
        # Vérifier que le transfert existe en base
        try:
            transfert = TransfertMobile.objects.get(id=transfert_id)
            print(f"OK - Transfert verifie en base de donnees")
        except TransfertMobile.DoesNotExist:
            print(f"ERREUR - Transfert {transfert_id} non trouve en base de donnees!")
            sys.exit(1)
        
        # Vérifier que la quantité a été réservée
        stock_source.refresh_from_db()
        quantite_reservee_transfert_apres = stock_source.quantite_reserver_transfert or 0
        
        if quantite_reservee_transfert_apres == quantite_reservee_transfert_avant + QUANTITE:
            print(f"OK - Quantite reservee correctement (+{QUANTITE})")
        else:
            print(f"ERREUR - Quantite reservee incorrecte!")
            print(f"   - Attendu: {quantite_reservee_transfert_avant + QUANTITE}")
            print(f"   - Obtenu: {quantite_reservee_transfert_apres}")
        
    elif response.status_code == 400:
        error_data = response.json().get('error', {})
        print(f"ERREUR - Erreur 400 - {error_data.get('message', 'Erreur inconnue')}")
        print(f"   - Code: {error_data.get('code')}")
        print(f"   - Details: {error_data.get('details')}")
        sys.exit(1)
    else:
        print(f"ERREUR - Status code inattendu: {response.status_code}")
        print(f"   Reponse: {response.json()}")
        sys.exit(1)
    
    # ÉTAPE 5: POST - Finaliser transfert (action: "finaliser")
    print(f"\n[ETAPE 5] POST - Finaliser transfert vers {EMPLACEMENT_DEST}...")
    
    # Sauvegarder l'état avant finalisation
    quantite_dispo_source_avant = stock_source.quantiter_dispo
    quantite_reservee_transfert_avant_final = stock_source.quantite_reserver_transfert or 0
    
    # Vérifier si un stock destination existe déjà
    stock_dest_existant = Stock.objects.filter(
        reference_article=article,
        reference_emplacement=emp_dest
    ).first()
    quantite_dest_avant = stock_dest_existant.quantiter_dispo if stock_dest_existant else 0
    
    response = client.post(
        '/mobile/transfert/article/',
        {
            'action': 'finaliser',
            'transfert_id': transfert_id,
            'emplacement_destination': EMPLACEMENT_DEST,
            'generer_nouveau_lpn': False
        },
        format='json'
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"OK - Transfert finalise avec succes")
        print(f"   - Statut final: {data.get('transfert', {}).get('statut_transfert')}")
        
        # Vérifier que le transfert a été mis à jour en base
        transfert.refresh_from_db()
        if transfert.statut_transfert == 'Transferer':
            print(f"OK - Transfert mis a jour en base - Statut: {transfert.statut_transfert}")
        else:
            print(f"ERREUR - Statut transfert incorrect: {transfert.statut_transfert}")
        
        # Vérifier que la réservation a été libérée
        stock_source.refresh_from_db()
        quantite_reservee_transfert_apres_final = stock_source.quantite_reserver_transfert or 0
        
        if quantite_reservee_transfert_apres_final == quantite_reservee_transfert_avant_final - QUANTITE:
            print(f"OK - Reservation liberee correctement (-{QUANTITE})")
        else:
            print(f"ERREUR - Reservation non liberee correctement!")
        
        # Vérifier que le stock source a été diminué
        quantite_dispo_source_apres = stock_source.quantiter_dispo
        if quantite_dispo_source_apres == quantite_dispo_source_avant - QUANTITE:
            print(f"OK - Stock source diminue correctement (-{QUANTITE})")
        else:
            print(f"ERREUR - Stock source non diminue correctement!")
        
        # Vérifier que le stock destination a été créé ou augmenté
        stock_dest = Stock.objects.filter(
            reference_article=article,
            reference_emplacement=emp_dest
        ).first()
        
        if stock_dest:
            quantite_dest_apres = stock_dest.quantiter_dispo
            if quantite_dest_apres == quantite_dest_avant + QUANTITE:
                print(f"OK - Stock destination cree/augmente correctement (+{QUANTITE})")
            else:
                print(f"ERREUR - Stock destination non augmente correctement!")
        else:
            print(f"ERREUR - Stock destination non trouve!")
        
    elif response.status_code == 400:
        error_data = response.json().get('error', {})
        print(f"ERREUR - Erreur 400 - {error_data.get('message', 'Erreur inconnue')}")
        print(f"   - Code: {error_data.get('code')}")
        print(f"   - Details: {error_data.get('details')}")
        print(f"\nINFO - Pour annuler le transfert, utilisez:")
        print(f"   POST /mobile/transfert/annuler-mobile/{transfert_id}/")
        sys.exit(1)
    else:
        print(f"ERREUR - Status code inattendu: {response.status_code}")
        print(f"   Reponse: {response.json()}")
        sys.exit(1)
    
    # ÉTAPE 6: Vérification finale
    print(f"\n[ETAPE 6] Verification finale de l'etat du systeme...")
    
    transfert.refresh_from_db()
    stock_source.refresh_from_db()
    stock_dest.refresh_from_db()
    
    print(f"\nRESUME - Etat final:")
    print(f"   - Transfert ID: {transfert.id}")
    print(f"   - Transfert statut: {transfert.statut_transfert}")
    print(f"   - Stock source ({emp_source.reference_emplacement}): {stock_source.quantiter_dispo}")
    print(f"   - Stock destination ({emp_dest.reference_emplacement}): {stock_dest.quantiter_dispo}")
    
    # Vérifier la cohérence globale
    total_stock = stock_source.quantiter_dispo + stock_dest.quantiter_dispo
    total_attendu = quantite_dispo_avant
    
    if total_stock == total_attendu:
        print(f"OK - Total stock conserve: {total_stock} = {total_attendu}")
    else:
        print(f"ERREUR - Total stock non conserve!")
        print(f"   - Attendu: {total_attendu}")
        print(f"   - Obtenu: {total_stock}")
    
    print("\n" + "=" * 60)
    print("TEST TERMINE AVEC SUCCES")
    print("=" * 60)
    
except Exception as e:
    print("\n" + "=" * 60)
    print("ERREUR LORS DU TEST")
    print("=" * 60)
    print(f"Erreur: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

