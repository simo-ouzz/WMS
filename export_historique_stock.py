#!/usr/bin/env python
"""
Script d'export de l'historique des mouvements de stock
Exporte un fichier XLSX avec l'historique complet des mouvements de chaque référence d'article
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.db.models import Sum, F, Q
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook import Workbook

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

# Import des modèles
from master.models import Stock, Article, Famille
from commande.models import Preparation, Commande, ListCommande
from rangement.models import Rangement
from reception.models import Reception, ListProduct

class ExportHistoriqueStock:
    def __init__(self):
        self.workbook = Workbook()
        self.ws = self.workbook.active
        self.ws.title = "Historique Mouvements Stock"
        
    def setup_worksheet_headers(self):
        """Configure les en-têtes du fichier Excel"""
        headers = [
            'Référence Article',
            'Désignation',
            'Famille',
            'Stock Actuel',
            'Stock Initial Calculé',
            'Date Mouvement',
            'Type Opération',
            'Statut Rangement',
            'Statut Préparation',
            'Nom Client/Fournisseur',
            'Sous Client Commande',
            'Quantité',
            'Stock Après Opération',
            'Solde Stock',
            'Référence Réception',
            'Statut Réception',
            'Référence Commande',
            'Statut Commande',
            'Emplacement',
            'Observations'
        ]
        
        # Style pour les en-têtes
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        for col, header in enumerate(headers, 1):
            cell = self.ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # Ajuster la largeur des colonnes
        column_widths = [20, 40, 20, 15, 20, 20, 15, 15, 20, 20, 20, 15, 15, 15, 20, 15, 20, 15, 15, 30]
        for col, width in enumerate(column_widths, 1):
            self.ws.column_dimensions[get_column_letter(col)].width = width
    
    def get_stock_actuel(self):
        """Récupère le stock actuel de tous les articles"""
        stock_data = {}
        
        stocks = Stock.objects.select_related('reference_article__famille_article').annotate(
            stock_total=F('quantiter_dispo') + F('quantite_reserver')
        ).values(
            'reference_article__reference_article',
            'reference_article__designation_article',
            'reference_article__famille_article__nom_famille',
            'reference_emplacement__reference_emplacement',
            'stock_total'
        )
        
        for stock in stocks:
            ref = stock['reference_article__reference_article']
            if ref not in stock_data:
                stock_data[ref] = {
                    'designation': stock['reference_article__designation_article'],
                    'famille': stock['reference_article__famille_article__nom_famille'],
                    'stock_actuel': 0,
                    'emplacements': []
                }
            
            stock_data[ref]['stock_actuel'] += stock['stock_total'] or 0
            if stock['reference_emplacement__reference_emplacement']:
                stock_data[ref]['emplacements'].append(stock['reference_emplacement__reference_emplacement'])
        
        return stock_data
    
    def get_mouvements_rangement(self, date_debut=None):
        """Récupère les mouvements IN (rangement)"""
        mouvements = []
        
        query = Rangement.objects.select_related(
            'reference_article__famille_article',
            'reference_reception',
            'reference_detail_reception',
            'reference_emplacement'
        ).filter(
            statut_rangement='Ranger',
            quantite_ranger__gt=0
        )
        
        if date_debut:
            query = query.filter(date_updated_article__gte=date_debut)
        
        for rangement in query:
            mouvements.append({
                'date': rangement.date_updated_article,
                'reference': rangement.reference_article.reference_article if rangement.reference_article else None,
                'designation': rangement.reference_article.designation_article if rangement.reference_article else None,
                'famille': rangement.reference_article.famille_article.nom_famille if rangement.reference_article and rangement.reference_article.famille_article else None,
                'type_operation': 'IN',
                'statut_rangement': rangement.statut_rangement,
                'statut_preparation': None,
                'nom_client_fournisseur': (rangement.reference_reception.nom_fournisseur.nom_fournisseur if rangement.reference_reception and rangement.reference_reception.nom_fournisseur else ''),
                'sous_client_commande': '',
                'quantite': rangement.quantite_ranger,
                'reference_reception': rangement.reference_reception.reference_reception if rangement.reference_reception else None,
                'statut_reception': rangement.reference_reception.statut_reception if rangement.reference_reception else None,
                'reference_commande': None,
                'statut_commande': None,
                'emplacement': rangement.reference_emplacement.reference_emplacement if rangement.reference_emplacement else None,
                'observations': f"Rangement - {rangement.controle_qualite or ''}"
            })
        
        return mouvements
    
    def get_mouvements_preparation(self, date_debut=None):
        """Récupère les mouvements OUT (préparation)"""
        mouvements = []
        
        query = Preparation.objects.select_related(
            'reference_stock__reference_article__famille_article',
            'reference_commande',
            'reference_detail_commande',
            'reference_emplacement'
        ).filter(
            statut_preparation='PREPARER',
            quantite_preparer__gt=0
        )
        
        if date_debut:
            query = query.filter(date_updated_article__gte=date_debut)
        
        for prep in query:
            if prep.reference_stock and prep.reference_stock.reference_article:
                # Correction pour le statut de la commande correctement extrait
                statut_commande = ''
                if prep.reference_detail_commande and prep.reference_detail_commande.reference_commande:
                    statut_commande = prep.reference_detail_commande.reference_commande.statut_commande or ''
                mouvements.append({
                    'date': prep.date_updated_article,
                    'reference': prep.reference_stock.reference_article.reference_article,
                    'designation': prep.reference_stock.reference_article.designation_article,
                    'famille': prep.reference_stock.reference_article.famille_article.nom_famille if prep.reference_stock.reference_article.famille_article else None,
                    'type_operation': 'OUT',
                    'statut_rangement': None,
                    'statut_preparation': prep.statut_preparation,
                    'nom_client_fournisseur': (prep.reference_commande.client.nom_fournisseur if prep.reference_commande and prep.reference_commande.client and prep.reference_commande.client.nom_fournisseur else ''),
                    'sous_client_commande': prep.reference_commande.sous_client if prep.reference_commande and prep.reference_commande.sous_client else '',
                    'quantite': prep.quantite_preparer,
                    'reference_reception': None,
                    'statut_reception': None,
                    'reference_commande': prep.reference_commande.n_commande if prep.reference_commande else None,
                    'statut_commande': statut_commande,
                    'emplacement': prep.reference_emplacement.reference_emplacement if prep.reference_emplacement else None,
                    'observations': f"Préparation commande - Ecart: {prep.ecart or 0}"
                })
        
        return mouvements
    
    def calculer_stock_initial(self, reference, stock_actuel, mouvements):
        """Calcule le stock initial en remontant les mouvements"""
        stock_initial = stock_actuel
        
        # Filtrer les mouvements pour cette référence
        mouvements_ref = [m for m in mouvements if m['reference'] == reference]
        
        # Trier par date décroissante pour remonter le temps
        mouvements_ref.sort(key=lambda x: x['date'], reverse=True)
        
        for mouvement in mouvements_ref:
            if mouvement['type_operation'] == 'IN':
                stock_initial -= mouvement['quantite']
            elif mouvement['type_operation'] == 'OUT':
                stock_initial += mouvement['quantite']
        
        return max(0, stock_initial)  # Stock ne peut pas être négatif
    
    def export_to_excel(self, output_filename="historique_mouvements_stock.xlsx"):
        """Exporte toutes les données vers un fichier Excel"""
        print("Début de l'export de l'historique des mouvements de stock...")
        
        # Configuration des en-têtes
        self.setup_worksheet_headers()
        
        # Récupération des données
        print("Récupération du stock actuel...")
        stock_actuel = self.get_stock_actuel()
        
        print("Récupération des mouvements de rangement (IN)...")
        mouvements_in = self.get_mouvements_rangement()
        
        print("Récupération des mouvements de préparation (OUT)...")
        mouvements_out = self.get_mouvements_preparation()
        
        # Fusion des mouvements
        tous_mouvements = mouvements_in + mouvements_out
        
        # Tri par référence puis par date
        tous_mouvements.sort(key=lambda x: (x['reference'] or '', x['date'] or datetime.min))
        
        # Liste des références à filtrer
        references_to_export = [
            '43987','MFFD05','MEBG04','MLAM03','MLMM05','HDSP02','HDSP01','ABMB26','SFMS11','SFCA10','MLGD06','MLAM54','AB020','ELDM31','MLMM04','41004','ZE2308','SM-Zb.001','SM-Fa.003','SM-Fa.004','SM-Fa.002','SM-Ub.002','SM-L.004','SM-N.004','SM-W.002','SM-M.004','SM-N.002','SM-N.003','SM-M.002','SM-V.001','SM-S.004','SM-L.001','SM-V.002','SM-V.003','SM-V.004','SM-L.003','A02','NRE16','M0305-0020','M0353-0066','M0246-0101','M0324-0001','M0337-0051','M0390-0461','M0352-0103','M0143-0049','M0100-0246','M0190-0023','M0176-0001','M0381-0001','M0286-0206','M0244-0336','M0147-0201','M0352-0101','M0248-0414','M0156-0527','M0236-0012','M0380-0609','M0143-0050','M0352-0104','M0380-0601','M0390-0464','M0169-0010','M0336-0415','M0143-0009','M0170-0001','M0305-0010','45678','700651','ZE012'
        ]
        tous_mouvements = [m for m in tous_mouvements if m['reference'] in references_to_export]

        print(f"Traitement de {len(tous_mouvements)} mouvements pour {len(stock_actuel)} références...")
        
        row = 2
        current_reference = None
        solde_stock = 0
        
        for mouvement in tous_mouvements:
            ref = mouvement['reference']
            if not ref:
                continue
            stock_ref = stock_actuel.get(ref, {})
            stock_initial = self.calculer_stock_initial(ref, stock_ref.get('stock_actuel', 0), tous_mouvements)

            # Calcul du solde après le mouvement
            if mouvement['type_operation'] == 'IN':
                solde_stock += mouvement['quantite']
            elif mouvement['type_operation'] == 'OUT':
                solde_stock -= mouvement['quantite']

            # Colonnes toujours remplies
            self.ws.cell(row=row, column=1, value=ref)
            self.ws.cell(row=row, column=2, value=stock_ref.get('designation', ''))
            self.ws.cell(row=row, column=3, value=stock_ref.get('famille', ''))
            self.ws.cell(row=row, column=4, value=stock_ref.get('stock_actuel', 0))
            self.ws.cell(row=row, column=5, value=stock_initial)

            # Ligne de mouvement (à partir de la colonne 6)
            self.ws.cell(row=row, column=6, value=mouvement['date'].strftime('%Y-%m-%d %H:%M:%S') if mouvement['date'] else '')
            self.ws.cell(row=row, column=7, value=mouvement['type_operation'])
            self.ws.cell(row=row, column=8, value=mouvement.get('statut_rangement', ''))
            self.ws.cell(row=row, column=9, value=mouvement.get('statut_preparation', ''))
            self.ws.cell(row=row, column=10, value=mouvement.get('nom_client_fournisseur', ''))
            self.ws.cell(row=row, column=11, value=mouvement.get('sous_client_commande', ''))
            self.ws.cell(row=row, column=12, value=mouvement['quantite'])
            self.ws.cell(row=row, column=13, value=solde_stock)
            self.ws.cell(row=row, column=14, value=solde_stock)
            self.ws.cell(row=row, column=15, value=mouvement['reference_reception'])
            self.ws.cell(row=row, column=16, value=mouvement['statut_reception'])
            self.ws.cell(row=row, column=17, value=mouvement['reference_commande'])
            self.ws.cell(row=row, column=18, value=mouvement['statut_commande'])
            self.ws.cell(row=row, column=19, value=mouvement['emplacement'])
            self.ws.cell(row=row, column=20, value=mouvement['observations'])

            # Style alterné pour les lignes
            if row % 2 == 0:
                for col in range(1, 21):
                    cell = self.ws.cell(row=row, column=col)
                    cell.fill = PatternFill(start_color="F8F9FA", end_color="F8F9FA", fill_type="solid")

            row += 1
        
        # Ajouter des bordures à toutes les cellules utilisées
        self.add_borders()
        
        # Sauvegarder le fichier
        self.workbook.save(output_filename)
        print(f"Export terminé! Fichier sauvegardé: {output_filename}")
        print(f"Total des lignes exportées: {row - 1}")
        
        return output_filename
    
    def add_borders(self):
        """Ajoute des bordures à toutes les cellules utilisées"""
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in self.ws.iter_rows():
            for cell in row:
                if cell.value is not None:
                    cell.border = thin_border

def main():
    """Fonction principale"""
    try:
        exporteur = ExportHistoriqueStock()
        filename = exporteur.export_to_excel()
        
        print("\n" + "="*60)
        print("EXPORT TERMINÉ AVEC SUCCÈS!")
        print("="*60)
        print(f"Fichier généré: {filename}")
        print("Le fichier contient:")
        print("- Stock actuel de chaque référence")
        print("- Stock initial calculé en remontant l'historique")
        print("- Tous les mouvements IN (rangement) et OUT (préparation)")
        print("- Informations de réception et commande associées")
        print("- Calcul du solde de stock après chaque mouvement")
        print("="*60)
        
    except Exception as e:
        print(f"ERREUR lors de l'export: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
