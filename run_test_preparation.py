#!/usr/bin/env python
"""
Script de test complet pour simuler le flux PDA de préparation
Simule ce que la PDA enverrait lors de la préparation d'une ligne

Usage: python run_test_preparation.py
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from mobile.models import Detail_commandeMobile, CommandeMobile
from master.models import Article, Emplacement
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

try:
    print("=" * 60)
    print("TEST COMPLET - SIMULATION PDA PREPARATION")
    print("=" * 60)
    
    # Configuration
    TASK_ID = 52  # ID de la tâche à tester
    QUANTITE_PREPARER = 10  # Quantité préparée pour le test
    USERNAME = 'userpda'  # Nom d'utilisateur PDA
    PASSWORD = 'userpda'  # Mot de passe (à adapter selon votre configuration)

    # Étape 1: Vérifier/Créer la tâche de test
    print("\n[ETAPE 1] Verification de la tache de test...")
    try:
        detail = Detail_commandeMobile.objects.get(id=TASK_ID)
        print(f"OK - Tache trouvee: ID {detail.id}")
        print(f"   - Commande: {detail.commande.reference_commande}")
        print(f"   - Article: {detail.reference_article.reference_article if detail.reference_article else 'None'}")
        print(f"   - Emplacement: {detail.reference_emplacement.reference_emplacement if detail.reference_emplacement else 'None'}")
        print(f"   - Quantite a preparer: {detail.quantite_a_preparer}")
        print(f"   - Quantite preparee: {detail.quantite_preparer}")
        print(f"   - Statut: {detail.statut_detail_commande}")
        
        # S'assurer que la tâche est en "En attente" pour le test
        if detail.statut_detail_commande not in ['En attente', 'Creer', None]:
            print(f"ATTENTION: La tache est deja en statut '{detail.statut_detail_commande}'")
            print("   Reinitialisation pour le test...")
            detail.statut_detail_commande = 'En attente'
            detail.quantite_preparer = 0
            detail.date_statut_en_attente = timezone.now()
            detail.date_statut_en_cours = None
            detail.date_statut_cloturer = None
            detail.save()
            print("   OK - Tache reinitialisee")
        
    except Detail_commandeMobile.DoesNotExist:
        print(f"ERREUR: La tache avec l'ID {TASK_ID} n'existe pas.")
        print("   Creation d'une nouvelle tache...")
        
        try:
            article = Article.objects.get(reference_article='PDATesting-02')
            emplacement = Emplacement.objects.get(reference_emplacement='EMP002')
            user_pda = User.objects.get(username=USERNAME)
            
            cmd_mobile, _ = CommandeMobile.objects.get_or_create(
                reference_commande='TEST-COMMANDE-001',
                defaults={
                    'client': 'Client Test',
                    'statut_commande': 'En attente',
                    'date_statut_en_attente': timezone.now(),
                }
            )
            
            detail = Detail_commandeMobile.objects.create(
                id=TASK_ID,
                commande=cmd_mobile,
                reference_article=article,
                reference_emplacement=emplacement,
                quantite_a_preparer=20,
                quantite_preparer=0,
                statut_detail_commande='En attente',
                user_pda=user_pda,
                date_statut_en_attente=timezone.now(),
            )
            
            print(f"OK - Tache creee avec succes: ID {detail.id}")
        except Exception as e:
            print(f"ERREUR lors de la creation: {e}")
            raise

    # Étape 2: Authentification JWT
    print("\n[ETAPE 2] Authentification JWT...")
    client = APIClient()

    try:
        user = User.objects.get(username=USERNAME)
        print(f"OK - Utilisateur trouve: {user.username}")
        
        # Créer un token JWT
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        
        # Configurer le client avec le token
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        print("OK - Token JWT genere et configure")
        
    except User.DoesNotExist:
        print(f"ERREUR: L'utilisateur '{USERNAME}' n'existe pas.")
        print("   Creation de l'utilisateur...")
        user = User.objects.create_user(
            username=USERNAME,
            password=PASSWORD,
            is_staff=True
        )
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        print("OK - Utilisateur cree et token genere")

    # Étape 3: Lister les commandes disponibles
    print("\n[ETAPE 3] Liste des commandes disponibles...")
    response = client.get('/mobile/commandes/')
    if response.status_code == 200:
        commandes = response.json()
        print(f"OK - {len(commandes)} commande(s) trouvee(s)")
        for cmd in commandes[:3]:  # Afficher les 3 premières
            print(f"   - ID: {cmd.get('id')}, Ref: {cmd.get('referenceCommande')}, Statut: {cmd.get('statutCommande')}")
    elif response.status_code == 204:
        print("AUCUNE COMMANDE DISPONIBLE")
    else:
        print(f"ERREUR: {response.status_code} - {response.json()}")

    # Étape 4: Lister les détails de la commande
    print(f"\n[ETAPE 4] Liste des details de la commande (ID: {detail.commande.id})...")
    response = client.get(f'/mobile/Detailcommandes/{detail.commande.id}/')
    if response.status_code == 200:
        details = response.json()
        print(f"OK - {len(details)} detail(s) trouve(s)")
        for det in details:
            if det.get('id') == TASK_ID:
                print("   OK - Tache de test trouvee:")
                print(f"      - ID: {det.get('id')}")
                print(f"      - Article: {det.get('referenceArticle')}")
                print(f"      - Emplacement: {det.get('referenceEmplacement')}")
                print(f"      - Quantite a preparer: {det.get('quantiteAPreparer')}")
                print(f"      - Quantite preparee: {det.get('quantitePreparer')}")
                print(f"      - Statut: {det.get('statutDetailCommande')}")
    elif response.status_code == 204:
        print("AUCUN DETAIL DISPONIBLE")
    else:
        print(f"ERREUR: {response.status_code} - {response.json()}")

    # Étape 5: Démarrer la tâche (passer de "En attente" à "En cours")
    print(f"\n[ETAPE 5] Demarrage de la tache (ID: {TASK_ID})...")
    # Note: Si l'API de démarrage n'existe pas encore, on le fait directement en base
    detail.refresh_from_db()
    if detail.statut_detail_commande in ['En attente', 'Creer', None]:
        detail.statut_detail_commande = 'En cours'
        detail.date_statut_en_cours = timezone.now()
        detail.save()
        print(f"OK - Tache demarree - Statut: {detail.statut_detail_commande}")
    else:
        print(f"ATTENTION - La tache est deja en statut: {detail.statut_detail_commande}")

    # Étape 6: Valider la préparation (mettre à jour quantite_preparer)
    print(f"\n[ETAPE 6] Validation de la preparation avec quantite_preparer = {QUANTITE_PREPARER}...")
    detail.refresh_from_db()
    detail.quantite_preparer = QUANTITE_PREPARER
    detail.save()
    print(f"OK - Quantite preparee mise a jour: {detail.quantite_preparer}")

    # Étape 7: Clôturer la tâche via l'API
    print(f"\n[ETAPE 7] Cloture de la tache via l'API (ID: {TASK_ID})...")
    response = client.post(
        f'/mobile/cloture_commande/{TASK_ID}/',
        data={'quantite_preparer': QUANTITE_PREPARER},
        format='json'
    )

    if response.status_code == 200:
        result = response.json()
        print("OK - Tache cloturee avec succes!")
        print(f"   Reponse: {result}")
        
        # Vérifier l'état final
        detail.refresh_from_db()
        print("\nETAT FINAL DE LA TACHE:")
        print(f"   - ID: {detail.id}")
        print(f"   - Statut: {detail.statut_detail_commande}")
        print(f"   - Quantite a preparer: {detail.quantite_a_preparer}")
        print(f"   - Quantite preparee: {detail.quantite_preparer}")
        print(f"   - Date cloture: {detail.date_statut_cloturer}")
        print(f"   - User PDA: {detail.user_pda.username if detail.user_pda else 'None'}")
        
        # Vérifier l'état de la commande
        detail.commande.refresh_from_db()
        print("\nETAT DE LA COMMANDE:")
        print(f"   - ID: {detail.commande.id}")
        print(f"   - Reference: {detail.commande.reference_commande}")
        print(f"   - Statut: {detail.commande.statut_commande}")
        
    else:
        print(f"ERREUR lors de la cloture: {response.status_code}")
        print(f"   Reponse: {response.json()}")

    print("\n" + "=" * 60)
    print("TEST TERMINE")
    print("=" * 60)

except Exception as e:
    import traceback
    print("\n" + "=" * 60)
    print("ERREUR LORS DU TEST")
    print("=" * 60)
    print(f"Erreur: {str(e)}")
    print("\nTraceback complet:")
    traceback.print_exc()
    print("=" * 60)
    sys.exit(1)

