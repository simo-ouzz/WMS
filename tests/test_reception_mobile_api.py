"""
Script de test pour les APIs du module Réception Mobile
Teste tous les scénarios : authentification, réceptions, articles, transactions, etc.
"""

import requests
import json
from typing import Dict, Optional, List
from datetime import datetime


class ReceptionMobileAPITester:
    """Classe pour tester les APIs du module Réception Mobile"""
    
    def __init__(self, base_url: str = "http://localhost:8000/api/mobile", username: str = None, password: str = None):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.access_token = None
        self.refresh_token = None
        self.session = requests.Session()
        
    def print_section(self, title: str):
        """Affiche une section de test"""
        print("\n" + "="*80)
        print(f"  {title}")
        print("="*80)
    
    def print_result(self, test_name: str, success: bool, response: requests.Response = None, message: str = ""):
        """Affiche le résultat d'un test"""
        status = "✅ SUCCÈS" if success else "❌ ÉCHEC"
        print(f"\n[{status}] {test_name}")
        if response:
            print(f"   Status Code: {response.status_code}")
            if response.status_code < 400:
                try:
                    data = response.json()
                    print(f"   Réponse: {json.dumps(data, indent=2, ensure_ascii=False)}")
                except:
                    print(f"   Réponse: {response.text[:200]}")
            else:
                try:
                    error = response.json()
                    print(f"   Erreur: {json.dumps(error, indent=2, ensure_ascii=False)}")
                except:
                    print(f"   Erreur: {response.text[:200]}")
        if message:
            print(f"   {message}")
    
    def get_headers(self) -> Dict[str, str]:
        """Retourne les headers avec authentification"""
        headers = {
            'Content-Type': 'application/json'
        }
        if self.access_token:
            headers['Authorization'] = f'Bearer {self.access_token}'
        return headers
    
    # ==================== AUTHENTIFICATION ====================
    
    def test_authentication(self) -> bool:
        """Test 1: Authentification JWT"""
        self.print_section("TEST 1: AUTHENTIFICATION JWT")
        
        if not self.username or not self.password:
            print("⚠️  Username/Password non fournis. Utilisez les paramètres du constructeur.")
            return False
        
        url = f"{self.base_url}/api/token/"
        data = {
            "username": self.username,
            "password": self.password
        }
        
        try:
            response = self.session.post(url, json=data, headers={'Content-Type': 'application/json'})
            
            if response.status_code == 200:
                tokens = response.json()
                self.access_token = tokens.get('access')
                self.refresh_token = tokens.get('refresh')
                self.print_result("Authentification", True, response, 
                                f"Token obtenu: {self.access_token[:50]}...")
                return True
            else:
                self.print_result("Authentification", False, response, 
                                "Échec de l'authentification")
                return False
        except Exception as e:
            self.print_result("Authentification", False, None, f"Exception: {str(e)}")
            return False
    
    def test_refresh_token(self) -> bool:
        """Test 2: Rafraîchissement du token"""
        self.print_section("TEST 2: RAFRAÎCHISSEMENT TOKEN")
        
        if not self.refresh_token:
            self.print_result("Refresh Token", False, None, "Aucun refresh token disponible")
            return False
        
        url = f"{self.base_url}/api/token/refresh/"
        data = {"refresh": self.refresh_token}
        
        try:
            response = self.session.post(url, json=data, headers={'Content-Type': 'application/json'})
            
            if response.status_code == 200:
                tokens = response.json()
                self.access_token = tokens.get('access')
                self.print_result("Refresh Token", True, response, "Token rafraîchi avec succès")
                return True
            else:
                self.print_result("Refresh Token", False, response)
                return False
        except Exception as e:
            self.print_result("Refresh Token", False, None, f"Exception: {str(e)}")
            return False
    
    # ==================== RÉCEPTIONS ====================
    
    def test_list_receptions(self) -> Optional[List[Dict]]:
        """Test 3: Liste des réceptions disponibles"""
        self.print_section("TEST 3: LISTE DES RÉCEPTIONS")
        
        url = f"{self.base_url}/reception-mobile/receptions/"
        
        try:
            response = self.session.get(url, headers=self.get_headers())
            
            if response.status_code == 200:
                receptions = response.json()
                self.print_result("Liste Réceptions", True, response, 
                                f"{len(receptions)} réception(s) trouvée(s)")
                return receptions
            elif response.status_code == 204:
                self.print_result("Liste Réceptions", True, response, 
                                "Aucune réception disponible (204 No Content)")
                return []
            else:
                self.print_result("Liste Réceptions", False, response)
                return None
        except Exception as e:
            self.print_result("Liste Réceptions", False, None, f"Exception: {str(e)}")
            return None
    
    def test_lancer_reception(self, reception_id: int) -> bool:
        """Test 4: Lancer une réception"""
        self.print_section(f"TEST 4: LANCER RÉCEPTION (ID: {reception_id})")
        
        url = f"{self.base_url}/reception-mobile/lancer/{reception_id}/"
        
        try:
            response = self.session.post(url, headers=self.get_headers())
            
            if response.status_code == 200:
                self.print_result("Lancer Réception", True, response)
                return True
            else:
                self.print_result("Lancer Réception", False, response)
                return False
        except Exception as e:
            self.print_result("Lancer Réception", False, None, f"Exception: {str(e)}")
            return False
    
    # ==================== ARTICLES ====================
    
    def test_list_articles(self, reception_id: int) -> Optional[List[Dict]]:
        """Test 5: Liste des articles d'une réception"""
        self.print_section(f"TEST 5: LISTE ARTICLES (Réception ID: {reception_id})")
        
        url = f"{self.base_url}/reception-mobile/articles/{reception_id}/"
        
        try:
            response = self.session.get(url, headers=self.get_headers())
            
            if response.status_code == 200:
                articles = response.json()
                self.print_result("Liste Articles", True, response, 
                                f"{len(articles)} article(s) trouvé(s)")
                return articles
            else:
                self.print_result("Liste Articles", False, response)
                return None
        except Exception as e:
            self.print_result("Liste Articles", False, None, f"Exception: {str(e)}")
            return None
    
    # ==================== TRANSACTIONS ====================
    
    def test_enregistrer_transaction(self, reception_id: int, reference_article: str, 
                                     quantite: int, statut_qualite: str, 
                                     n_lot: Optional[str] = None, 
                                     observation: Optional[str] = None) -> bool:
        """Test 6: Enregistrer une transaction de réception"""
        self.print_section(f"TEST 6: ENREGISTRER TRANSACTION")
        
        url = f"{self.base_url}/reception-mobile/enregistrer/"
        
        data = {
            "reception_id": reception_id,
            "reference_article": reference_article,
            "quantite": quantite,
            "statut_qualite": statut_qualite
        }
        
        if n_lot:
            data["n_lot"] = n_lot
        if observation:
            data["observation"] = observation
        
        try:
            response = self.session.post(url, json=data, headers=self.get_headers())
            
            if response.status_code == 200:
                result = response.json()
                self.print_result("Enregistrer Transaction", True, response)
                return True
            else:
                self.print_result("Enregistrer Transaction", False, response)
                return False
        except Exception as e:
            self.print_result("Enregistrer Transaction", False, None, f"Exception: {str(e)}")
            return False
    
    def test_transaction_conforme(self, reception_id: int, reference_article: str, 
                                  quantite: int, n_lot: Optional[str] = None) -> bool:
        """Test 7: Transaction avec statut Conforme"""
        self.print_section("TEST 7: TRANSACTION CONFORME")
        return self.test_enregistrer_transaction(
            reception_id, reference_article, quantite, "Conforme", n_lot,
            "Article conforme - Test automatique"
        )
    
    def test_transaction_non_conforme(self, reception_id: int, reference_article: str, 
                                      quantite: int, n_lot: Optional[str] = None) -> bool:
        """Test 8: Transaction avec statut Non Conforme"""
        self.print_section("TEST 8: TRANSACTION NON CONFORME")
        return self.test_enregistrer_transaction(
            reception_id, reference_article, quantite, "Non Conforme", n_lot,
            "Article non conforme - Test automatique"
        )
    
    def test_article_non_prevu(self, reception_id: int, reference_article: str, 
                               quantite: int, n_lot: Optional[str] = None) -> bool:
        """Test 9: Enregistrer un article non prévu"""
        self.print_section("TEST 9: ARTICLE NON PRÉVU")
        return self.test_enregistrer_transaction(
            reception_id, reference_article, quantite, "Conforme", n_lot,
            "Article ajouté dynamiquement - Test automatique"
        )
    
    def test_transaction_sans_lot_requis(self, reception_id: int, reference_article: str, 
                                        quantite: int) -> bool:
        """Test 10: Transaction sans n° lot (article sans traçabilité)"""
        self.print_section("TEST 10: TRANSACTION SANS N° LOT")
        return self.test_enregistrer_transaction(
            reception_id, reference_article, quantite, "Conforme", None,
            "Article sans traçabilité - Test automatique"
        )
    
    def test_transaction_lot_manquant(self, reception_id: int, reference_article: str, 
                                     quantite: int) -> bool:
        """Test 11: Transaction avec n° lot manquant (devrait échouer)"""
        self.print_section("TEST 11: TRANSACTION AVEC N° LOT MANQUANT (ATTENDU: ÉCHEC)")
        
        url = f"{self.base_url}/reception-mobile/enregistrer/"
        data = {
            "reception_id": reception_id,
            "reference_article": reference_article,
            "quantite": quantite,
            "statut_qualite": "Conforme"
            # n_lot manquant intentionnellement
        }
        
        try:
            response = self.session.post(url, json=data, headers=self.get_headers())
            
            # On s'attend à une erreur 400
            if response.status_code == 400:
                self.print_result("Transaction Lot Manquant", True, response, 
                                "Erreur attendue: n° lot requis")
                return True
            else:
                self.print_result("Transaction Lot Manquant", False, response, 
                                f"Erreur inattendue: Status {response.status_code}")
                return False
        except Exception as e:
            self.print_result("Transaction Lot Manquant", False, None, f"Exception: {str(e)}")
            return False
    
    def test_transaction_lot_invalide(self, reception_id: int, reference_article: str, 
                                     quantite: int, n_lot_attendu: str, n_lot_fourni: str) -> bool:
        """Test 12: Transaction avec n° lot invalide (devrait échouer)"""
        self.print_section("TEST 12: TRANSACTION AVEC N° LOT INVALIDE (ATTENDU: ÉCHEC)")
        
        url = f"{self.base_url}/reception-mobile/enregistrer/"
        data = {
            "reception_id": reception_id,
            "reference_article": reference_article,
            "quantite": quantite,
            "statut_qualite": "Conforme",
            "n_lot": n_lot_fourni  # Lot incorrect
        }
        
        try:
            response = self.session.post(url, json=data, headers=self.get_headers())
            
            # On s'attend à une erreur 400
            if response.status_code == 400:
                self.print_result("Transaction Lot Invalide", True, response, 
                                f"Erreur attendue: n° lot invalide (Attendu: {n_lot_attendu}, Reçu: {n_lot_fourni})")
                return True
            else:
                self.print_result("Transaction Lot Invalide", False, response, 
                                f"Erreur inattendue: Status {response.status_code}")
                return False
        except Exception as e:
            self.print_result("Transaction Lot Invalide", False, None, f"Exception: {str(e)}")
            return False
    
    def test_historique_transactions(self, ligne_id: int) -> Optional[List[Dict]]:
        """Test 13: Historique des transactions d'une ligne"""
        self.print_section(f"TEST 13: HISTORIQUE TRANSACTIONS (Ligne ID: {ligne_id})")
        
        url = f"{self.base_url}/reception-mobile/transactions/{ligne_id}/"
        
        try:
            response = self.session.get(url, headers=self.get_headers())
            
            if response.status_code == 200:
                transactions = response.json()
                self.print_result("Historique Transactions", True, response, 
                                f"{len(transactions)} transaction(s) trouvée(s)")
                return transactions
            else:
                self.print_result("Historique Transactions", False, response)
                return None
        except Exception as e:
            self.print_result("Historique Transactions", False, None, f"Exception: {str(e)}")
            return None
    
    # ==================== CLÔTURE ====================
    
    def test_cloturer_ligne(self, ligne_id: int) -> bool:
        """Test 14: Clôturer une ligne"""
        self.print_section(f"TEST 14: CLÔTURER LIGNE (ID: {ligne_id})")
        
        url = f"{self.base_url}/reception-mobile/cloturer_ligne/{ligne_id}/"
        
        try:
            response = self.session.post(url, headers=self.get_headers())
            
            if response.status_code == 200:
                self.print_result("Clôturer Ligne", True, response)
                return True
            else:
                self.print_result("Clôturer Ligne", False, response)
                return False
        except Exception as e:
            self.print_result("Clôturer Ligne", False, None, f"Exception: {str(e)}")
            return False
    
    def test_cloturer_reception(self, reception_id: int) -> bool:
        """Test 15: Clôturer une réception complète"""
        self.print_section(f"TEST 15: CLÔTURER RÉCEPTION (ID: {reception_id})")
        
        url = f"{self.base_url}/reception-mobile/cloturer/{reception_id}/"
        
        try:
            response = self.session.post(url, headers=self.get_headers())
            
            if response.status_code == 200:
                self.print_result("Clôturer Réception", True, response)
                return True
            else:
                self.print_result("Clôturer Réception", False, response)
                return False
        except Exception as e:
            self.print_result("Clôturer Réception", False, None, f"Exception: {str(e)}")
            return False
    
    # ==================== SCÉNARIOS COMPLETS ====================
    
    def run_scenario_complet(self, reception_id: int = None, 
                            reference_article: str = "ART-0001",
                            quantite_test: int = 10,
                            n_lot_test: str = "LOT-TEST-001"):
        """Exécute un scénario complet de test"""
        self.print_section("SCÉNARIO COMPLET DE TEST")
        
        results = {
            "authentification": False,
            "liste_receptions": False,
            "lancer_reception": False,
            "liste_articles": False,
            "transactions": []
        }
        
        # 1. Authentification
        if not self.test_authentication():
            print("\n❌ Échec de l'authentification. Arrêt des tests.")
            return results
        results["authentification"] = True
        
        # 2. Liste des réceptions
        receptions = self.test_list_receptions()
        if receptions is None:
            print("\n❌ Impossible de récupérer les réceptions. Arrêt des tests.")
            return results
        
        if not receptions:
            print("\n⚠️  Aucune réception disponible. Les tests suivants nécessitent une réception.")
            return results
        
        results["liste_receptions"] = True
        
        # Utiliser la première réception si aucune n'est fournie
        if not reception_id:
            reception_id = receptions[0]['id']
            print(f"\n📋 Utilisation de la réception ID: {reception_id}")
        
        # 3. Lancer la réception (si nécessaire)
        # Note: Cette étape peut être optionnelle selon le statut
        # results["lancer_reception"] = self.test_lancer_reception(reception_id)
        
        # 4. Liste des articles
        articles = self.test_list_articles(reception_id)
        if articles is None:
            print("\n❌ Impossible de récupérer les articles. Arrêt des tests.")
            return results
        
        if not articles:
            print("\n⚠️  Aucun article disponible. Les tests suivants nécessitent des articles.")
            return results
        
        results["liste_articles"] = True
        
        # Utiliser le premier article pour les tests
        first_article = articles[0]
        article_ref = first_article.get('referenceArticle', {}).get('reference_article', reference_article)
        ligne_id = first_article.get('id')
        n_lot_requis = first_article.get('nLotRequis', False)
        n_lot_article = first_article.get('nLot')
        
        print(f"\n📦 Article sélectionné: {article_ref}")
        print(f"   Ligne ID: {ligne_id}")
        print(f"   N° Lot requis: {n_lot_requis}")
        print(f"   N° Lot prévu: {n_lot_article}")
        
        # 5. Tests de transactions
        transaction_tests = []
        
        # Transaction conforme
        if n_lot_requis and n_lot_article:
            success = self.test_transaction_conforme(
                reception_id, article_ref, quantite_test, n_lot_article
            )
        else:
            success = self.test_transaction_conforme(
                reception_id, article_ref, quantite_test, None
            )
        transaction_tests.append(("Transaction Conforme", success))
        
        # Transaction non conforme
        if n_lot_requis and n_lot_article:
            success = self.test_transaction_non_conforme(
                reception_id, article_ref, quantite_test, n_lot_article
            )
        else:
            success = self.test_transaction_non_conforme(
                reception_id, article_ref, quantite_test, None
            )
        transaction_tests.append(("Transaction Non Conforme", success))
        
        # Historique des transactions
        if ligne_id:
            transactions = self.test_historique_transactions(ligne_id)
            transaction_tests.append(("Historique Transactions", transactions is not None))
        
        results["transactions"] = transaction_tests
        
        # Résumé
        self.print_section("RÉSUMÉ DES TESTS")
        print(f"✅ Authentification: {results['authentification']}")
        print(f"✅ Liste Réceptions: {results['liste_receptions']}")
        print(f"✅ Liste Articles: {results['liste_articles']}")
        print(f"\n📊 Transactions:")
        for test_name, success in transaction_tests:
            status = "✅" if success else "❌"
            print(f"   {status} {test_name}")
        
        return results


def main():
    """Fonction principale pour exécuter les tests"""
    print("\n" + "="*80)
    print("  TESTS API MODULE RÉCEPTION MOBILE")
    print("="*80)
    
    # Configuration (identique aux tests numéro de série)
    BASE_URL = "http://localhost:8000/mobile"
    USERNAME = "userpda"
    PASSWORD = "Adminadmin@2026"
    
    # Créer le testeur
    tester = ReceptionMobileAPITester(
        base_url=BASE_URL,
        username=USERNAME,
        password=PASSWORD
    )
    
    # Exécuter le scénario complet
    tester.run_scenario_complet(
        reception_id=None,  # None = utiliser la première réception disponible
        reference_article="ART-0001",  # À adapter selon vos données
        quantite_test=10,
        n_lot_test="LOT-TEST-001"
    )
    
    print("\n" + "="*80)
    print("  FIN DES TESTS")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()

