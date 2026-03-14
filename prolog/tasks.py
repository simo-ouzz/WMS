from celery import shared_task
from django.utils.timezone import now
from interface_stock.models import InterfaceStock

@shared_task
def executer_methode():
    """ Vérifie les entrées dont l'heure actuelle correspond à `date_stock` et exécute une méthode """
    heure_actuelle = now().time()
    tables_a_traiter = InterfaceStock.objects.filter(date_stock=heure_actuelle, status=True)

    for obj in tables_a_traiter:
        obj.ma_methode()  # Exécuter la méthode
        obj.date_dernier_transfer = now()
        obj.status_dernier_transfer = True
        obj.save(update_fields=['date_dernier_transfer', 'status_dernier_transfer'])

    return f"{tables_a_traiter.count()} enregistrements traités"
