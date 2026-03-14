import os
import django
import requests
import json
import logging
from datetime import datetime
from decimal import Decimal

# Configuration de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from master.models import Compte, Magasin, Emplacement, Famille, Article, Stock, Fournisseur

# Configuration du logging
log_file = "sync_data.log"
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
)

# Fonction pour sérialiser les objets datetime et Decimal
def custom_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()  # Conversion de datetime en ISO 8601
    elif isinstance(obj, Decimal):
        return str(obj)  # Conversion de Decimal en chaîne de caractères
    raise TypeError(f"Type {type(obj)} non sérialisable")

# Fonction générique pour envoyer des données à une API
def send_data_to_api(url, data, retries=3):
    headers = {'Content-Type': 'application/json'}
    try:
        # Utilisation de custom_serializer pour gérer les types non pris en charge
        response = requests.post(url, headers=headers, data=json.dumps(data, default=custom_serializer))
        response.raise_for_status()  # Lève une exception si la réponse est une erreur HTTP
        return response.status_code, response.text
    except requests.exceptions.RequestException as e:
        logging.error(f"Erreur lors de l'envoi des données à l'API : {e}")
        if retries > 0:
            logging.info(f"Nouvelle tentative après erreur. Tentatives restantes: {retries}")
            return send_data_to_api(url, data, retries - 1)
        return None, str(e)

def sync_data():
    # Récupérer les données de chaque table depuis le projet local
    comptes_data = list(Compte.objects.values())
    magasins_data = list(Magasin.objects.values())
    emplacements_data = list(Emplacement.objects.values())
    familles_data = list(Famille.objects.values())
    articles_data = list(Article.objects.values())
    stocks_data = list(Stock.objects.values())
    fournisseurs_data = list(Fournisseur.objects.values()) 

    # URLs des API sur le projet portail
    base_url = "https://prolog-wms-portail.ma/api/"

    # Synchronisation des données pour chaque table
    tables = [
        ('Compte', comptes_data),
        ('Magasin', magasins_data),
        ('Emplacement', emplacements_data),
        ('Famille', familles_data),
        ('Article', articles_data),
        ('Stock', stocks_data),
        ('Fournisseur', fournisseurs_data)
    ]

    for table_name, table_data in tables:
        row_count = len(table_data)  # Compter le nombre de lignes dans les données
        # Log initiale avec le nombre de lignes
        logging.info(f"Début de la synchronisation des données de la table {table_name} ({row_count} lignes)...")
        print(f"Synchronisation des données de la table {table_name} ({row_count} lignes)...")

        # Envoi des données à l'API
        url = f"{base_url}sync_{table_name.lower()}/"
        status_code, message = send_data_to_api(url, {table_name.lower() + 's': table_data})
        
        if status_code == 200:
            # Log réussite avec le nombre de lignes
            # Le message de la réponse contient les counts : "sent_count" et "inserted_count"
            try:
                response_data = json.loads(message)  # Parse JSON response
                sent_count = response_data.get('sent_count', 0)
                inserted_count = response_data.get('inserted_count', 0)
                difference = sent_count - inserted_count
                
                # Log success with counts and the difference
                logging.info(f"Données de {table_name} synchronisées avec succès ({row_count} lignes).")
                logging.info(f"Envoi: {sent_count}, Insertion: {inserted_count}, Écart: {difference}")
                print(f"Données de {table_name} synchronisées avec succès ({row_count} lignes).")
                print(f"Envoi: {sent_count}, Insertion: {inserted_count}, Écart: {difference}")
            except json.JSONDecodeError:
                logging.error(f"Erreur lors du décodage de la réponse JSON pour la table {table_name}: {message}")
                print(f"Erreur lors du décodage de la réponse JSON pour la table {table_name}: {message}")
        else:
            # Log échec avec le message d'erreur
            logging.error(f"Échec de la synchronisation de {table_name}: {message}")
            print(f"Échec de la synchronisation de {table_name}: {message}")


# Lancer la synchronisation
sync_data()
