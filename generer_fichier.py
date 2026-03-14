import pandas as pd
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font, Alignment

# Charger le fichier source
file_path = "historique_mouvements_stock final.xlsx"
df = pd.read_excel(file_path)
df.columns = df.columns.str.strip()

ref_col = "Famille"  # colonne principale pour créer les feuilles

# Créer le classeur
wb = Workbook()
default_sheet = wb.active
default_sheet.title = "TEMP"

for ref, ref_df in df.groupby(ref_col):
    ws = wb.create_sheet(title=str(ref)[:31])

    # === Tableau 1 : Informations générales ===
    info_cols = [
        'Famille',
        'Stock Initial Calculé',
        'ECART(Calculer-INITIAL)',
        'STOCK WMS',
        'STOCK PHYSIQUE',
        'STOCK SANTOY',
        'ECART(WMS-SANTOY)',
        'PRIX UPC',
        'prix ecart wms santoy'
    ]

    # Prendre la première ligne pour chaque info (si nécessaire)
    info_data = {col: ref_df[col].iloc[0] if col in ref_df.columns else '' for col in info_cols}
    info_df = pd.DataFrame([info_data])

    # Ajouter le tableau dans la feuille
    ws.append(["Informations générales"])
    ws.append(list(info_df.columns))
    for row in dataframe_to_rows(info_df, index=False, header=False):
        ws.append(row)

    # Formater le titre
    for cell in ws[2]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    # === Tableau 2 : Détails des mouvements ===
    ws.append([])
    ws.append(["Détails des mouvements"])
    detail_cols = [c for c in ref_df.columns if c not in info_cols]
    details_df = ref_df[detail_cols]
    ws.append(list(details_df.columns))
    for row in dataframe_to_rows(details_df, index=False, header=False):
        ws.append(row)

# Supprimer la feuille temporaire
wb.remove(default_sheet)

# Enregistrer le fichier final
output_path = "Stock_Analyse_Par_Reference.xlsx"
wb.save(output_path)
print(f"✅ Fichier généré : {output_path}")
