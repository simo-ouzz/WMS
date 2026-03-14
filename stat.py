import os
import django
from datetime import datetime, timedelta
from django.db.models import Sum, F
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# Initialisation Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prolog.settings')
django.setup()

from master.models import Stock
from commande.models import Preparation
from rangement.models import Rangement

def get_initial_stock():
    # 1. Date cible pour stock initial
    date_target = datetime(2025, 6, 1)
    today = datetime.today()

    # 2. Récupérer le stock courant
    stock_data = (
        Stock.objects
        .values('reference_article__reference_article', 'reference_article__designation_article')
        .annotate(total_stock=Sum(F('quantiter_dispo') + F('quantite_reserver')))
    )

    stock_dict = {}
    for s in stock_data:
        ref = s['reference_article__reference_article']
        stock_dict[ref] = {
            'designation': s['reference_article__designation_article'],
            'stock': s['total_stock'] or 0
        }

    # 3. Mouvements OUT (préparation) entre date_target et today
    from commande.models import Preparation
    prep_data = (
        Preparation.objects
        .filter(statut_preparation='PREPARER', date_updated_article__gte=date_target, date_updated_article__lt=today)
        .values('reference_stock__reference_article__reference_article')
        .annotate(total=Sum('quantite_preparer'))
    )

    for p in prep_data:
        ref = p['reference_stock__reference_article__reference_article']
        if ref in stock_dict:
            stock_dict[ref]['stock'] += p['total'] or 0  # Préparé = OUT → on ajoute

    # 4. Mouvements IN (rangement) entre date_target et today
    from rangement.models import Rangement
    range_data = (
        Rangement.objects
        .filter(statut_rangement='Ranger', date_updated_article__gte=date_target, date_updated_article__lt=today)
        .values('reference_article__reference_article')
        .annotate(total=Sum('quantite_ranger'))
    )

    for r in range_data:
        ref = r['reference_article__reference_article']
        if ref in stock_dict:
            stock_dict[ref]['stock'] -= r['total'] or 0  # Rangé = IN → on retire

    return stock_dict

def get_movements(start_date, end_date):
    """Retourne un dict: {ref: {'prep': total, 'range': total}}"""
    prep_data = (
        Preparation.objects
        .filter(statut_preparation='PREPARER', date_updated_article__gte=start_date, date_updated_article__lt=end_date)
        .values('reference_stock__reference_article__reference_article')
        .annotate(total=Sum('quantite_preparer'))
    )

    range_data = (
        Rangement.objects
        .filter(statut_rangement='Ranger', date_updated_article__gte=start_date, date_updated_article__lt=end_date)
        .values('reference_article__reference_article')
        .annotate(total=Sum('quantite_ranger'))
    )

    movement = {}

    for p in prep_data:
        ref = p['reference_stock__reference_article__reference_article']
        movement.setdefault(ref, {}).update({'prep': p['total']})

    for r in range_data:
        ref = r['reference_article__reference_article']
        movement.setdefault(ref, {}).update({'range': r['total']})

    return movement


def generate_stock_history_excel():
    # Définir la période
    date_from = datetime(2025, 5, 1)
    date_to = datetime(2025, 6, 1)
    days = (date_to - date_from).days + 1

    # Stock initial au 01/06/2025
    stock_by_article = get_initial_stock()

    # Initialiser historique par article
    history = {
        ref: {
            'designation': val['designation'],
            'daily': {}  # date -> {stock, prep, range}
        } for ref, val in stock_by_article.items()
    }

    # Reculer jour par jour
    current_date = date_to
    for _ in range(days):
        prev_day = current_date - timedelta(days=1)
        date_str = prev_day.strftime('%Y-%m-%d')
        movement = get_movements(prev_day, current_date)

        for ref in history:
            today_stock = stock_by_article.get(ref, {}).get('stock', 0)
            prep = movement.get(ref, {}).get('prep', 0)
            ranger = movement.get(ref, {}).get('range', 0)

            # Recalculer le stock du jour précédent
            stock_by_article[ref]['stock'] = today_stock + prep - ranger

            # Enregistrer les données
            history[ref]['daily'][date_str] = {
                'stock': stock_by_article[ref]['stock'],
                'prep': prep,
                'range': ranger
            }

        current_date = prev_day

    # Création Excel
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "État de Stock"

    # En-têtes
    date_headers = [(date_from + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(days)]
    static_headers = ["Référence", "Désignation"]

    # Ligne 1 : Dates fusionnées
    ws.append(static_headers + [""] * len(date_headers) * 3)  # ligne vide préparatoire

    for i, date in enumerate(date_headers):
        col_start = 3 + i * 3  # à partir de la 3e colonne
        col_end = col_start + 2
        ws.merge_cells(start_row=1, start_column=col_start, end_row=1, end_column=col_end)
        cell = ws.cell(row=1, column=col_start)
        cell.value = date
        cell.alignment = Alignment(horizontal="center")
        cell.font = Font(bold=True)

    # Ligne 2 : Stock | OUT | IN
    sub_headers = static_headers + ["Stock", "OUT", "IN"] * len(date_headers)
    ws.append(sub_headers)

    # Styles
    fill_gray = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
    fill_green = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")  # vert clair
    fill_red = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")    # rouge clair
    fill_blue = PatternFill(start_color="C6D9F1", end_color="C6D9F1", fill_type="solid")   # bleu clair
    thin = Side(border_style="thin", color="000000")
    thick = Side(border_style="medium", color="000000")

    # Lignes des articles - on n'ajoute que celles avec au moins une valeur différente de 0
    for ref, data in history.items():
        # Vérifier si toute la ligne est nulle (stock + prep + ranger pour chaque date)
        has_nonzero = False
        for date in date_headers:
            daily = data['daily'].get(date, {})
            if any(daily.get(k, 0) != 0 for k in ['stock', 'prep', 'range']):
                has_nonzero = True
                break
        if not has_nonzero:
            continue  # ne pas exporter cette ligne

        row = [ref, data['designation']]
        for date in date_headers:
            daily = data['daily'].get(date, {})
            row.append(daily.get('stock', 0))
            row.append(daily.get('prep', 0))
            row.append(daily.get('range', 0))
        ws.append(row)

    # Ajuster largeur des colonnes automatiquement selon contenu
    for col_idx in range(1, 3 + 3 * len(date_headers)):
        max_length = 0
        col_letter = get_column_letter(col_idx)
        for cell in ws[col_letter]:
            if cell.value is not None:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max_length + 2

    # Appliquer alignement, police, couleurs et bordures
    max_row = ws.max_row
    max_col = ws.max_column

    for row in range(1, max_row + 1):
        for col in range(1, max_col + 1):
            cell = ws.cell(row=row, column=col)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.font = Font(bold=(row <= 2))  # titres en gras

            # Bordures générales
            border_sides = {
                'left': thin,
                'right': thin,
                'top': thin,
                'bottom': thin
            }

            # Bordure droite plus épaisse à la fin de chaque groupe Stock/OUT/IN
            if col >= 3:
                group_pos = (col - 3) % 3
                if group_pos == 2:  # dernière colonne du groupe
                    border_sides['right'] = thick

            cell.border = Border(
                left=border_sides['left'],
                right=border_sides['right'],
                top=border_sides['top'],
                bottom=border_sides['bottom'],
            )

            # Couleurs personnalisées
            if row > 2:  # données uniquement (pas les en-têtes)
                val = cell.value
                if val == 0:
                    cell.fill = fill_gray
                else:
                    if col >= 3:
                        group_pos = (col - 3) % 3
                        if group_pos == 0:
                            cell.fill = fill_green  # Stock = vert clair
                        elif group_pos == 1:
                            cell.fill = fill_red    # OUT = rouge clair
                        elif group_pos == 2:
                            cell.fill = fill_blue   # IN = bleu clair

    # En-têtes fixes et fusionnées
    ws.cell(row=1, column=1).value = "Référence"
    ws.cell(row=1, column=2).value = "Désignation"
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.merge_cells(start_row=1, start_column=2, end_row=2, end_column=2)
    ws.cell(row=1, column=1).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=1, column=2).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=1, column=1).font = Font(bold=True)
    ws.cell(row=1, column=2).font = Font(bold=True)

    # Sauvegarde
    filename = "etat_stock_grouped_dates_2025.xlsx"
    wb.save(filename)
    print(f"✅ Fichier Excel amélioré généré : {filename}")


if __name__ == '__main__':
    generate_stock_history_excel()
