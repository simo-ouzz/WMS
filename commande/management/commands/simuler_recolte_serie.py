"""
Script de simulation pour tester le processus de récolte de numéros de série
Usage: python manage.py simuler_recolte_serie CMD-2025-00038 userpda
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from commande.models import Commande, ListCommande
from mobile.models import RecolteSerieMobile, Detail_recolteSerieMobile
from master.models import NumeroSerie
from django.contrib.auth import get_user_model
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Simule le processus complet de récolte de numéros de série pour une commande'

    def add_arguments(self, parser):
        parser.add_argument('n_commande', type=str, help='Numéro de commande (ex: CMD-2025-00038)')
        parser.add_argument('username', type=str, help='Nom d\'utilisateur PDA (ex: userpda)')

    def handle(self, *args, **options):
        n_commande = options['n_commande']
        username = options['username']
        
        self.stdout.write(self.style.SUCCESS(f'\n=== SIMULATION RÉCOLTE NUMÉROS DE SÉRIE ==='))
        self.stdout.write(f'Commande: {n_commande}')
        self.stdout.write(f'Utilisateur PDA: {username}\n')
        
        # ÉTAPE 1: Vérifier la commande
        self.stdout.write(self.style.WARNING('ÉTAPE 1: Vérification de la commande...'))
        try:
            commande = Commande.objects.get(n_commande=n_commande)
        except Commande.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'❌ Commande {n_commande} introuvable'))
            return
        
        self.stdout.write(f'✅ Commande trouvée: ID={commande.id}, Statut={commande.statut_commande}')
        
        if commande.statut_commande != 'Preparer':
            self.stdout.write(self.style.ERROR(f'❌ La commande doit être en statut "Preparer" (actuel: {commande.statut_commande})'))
            return
        
        # ÉTAPE 2: Vérifier l'utilisateur PDA
        self.stdout.write(self.style.WARNING('\nÉTAPE 2: Vérification de l\'utilisateur PDA...'))
        try:
            user_pda = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'❌ Utilisateur {username} introuvable'))
            return
        
        self.stdout.write(f'✅ Utilisateur trouvé: ID={user_pda.id}, Username={user_pda.username}')
        
        # ÉTAPE 3: Vérifier les articles nécessitant récolte série
        self.stdout.write(self.style.WARNING('\nÉTAPE 3: Vérification des articles nécessitant récolte série...'))
        list_commandes_serie = ListCommande.objects.filter(
            reference_commande=commande,
            statut_article='Preparer',
            reference_article__n_serie=True
        ).select_related('reference_article')
        
        if not list_commandes_serie.exists():
            self.stdout.write(self.style.ERROR('❌ Aucune ligne de commande ne nécessite de récolte de numéros de série'))
            return
        
        self.stdout.write(f'✅ {list_commandes_serie.count()} article(s) nécessitant récolte série:')
        for lc in list_commandes_serie:
            self.stdout.write(f'   - {lc.reference_article.reference_article} (Qté: {lc.quantite_preparer or 0}, Lot: {lc.nlot or "N/A"})')
        
        # ÉTAPE 4: Lancer la récolte série sur PDA
        self.stdout.write(self.style.WARNING('\nÉTAPE 4: Lancement de la récolte série sur PDA...'))
        
        with transaction.atomic():
            # Créer l'en-tête RecolteSerieMobile
            recolte_serie, created = RecolteSerieMobile.objects.get_or_create(
                reference_commande=commande.n_commande,
                defaults={
                    'commande_web': commande,
                    'client': str(getattr(commande.client, 'nom_fournisseur', '') or ''),
                    'statut_recolte': 'En attente',
                    'date_statut_en_attente': timezone.now()
                }
            )
            
            if created:
                self.stdout.write(f'✅ RecolteSerieMobile créée: ID={recolte_serie.id}, Statut={recolte_serie.statut_recolte}')
            else:
                self.stdout.write(f'ℹ️  RecolteSerieMobile existe déjà: ID={recolte_serie.id}, Statut={recolte_serie.statut_recolte}')
                if recolte_serie.statut_recolte == 'Cloturer':
                    self.stdout.write(self.style.ERROR('❌ La récolte série est déjà clôturée'))
                    return
            
            # Créer les tâches Detail_recolteSerieMobile
            tasks_created = 0
            tasks_existing = 0
            
            for list_commande in list_commandes_serie:
                detail_recolte, created = Detail_recolteSerieMobile.objects.get_or_create(
                    recolte_serie=recolte_serie,
                    list_commande=list_commande,
                    defaults={
                        'reference_article': list_commande.reference_article,
                        'quantite_a_recolter': list_commande.quantite_preparer or 0,
                        'quantite_recoltee': 0,
                        'n_lot': list_commande.nlot if hasattr(list_commande, 'nlot') and list_commande.nlot else None,
                        'statut_recolte': 'En attente',
                        'date_statut_en_attente': timezone.now(),
                        'user_pda': user_pda
                    }
                )
                
                if created:
                    tasks_created += 1
                    self.stdout.write(f'✅ Tâche créée: ID={detail_recolte.id}, Article={list_commande.reference_article.reference_article}, Qté={detail_recolte.quantite_a_recolter}')
                else:
                    tasks_existing += 1
                    self.stdout.write(f'ℹ️  Tâche existe déjà: ID={detail_recolte.id}, Article={list_commande.reference_article.reference_article}, Statut={detail_recolte.statut_recolte}')
                    # Mettre à jour l'utilisateur si nécessaire
                    if not detail_recolte.user_pda:
                        detail_recolte.user_pda = user_pda
                        detail_recolte.save(update_fields=['user_pda'])
            
            self.stdout.write(f'\n✅ {tasks_created} tâche(s) créée(s), {tasks_existing} tâche(s) existante(s)')
        
        # ÉTAPE 5: Simuler le scan de numéros de série
        self.stdout.write(self.style.WARNING('\nÉTAPE 5: Simulation du scan de numéros de série...'))
        
        # Récupérer toutes les tâches en attente
        taches = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            statut_recolte='En attente'
        ).select_related('reference_article', 'list_commande')
        
        total_scans = 0
        
        for tache in taches:
            self.stdout.write(f'\n📦 Article: {tache.reference_article.reference_article}')
            self.stdout.write(f'   Quantité à récolter: {tache.quantite_a_recolter}')
            self.stdout.write(f'   Lot: {tache.n_lot or "N/A"}')
            
            quantite_a_scanner = tache.quantite_a_recolter or 0
            
            with transaction.atomic():
                for i in range(1, quantite_a_scanner + 1):
                    # Générer un numéro de série unique
                    numero_serie = f"{tache.reference_article.reference_article}-{commande.n_commande}-{tache.id}-{i:03d}"
                    
                    # Vérifier l'unicité sur la commande
                    serie_existante = NumeroSerie.objects.filter(
                        numero_serie=numero_serie,
                        commande_preparee=commande
                    ).first()
                    
                    if serie_existante:
                        self.stdout.write(f'   ⚠️  Numéro de série {numero_serie} déjà existant, skip')
                        continue
                    
                    # Créer le numéro de série
                    serie = NumeroSerie.objects.create(
                        numero_serie=numero_serie,
                        reference_article=tache.reference_article,
                        commande_preparee=commande,
                        list_commande=tache.list_commande,
                        detail_recolte_serie_mobile=tache,
                        n_lot=tache.n_lot,
                        user_creation=user_pda
                    )
                    
                    # Mettre à jour la tâche
                    tache.quantite_recoltee = (tache.quantite_recoltee or 0) + 1
                    tache.save(update_fields=['quantite_recoltee'])
                    
                    # Changer le statut de RecolteSerieMobile de "En attente" à "En cours" après le premier scan
                    if recolte_serie.statut_recolte == 'En attente':
                        recolte_serie.statut_recolte = 'En cours'
                        recolte_serie.date_statut_en_cours = timezone.now()
                        recolte_serie.save(update_fields=['statut_recolte', 'date_statut_en_cours'])
                        self.stdout.write(f'   ✅ Statut RecolteSerieMobile changé: En attente → En cours')
                    
                    total_scans += 1
                    self.stdout.write(f'   ✅ Scan {i}/{quantite_a_scanner}: {numero_serie}')
                    
                    # Afficher le compte à rebours
                    reste = tache.quantite_a_recolter - tache.quantite_recoltee
                    self.stdout.write(f'      Compte à rebours: {tache.quantite_recoltee}/{tache.quantite_a_recolter} (Reste: {reste})')
        
        self.stdout.write(f'\n✅ {total_scans} numéro(s) de série scanné(s) au total')
        
        # ÉTAPE 6: Valider les tâches
        self.stdout.write(self.style.WARNING('\nÉTAPE 6: Validation des tâches...'))
        
        taches_a_valider = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            statut_recolte='En attente'
        ).select_related('reference_article')
        
        for tache in taches_a_valider:
            if tache.quantite_recoltee < tache.quantite_a_recolter:
                self.stdout.write(self.style.ERROR(f'❌ Tâche {tache.id} incomplète: {tache.quantite_recoltee}/{tache.quantite_a_recolter}'))
                continue
            
            with transaction.atomic():
                tache.statut_recolte = 'Recolter'
                tache.date_statut_recolter = timezone.now()
                tache.save(update_fields=['statut_recolte', 'date_statut_recolter'])
                
                self.stdout.write(f'✅ Tâche {tache.id} validée: {tache.reference_article.reference_article} ({tache.quantite_recoltee}/{tache.quantite_a_recolter})')
        
        # ÉTAPE 7: Vérifier la clôture automatique
        self.stdout.write(self.style.WARNING('\nÉTAPE 7: Vérification de la clôture automatique...'))
        
        # Recharger la récolte série
        recolte_serie.refresh_from_db()
        
        taches_en_attente = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            statut_recolte='En attente'
        ).count()
        
        if taches_en_attente == 0:
            # Toutes les tâches sont terminées, clôturer la récolte
            with transaction.atomic():
                recolte_serie.statut_recolte = 'Cloturer'
                recolte_serie.date_statut_cloturer = timezone.now()
                recolte_serie.save(update_fields=['statut_recolte', 'date_statut_cloturer'])
                self.stdout.write(f'✅ RecolteSerieMobile clôturée automatiquement')
        else:
            self.stdout.write(f'ℹ️  {taches_en_attente} tâche(s) encore en attente')
        
        # ÉTAPE 8: Résumé final
        self.stdout.write(self.style.SUCCESS('\n=== RÉSUMÉ FINAL ==='))
        
        recolte_serie.refresh_from_db()
        self.stdout.write(f'RecolteSerieMobile ID: {recolte_serie.id}')
        self.stdout.write(f'Statut: {recolte_serie.statut_recolte}')
        self.stdout.write(f'Date création: {recolte_serie.date_created}')
        
        taches_total = Detail_recolteSerieMobile.objects.filter(recolte_serie=recolte_serie).count()
        taches_recoltees = Detail_recolteSerieMobile.objects.filter(
            recolte_serie=recolte_serie,
            statut_recolte='Recolter'
        ).count()
        
        self.stdout.write(f'Tâches: {taches_recoltees}/{taches_total} récoltées')
        
        numeros_serie_total = NumeroSerie.objects.filter(commande_preparee=commande).count()
        self.stdout.write(f'Numéros de série récoltés: {numeros_serie_total}')
        
        # Afficher la liste des numéros de série
        self.stdout.write(self.style.WARNING('\n=== LISTE DES NUMÉROS DE SÉRIE RÉCOLTÉS ==='))
        numeros_serie = NumeroSerie.objects.filter(
            commande_preparee=commande
        ).select_related('reference_article', 'user_creation').order_by('date_creation')
        
        for ns in numeros_serie:
            self.stdout.write(f'{ns.numero_serie} | {ns.reference_article.reference_article} | {ns.n_lot or "N/A"} | {ns.user_creation.username if ns.user_creation else "N/A"} | {ns.date_creation.strftime("%Y-%m-%d %H:%M:%S")}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ Simulation terminée avec succès!'))
        self.stdout.write(f'\nVous pouvez maintenant vérifier les résultats:')
        self.stdout.write(f'  - Page récolte série: /commande/{commande.id}/recolte-serie/')
        self.stdout.write(f'  - Liste numéros série: /commande/{commande.id}/numeros-serie/')

