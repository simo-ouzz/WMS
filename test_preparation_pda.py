# -*- coding: utf-8 -*-
"""
Script de test complet pour simuler le flux PDA de preparation
Simule ce que la PDA enverrait lors de la preparation d'une ligne

Usage: python manage.py shell
Puis: exec(open('test_preparation_pda.py', encoding='utf-8').read())
"""

# Dans le shell Django, les imports sont déjà disponibles
# Pas besoin de django.setup() car Django est déjà configuré
from mobile.models import Detail_commandeMobile, CommandeMobile
from master.models import Article, Emplacement
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from commande.models import Preparation

try:
    print("=" * 60)
    print("TEST COMPLET - SIMULATION PDA PREPARATION")
    print("=" * 60)
    
    # Configuration
    COMMANDE_ID = 13  # ID de la commande à tester (None pour utiliser la première disponible)
    TASK_ID = 31  # ID de la tâche à tester (None pour utiliser la première disponible de la commande)
    QUANTITE_PREPARER = 10  # Quantité préparée pour le test
    USERNAME = 'userpda'  # Nom d'utilisateur PDA
    PASSWORD = 'Adminadmin@2025'  # Mot de passe

    # ÉTAPE 1: Authentification JWT (première étape)
    print("\n[ETAPE 1] Authentification JWT...")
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
        print("   Veuillez creer l'utilisateur manuellement avant de lancer le test.")
        raise Exception(f"Utilisateur '{USERNAME}' introuvable. Veuillez le creer manuellement.")

    # ÉTAPE 2: Lister les commandes disponibles
    print("\n[ETAPE 2] Liste des commandes disponibles...")
    commande_id = COMMANDE_ID
    try:
        # Utiliser le chemin direct avec le préfixe mobile
        response = client.get('/mobile/commandes/', HTTP_HOST='127.0.0.1')
        if response.status_code == 200:
            commandes = response.json()
            print(f"OK - {len(commandes)} commande(s) trouvee(s)")
            for cmd in commandes[:10]:  # Afficher les 10 premières
                print(f"   - ID: {cmd.get('id')}, Ref: {cmd.get('referenceCommande')}, Statut: {cmd.get('statutCommande')}")
            
            # Si COMMANDE_ID n'est pas spécifié, utiliser la première commande
            if not commande_id and commandes:
                commande_id = commandes[0].get('id')
                print(f"\n   Utilisation de la premiere commande disponible: ID {commande_id}")
            elif commande_id:
                # Vérifier que la commande existe dans la liste
                cmd_found = any(cmd.get('id') == commande_id for cmd in commandes)
                if cmd_found:
                    print(f"\n   Commande selectionnee: ID {commande_id}")
                else:
                    print(f"\n   ATTENTION: La commande ID {commande_id} n'est pas dans la liste disponible")
                    if commandes:
                        commande_id = commandes[0].get('id')
                        print(f"   Utilisation de la premiere commande disponible: ID {commande_id}")
        elif response.status_code == 204:
            print("AUCUNE COMMANDE DISPONIBLE")
            raise Exception("Aucune commande disponible pour le test")
        else:
            print(f"ERREUR: {response.status_code}")
            try:
                print(f"   Contenu: {response.content[:200]}")
            except:
                pass
            raise Exception(f"Erreur lors de la recuperation des commandes: {response.status_code}")
    except Exception as e:
        print(f"ERREUR lors de l'appel API: {e}")
        raise Exception(f"Impossible de lister les commandes: {e}")
    
    if not commande_id:
        raise Exception("Aucune commande disponible pour le test")

    # ÉTAPE 3: Lister les détails de la commande (nécessite COMMANDE_ID)
    print(f"\n[ETAPE 3] Liste des details de la commande (ID: {commande_id})...")
    detail = None
    try:
        if not commande_id:
            raise Exception("ID de commande requis pour lister les details")
        
        response = client.get(f'/mobile/Detailcommandes/{commande_id}/', HTTP_HOST='127.0.0.1')
        if response.status_code == 200:
            details = response.json()
            print(f"OK - {len(details)} detail(s) trouve(s)")
            for det in details:
                print(f"   - ID: {det.get('id')}, Article: {det.get('referenceArticle')}, Statut: {det.get('statutDetailCommande')}")
                if TASK_ID and det.get('id') == TASK_ID:
                    print("      >>> TACHE DE TEST TROUVEE <<<")
                    print(f"         - Emplacement: {det.get('referenceEmplacement')}")
                    print(f"         - Quantite a preparer: {det.get('quantiteAPreparer')}")
                    print(f"         - Quantite preparee: {det.get('quantitePreparer')}")
            
            # Si TASK_ID n'était pas spécifié, utiliser la première tâche
            if not TASK_ID and details:
                TASK_ID = details[0].get('id')
                print(f"\n   Utilisation de la premiere tache disponible: ID {TASK_ID}")
            elif TASK_ID:
                # Vérifier que la tâche existe dans la liste
                task_found = any(det.get('id') == TASK_ID for det in details)
                if not task_found:
                    print(f"\n   ATTENTION: La tache ID {TASK_ID} n'est pas dans la liste des details")
                    if details:
                        TASK_ID = details[0].get('id')
                        print(f"   Utilisation de la premiere tache disponible: ID {TASK_ID}")
        elif response.status_code == 204:
            print("AUCUN DETAIL DISPONIBLE")
            raise Exception(f"Aucun detail disponible pour la commande ID {commande_id}")
        else:
            print(f"ERREUR: {response.status_code}")
            try:
                print(f"   Contenu: {response.content[:200]}")
            except:
                pass
            raise Exception(f"Erreur lors de la recuperation des details: {response.status_code}")
    except Exception as e:
        print(f"ERREUR lors de l'appel API: {e}")
        raise Exception(f"Impossible de recuperer les details de la commande: {e}")

    # Récupérer l'objet detail
    if not TASK_ID:
        raise Exception("Aucune tache trouvee pour le test")
    
    try:
        detail = Detail_commandeMobile.objects.get(id=TASK_ID)
    except Detail_commandeMobile.DoesNotExist:
        raise Exception(f"Tache avec l'ID {TASK_ID} introuvable dans la base de donnees.")
    
    print(f"\n   Tache selectionnee pour le test:")
    print(f"      - ID: {detail.id}")
    print(f"      - Commande: {detail.commande.reference_commande}")
    print(f"      - Article: {detail.reference_article.reference_article if detail.reference_article else 'None'}")
    print(f"      - Emplacement: {detail.reference_emplacement.reference_emplacement if detail.reference_emplacement else 'None'}")
    print(f"      - Quantite a preparer: {detail.quantite_a_preparer}")
    print(f"      - Quantite preparee: {detail.quantite_preparer}")
    print(f"      - Statut: {detail.statut_detail_commande}")
    
    # Vérifier l'état initial de Preparation avant la validation
    print(f"\n[VERIFICATION] Etat initial de Preparation avant validation...")
    try:
        prep_initial = Preparation.objects.filter(
            reference_commande__n_commande=detail.commande.reference_commande,
            reference_detail_commande__reference_article=detail.reference_article,
            reference_emplacement=detail.reference_emplacement
        ).first()
        
        if prep_initial:
            print("OK - Preparation trouvee avant validation:")
            print(f"   - ID: {prep_initial.id}")
            print(f"   - Statut: {prep_initial.statut_preparation}")
            print(f"   - Quantite prevue: {prep_initial.quantite_prevue}")
            print(f"   - Quantite preparee: {prep_initial.quantite_preparer}")
            print(f"   - Ecart: {prep_initial.ecart}")
        else:
            print("[ATTENTION] Aucune Preparation trouvee avant validation")
            print(f"   Criteres de recherche:")
            print(f"      - reference_commande.n_commande: {detail.commande.reference_commande}")
            print(f"      - reference_detail_commande.reference_article: {detail.reference_article.reference_article if detail.reference_article else 'None'}")
            print(f"      - reference_emplacement: {detail.reference_emplacement.reference_emplacement if detail.reference_emplacement else 'None'}")
    except Exception as e:
        print(f"ERREUR lors de la verification initiale: {e}")

    # ÉTAPE 4: Opérations de préparation
    print(f"\n[ETAPE 4] Operations de preparation pour la tache (ID: {TASK_ID})...")
    detail.refresh_from_db()
    print(f"   Statut actuel: {detail.statut_detail_commande}")
    print(f"   Quantite a preparer: {detail.quantite_a_preparer}")
    print(f"   Quantite preparee actuelle: {detail.quantite_preparer}")
    print(f"   Quantite preparee pour le test: {QUANTITE_PREPARER}")
    
    if detail.statut_detail_commande in ['En attente', None]:
        print("   La tache est en attente, pret pour le demarrage")
    elif detail.statut_detail_commande == 'En cours':
        print("   La tache est deja en cours")
    else:
        print(f"   ATTENTION - La tache est en statut: {detail.statut_detail_commande}")

    # ÉTAPE 4.1: Démarrer la tâche (si elle est en 'En attente')
    if detail.statut_detail_commande in ['En attente', None]:
        print(f"\n[ETAPE 4.1] Demarrage de la tache via l'API (ID: {TASK_ID})...")
        try:
            response = client.post(
                f'/mobile/preparation/demarrer/{TASK_ID}/',
                format='json',
                HTTP_HOST='127.0.0.1'
            )
            
            if response.status_code == 200:
                result = response.json()
                print("OK - Tache demarree avec succes!")
                print(f"   Reponse: {result}")
                
                # Vérifier l'état après démarrage
                detail.refresh_from_db()
                detail.commande.refresh_from_db()
                print("\nETAT APRES DEMARRAGE:")
                print(f"   - Detail_commandeMobile statut: {detail.statut_detail_commande}")
                print(f"   - CommandeMobile statut: {detail.commande.statut_commande}")
                try:
                    date_en_cours = detail.date_statut_en_cours
                    print(f"   - Date statut en cours: {date_en_cours}")
                except AttributeError:
                    print(f"   - Date statut en cours: (champ non disponible)")
                print(f"   - User PDA: {detail.user_pda.username if detail.user_pda else 'None'}")
                
                # Vérifier la transition
                if detail.statut_detail_commande != 'En cours':
                    print(f"   [ERREUR] Le statut devrait etre 'En cours' mais est '{detail.statut_detail_commande}'")
                else:
                    print(f"   [OK] Transition 'En attente' → 'En cours' reussie")
                
                # Vérifier la synchronisation CommandeMobile
                if detail.commande.statut_commande not in ('En attente', 'En cours'):
                    print(f"   [ATTENTION] CommandeMobile statut: {detail.commande.statut_commande}")
                else:
                    print(f"   [OK] CommandeMobile synchronisee: {detail.commande.statut_commande}")
            else:
                print(f"ERREUR lors du demarrage: {response.status_code}")
                try:
                    result = response.json()
                    print(f"   Reponse: {result}")
                except:
                    print(f"   Contenu (non-JSON): {response.content[:200]}")
                raise Exception(f"Erreur lors du demarrage de la tache: {response.status_code}")
        except Exception as e:
            print(f"ERREUR lors de l'appel API de demarrage: {e}")
            import traceback
            traceback.print_exc()
            raise
    else:
        print(f"\n[ETAPE 4.1] SKIP - La tache est deja en statut '{detail.statut_detail_commande}', pas besoin de demarrer")

    # ÉTAPE 4.2: Valider/Préparer la tâche via l'API (opération de préparation finale)
    print(f"\n[ETAPE 4.2] Validation/Preparation de la tache via l'API (ID: {TASK_ID})...")
    try:
        # Utiliser le chemin direct avec le préfixe mobile
        response = client.post(
            f'/mobile/preparation/valider/{TASK_ID}/',
            data={'quantite_preparer': QUANTITE_PREPARER},
            format='json',
            HTTP_HOST='127.0.0.1'
        )

        if response.status_code == 200:
            result = response.json()
            print("OK - Tache validee/preparee avec succes!")
            print(f"   Reponse: {result}")
            
            # Vérifier l'état final
            detail.refresh_from_db()
            print("\nETAT FINAL DE LA TACHE:")
            print(f"   - ID: {detail.id}")
            print(f"   - Statut: {detail.statut_detail_commande}")
            print(f"   - Quantite a preparer: {detail.quantite_a_preparer}")
            print(f"   - Quantite preparee: {detail.quantite_preparer}")
            # Gérer le cas où le champ date_statut_preparer n'existe pas encore (avant migration)
            try:
                date_preparer = detail.date_statut_preparer
                print(f"   - Date preparer: {date_preparer}")
            except AttributeError:
                print(f"   - Date preparer: (champ non disponible - migration necessaire)")
            print(f"   - User PDA: {detail.user_pda.username if detail.user_pda else 'None'}")
            
            # Vérifier l'état de la commande
            detail.commande.refresh_from_db()
            print("\nETAT DE LA COMMANDE:")
            print(f"   - ID: {detail.commande.id}")
            print(f"   - Reference: {detail.commande.reference_commande}")
            print(f"   - Statut: {detail.commande.statut_commande}")
            
            # Vérifier la synchronisation avec Preparation
            print("\n[VERIFICATION] Synchronisation avec Preparation...")
            try:
                preparation = Preparation.objects.filter(
                    reference_commande__n_commande=detail.commande.reference_commande,
                    reference_detail_commande__reference_article=detail.reference_article,
                    reference_emplacement=detail.reference_emplacement
                ).first()
                
                if preparation:
                    print("OK - Preparation trouvee!")
                    print("\nETAT DE LA PREPARATION:")
                    print(f"   - ID: {preparation.id}")
                    print(f"   - Statut: {preparation.statut_preparation}")
                    print(f"   - Quantite prevue: {preparation.quantite_prevue}")
                    print(f"   - Quantite preparee: {preparation.quantite_preparer}")
                    print(f"   - Ecart: {preparation.ecart}")
                    try:
                        date_preparer = preparation.date_statut_preparer
                        print(f"   - Date preparer: {date_preparer}")
                    except AttributeError:
                        print(f"   - Date preparer: (champ non disponible)")
                    
                    # Vérifier la synchronisation
                    print("\n[VERIFICATION] Comparaison Detail_commandeMobile <-> Preparation:")
                    sync_ok = True
                    
                    if detail.quantite_preparer != preparation.quantite_preparer:
                        print(f"   [ERREUR] quantite_preparer non synchronisee!")
                        print(f"      Detail_commandeMobile: {detail.quantite_preparer}")
                        print(f"      Preparation: {preparation.quantite_preparer}")
                        sync_ok = False
                    else:
                        print(f"   [OK] quantite_preparer synchronisee: {detail.quantite_preparer}")
                    
                    if preparation.statut_preparation != 'PREPARER':
                        print(f"   [ERREUR] statut_preparation non synchronise!")
                        print(f"      Attendu: PREPARER")
                        print(f"      Actuel: {preparation.statut_preparation}")
                        sync_ok = False
                    else:
                        print(f"   [OK] statut_preparation synchronise: PREPARER")
                    
                    expected_ecart = detail.quantite_preparer - preparation.quantite_prevue
                    if preparation.ecart != expected_ecart:
                        print(f"   [ERREUR] ecart non synchronise!")
                        print(f"      Attendu: {expected_ecart} (quantite_preparer - quantite_prevue)")
                        print(f"      Actuel: {preparation.ecart}")
                        sync_ok = False
                    else:
                        print(f"   [OK] ecart synchronise: {preparation.ecart}")
                    
                    # Vérifier la synchronisation des statuts via la machine à états
                    print("\n[VERIFICATION] Machine a etats - Transitions de statut:")
                    from mobile.utils import StatutMapping
                    
                    # Vérifier que Detail_commandeMobile → Preparation est cohérent
                    is_consistent, errors = StatutMapping.validate_sync_consistency(detail, preparation)
                    if is_consistent:
                        print("   [OK] Cohérence Detail_commandeMobile ↔ Preparation validée")
                    else:
                        print("   [ERREUR] Incohérences détectées:")
                        for error in errors:
                            print(f"      - {error}")
                    
                    if sync_ok and is_consistent:
                        print("\n[SUCCES] SYNCHRONISATION REUSSIE - Tous les champs sont synchronises!")
                    else:
                        print("\n[ERREUR] SYNCHRONISATION ECHOUEE - Certains champs ne sont pas synchronises!")
                else:
                    print("[ERREUR] Aucune Preparation trouvee correspondant a Detail_commandeMobile")
                    print(f"   Criteres de recherche:")
                    print(f"      - reference_commande.n_commande: {detail.commande.reference_commande}")
                    print(f"      - reference_detail_commande.reference_article: {detail.reference_article.reference_article if detail.reference_article else 'None'}")
                    print(f"      - reference_emplacement: {detail.reference_emplacement.reference_emplacement if detail.reference_emplacement else 'None'}")
                    
                    # Afficher toutes les préparations de la commande pour debug
                    all_preparations = Preparation.objects.filter(
                        reference_commande__n_commande=detail.commande.reference_commande
                    )
                    print(f"\n   Preparations trouvees pour cette commande: {all_preparations.count()}")
                    for prep in all_preparations[:5]:
                        print(f"      - ID: {prep.id}, Article: {prep.reference_detail_commande.reference_article.reference_article if prep.reference_detail_commande and prep.reference_detail_commande.reference_article else 'None'}, Emplacement: {prep.reference_emplacement.reference_emplacement if prep.reference_emplacement else 'None'}, Statut: {prep.statut_preparation}")
                        
            except Exception as e:
                print(f"[ERREUR] Erreur lors de la verification de la synchronisation: {e}")
                import traceback
                traceback.print_exc()
            
        else:
            print(f"ERREUR lors de la validation/preparation: {response.status_code}")
            try:
                result = response.json()
                print(f"   Reponse: {result}")
            except:
                print(f"   Contenu (non-JSON): {response.content[:200]}")
    except Exception as e:
        print(f"ERREUR lors de l'appel API de validation/preparation: {e}")
        import traceback
        traceback.print_exc()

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
