"""
Service pour gérer l'impression des LPN.
Supporte ZPL, EPL, PDF, HTML.
"""
from django.http import HttpResponse
from django.utils import timezone
from django.db import transaction
from django.db.models import F
from fpdf import FPDF
from io import BytesIO
from typing import List, Optional
from master.models import LpnPool, LpnLotImpression, LpnAudit
import uuid


class ServiceImpressionLPN:
    """
    Service pour gérer l'impression des LPN.
    Supporte ZPL, EPL, PDF, HTML.
    """
    
    def generer_etiquette_zpl(self, lpn: LpnPool) -> str:
        """
        Génère le code ZPL pour une étiquette LPN.
        Format standard SAP WM.
        """
        zpl_template = """^XA
^FO50,50^A0N,50,50^FD{code_lpn}^FS
^FO50,120^A0N,30,30^FD{date_gen}^FS
^FO50,160^A0N,30,30^FD{type_ul}^FS
^FO50,200^BY3^BCN,100,Y,N,N^FD{code_lpn}^FS
^XZ"""
        return zpl_template.format(
            code_lpn=lpn.code,
            date_gen=lpn.date_generation.strftime('%d/%m/%Y'),
            type_ul=lpn.type_unite_logistique or 'N/A'
        )
    
    def generer_etiquette_epl(self, lpn: LpnPool) -> str:
        """
        Génère le code EPL pour une étiquette LPN (Epson).
        """
        epl_template = """N
A50,50,0,4,1,1,N,"{code_lpn}"
A50,120,0,3,1,1,N,"{date_gen}"
A50,160,0,3,1,1,N,"{type_ul}"
B50,200,0,3,3,50,50,N,"{code_lpn}"
P1"""
        return epl_template.format(
            code_lpn=lpn.code,
            date_gen=lpn.date_generation.strftime('%d/%m/%Y'),
            type_ul=lpn.type_unite_logistique or 'N/A'
        )
    
    def generer_etiquette_html(self, lpn: LpnPool) -> str:
        """
        Génère le code HTML pour une étiquette LPN (pour prévisualisation).
        """
        html_template = """
        <div style="border: 2px solid #000; padding: 20px; width: 300px; text-align: center; font-family: Arial;">
            <h2 style="margin: 10px 0;">{code_lpn}</h2>
            <p style="margin: 5px 0;"><strong>Date:</strong> {date_gen}</p>
            <p style="margin: 5px 0;"><strong>Type UL:</strong> {type_ul}</p>
            <div style="margin: 20px 0;">
                <img src="data:image/png;base64,{barcode}" alt="Code-barres" />
            </div>
        </div>
        """
        # Note: Pour un vrai code-barres, il faudrait utiliser une bibliothèque comme python-barcode
        return html_template.format(
            code_lpn=lpn.code,
            date_gen=lpn.date_generation.strftime('%d/%m/%Y'),
            type_ul=lpn.type_unite_logistique or 'N/A',
            barcode=""  # À implémenter avec python-barcode si nécessaire
        )
    
    def generer_etiquette_pdf(self, lpn: LpnPool) -> bytes:
        """
        Génère un PDF pour une étiquette LPN.
        """
        pdf = FPDF('P', 'mm', (100, 150))  # Format étiquette 100x150mm
        pdf.add_page()
        
        # Ajouter police (si disponible)
        try:
            pdf.add_font('arial', '', r"c:\WINDOWS\Fonts\arial.ttf", uni=True)
            pdf.set_font('arial', 'B', 20)
        except:
            pdf.set_font('Arial', 'B', 20)
        
        # Code LPN
        pdf.cell(0, 15, lpn.code, 0, 1, 'C')
        
        # Date
        try:
            pdf.set_font('arial', '', 12)
        except:
            pdf.set_font('Arial', '', 12)
        pdf.cell(0, 8, f"Date: {lpn.date_generation.strftime('%d/%m/%Y')}", 0, 1, 'C')
        
        # Type UL
        pdf.cell(0, 8, f"Type: {lpn.type_unite_logistique or 'N/A'}", 0, 1, 'C')
        
        # Code-barres (texte pour l'instant, à améliorer avec une bibliothèque de code-barres)
        pdf.cell(0, 10, '', 0, 1)  # Espace
        pdf.cell(0, 10, lpn.code, 0, 1, 'C')
        
        # Retourner les bytes du PDF (pdf.output(dest='S') retourne déjà un bytearray)
        pdf_output = pdf.output(dest='S')
        # Convertir bytearray en bytes si nécessaire
        if isinstance(pdf_output, bytearray):
            return bytes(pdf_output)
        return pdf_output
    
    def exporter_lot_zpl(self, lot: LpnLotImpression) -> HttpResponse:
        """
        Exporte un lot de LPN en format ZPL (fichier texte).
        """
        lpn_list = LpnPool.objects.filter(lot_impression=lot.code_lot)
        zpl_content = ""
        
        for lpn in lpn_list:
            zpl_content += self.generer_etiquette_zpl(lpn) + "\n"
        
        response = HttpResponse(zpl_content, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="lot_{lot.code_lot}.zpl"'
        return response
    
    def exporter_lot_pdf(self, lot: LpnLotImpression) -> HttpResponse:
        """
        Exporte un lot de LPN en PDF pour impression manuelle.
        """
        lpn_list = LpnPool.objects.filter(lot_impression=lot.code_lot).order_by('code')
        
        pdf = FPDF('P', 'mm', 'A4')
        
        # Ajouter police (si disponible)
        try:
            pdf.add_font('arial', '', r"c:\WINDOWS\Fonts\arial.ttf", uni=True)
            pdf.set_font('arial', 'B', 16)
        except:
            pdf.set_font('Arial', 'B', 16)
        
        # En-tête
        pdf.add_page()
        pdf.cell(0, 10, f"Lot d'impression: {lot.code_lot}", 0, 1, 'C')
        pdf.cell(0, 10, f"Date: {lot.date_creation.strftime('%d/%m/%Y %H:%M')}", 0, 1, 'C')
        pdf.cell(0, 10, f"Nombre de LPN: {lot.nombre_lpn}", 0, 1, 'C')
        pdf.cell(0, 10, '', 0, 1)  # Espace
        
        # Liste des LPN
        try:
            pdf.set_font('arial', '', 10)
        except:
            pdf.set_font('Arial', '', 10)
        
        for idx, lpn in enumerate(lpn_list, 1):
            if idx > 1 and (idx - 1) % 3 == 0:
                pdf.add_page()
            
            # Bordure pour chaque étiquette
            x = 10 + ((idx - 1) % 3) * 70
            y = 50 + ((idx - 1) // 3) * 80
            
            if y > 250:  # Nouvelle page si nécessaire
                pdf.add_page()
                y = 50
            
            pdf.set_xy(x, y)
            pdf.cell(65, 10, lpn.code, 1, 0, 'C')
            pdf.set_xy(x, y + 10)
            pdf.cell(65, 8, f"Date: {lpn.date_generation.strftime('%d/%m/%Y')}", 1, 0, 'C')
            pdf.set_xy(x, y + 18)
            pdf.cell(65, 8, f"Type: {lpn.type_unite_logistique or 'N/A'}", 1, 0, 'C')
            pdf.set_xy(x, y + 26)
            pdf.cell(65, 8, f"Statut: {lpn.statut}", 1, 0, 'C')
        
        # Retourner la réponse HTTP
        pdf_output = pdf.output(dest='S')
        if isinstance(pdf_output, bytearray):
            pdf_bytes = bytes(pdf_output)
        else:
            pdf_bytes = pdf_output
        
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="lot_{lot.code_lot}.pdf"'
        return response
    
    def exporter_selection_zpl(self, lpn_ids: List[int]) -> HttpResponse:
        """
        Exporte une sélection de LPNs en format ZPL (fichier texte).
        """
        lpn_list = LpnPool.objects.filter(id__in=lpn_ids).order_by('code')
        zpl_content = ""
        
        for lpn in lpn_list:
            zpl_content += self.generer_etiquette_zpl(lpn) + "\n"
        
        response = HttpResponse(zpl_content, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="lpn_selection.zpl"'
        return response
    
    def exporter_selection_epl(self, lpn_ids: List[int]) -> HttpResponse:
        """
        Exporte une sélection de LPNs en format EPL (fichier texte).
        """
        lpn_list = LpnPool.objects.filter(id__in=lpn_ids).order_by('code')
        epl_content = ""
        
        for lpn in lpn_list:
            epl_content += self.generer_etiquette_epl(lpn) + "\n"
        
        response = HttpResponse(epl_content, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="lpn_selection.epl"'
        return response
    
    def exporter_selection_pdf(self, lpn_ids: List[int]) -> HttpResponse:
        """
        Exporte une sélection de LPNs en PDF pour impression manuelle.
        """
        lpn_list = LpnPool.objects.filter(id__in=lpn_ids).order_by('code')
        
        pdf = FPDF('P', 'mm', 'A4')
        
        # Ajouter police (si disponible)
        try:
            pdf.add_font('arial', '', r"c:\WINDOWS\Fonts\arial.ttf", uni=True)
            pdf.set_font('arial', 'B', 16)
        except:
            pdf.set_font('Arial', 'B', 16)
        
        # En-tête
        pdf.add_page()
        pdf.cell(0, 10, "Export de LPNs", 0, 1, 'C')
        pdf.cell(0, 10, f"Date: {timezone.now().strftime('%d/%m/%Y %H:%M')}", 0, 1, 'C')
        pdf.cell(0, 10, f"Nombre de LPN: {len(lpn_list)}", 0, 1, 'C')
        pdf.cell(0, 10, '', 0, 1)  # Espace
        
        # Liste des LPN
        try:
            pdf.set_font('arial', '', 10)
        except:
            pdf.set_font('Arial', '', 10)
        
        for idx, lpn in enumerate(lpn_list, 1):
            if idx > 1 and (idx - 1) % 3 == 0:
                pdf.add_page()
            
            # Bordure pour chaque étiquette
            x = 10 + ((idx - 1) % 3) * 70
            y = 50 + ((idx - 1) // 3) * 80
            
            if y > 250:  # Nouvelle page si nécessaire
                pdf.add_page()
                y = 50
            
            pdf.set_xy(x, y)
            pdf.cell(65, 10, lpn.code, 1, 0, 'C')
            pdf.set_xy(x, y + 10)
            pdf.cell(65, 8, f"Date: {lpn.date_generation.strftime('%d/%m/%Y')}", 1, 0, 'C')
            pdf.set_xy(x, y + 18)
            pdf.cell(65, 8, f"Type: {lpn.type_unite_logistique or 'N/A'}", 1, 0, 'C')
            pdf.set_xy(x, y + 26)
            pdf.cell(65, 8, f"Statut: {lpn.statut}", 1, 0, 'C')
        
        # Retourner la réponse HTTP
        pdf_output = pdf.output(dest='S')
        if isinstance(pdf_output, bytearray):
            pdf_bytes = bytes(pdf_output)
        else:
            pdf_bytes = pdf_output
        
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="lpn_selection.pdf"'
        return response
    
    def exporter_selection_html(self, lpn_ids: List[int]) -> HttpResponse:
        """
        Exporte une sélection de LPNs en HTML pour impression.
        """
        lpn_list = LpnPool.objects.filter(id__in=lpn_ids).order_by('code')
        
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Export LPNs</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .etiquette { 
                    border: 2px solid #000; 
                    padding: 10px; 
                    margin: 10px; 
                    display: inline-block; 
                    width: 200px; 
                    text-align: center;
                }
                .code { font-size: 24px; font-weight: bold; margin: 10px 0; }
                .info { font-size: 12px; margin: 5px 0; }
            </style>
        </head>
        <body>
            <h1>Export de LPNs</h1>
            <p>Date: """ + timezone.now().strftime('%d/%m/%Y %H:%M') + """</p>
            <p>Nombre de LPN: """ + str(len(lpn_list)) + """</p>
            <hr>
        """
        
        for lpn in lpn_list:
            html_content += f"""
            <div class="etiquette">
                <div class="code">{lpn.code}</div>
                <div class="info">Date: {lpn.date_generation.strftime('%d/%m/%Y')}</div>
                <div class="info">Type: {lpn.type_unite_logistique or 'N/A'}</div>
                <div class="info">Statut: {lpn.statut}</div>
            </div>
            """
        
        html_content += """
        </body>
        </html>
        """
        
        response = HttpResponse(html_content, content_type='text/html; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="lpn_selection.html"'
        return response
    
    @transaction.atomic
    def creer_lot_impression(
        self,
        lpn_ids: List[int],
        format_etiquette: str = 'ZPL',
        imprimante: Optional[str] = None,
        user=None
    ) -> LpnLotImpression:
        """
        Crée un lot d'impression à partir de LPN sélectionnés.
        """
        # Générer un code de lot unique
        # Format attendu : LOT-YY-000001 (YY : 2 chiffres année, numérotation auto sur 6 chiffres)
        from django.db.models import Max
        from master.models import LpnLotImpression
        
        year_suffix = timezone.now().strftime('%y')
        last_lot = LpnLotImpression.objects.filter(code_lot__startswith=f"LOT-{year_suffix}-").aggregate(Max('code_lot'))
        # Extrait max séquence déjà utilisé pour l'année courante
        last_code_lot = last_lot.get('code_lot__max')
        if last_code_lot:
            try:
                last_number = int(last_code_lot.split('-')[-1])
            except Exception:
                last_number = 0
        else:
            last_number = 0
        code_lot = f"LOT-{year_suffix}-{str(last_number+1).zfill(6)}"
        
        # Créer le lot
        lot = LpnLotImpression.objects.create(
            code_lot=code_lot,
            createur=user,
            format_etiquette=format_etiquette,
            imprimante=imprimante,
            nombre_lpn=len(lpn_ids),
            statut='EN_ATTENTE'
        )
        
        # Associer les LPN au lot
        LpnPool.objects.filter(id__in=lpn_ids).update(
            lot_impression=code_lot,
            statut_impression='EN_ATTENTE'
        )
        
        return lot
    
    @transaction.atomic
    def marquer_imprime(
        self,
        lpn_ids: List[int],
        imprimante: Optional[str] = None,
        user=None
    ) -> int:
        """
        Marque des LPN comme imprimés.
        Retourne le nombre de LPN marqués.
        """
        count = LpnPool.objects.filter(id__in=lpn_ids).update(
            statut_impression='IMPRIME',
            date_impression=timezone.now(),
            imprimante=imprimante,
            nombre_impressions=F('nombre_impressions') + 1
        )
        
        # Audit
        for lpn_id in lpn_ids:
            try:
                lpn = LpnPool.objects.get(id=lpn_id)
                LpnAudit.objects.create(
                    lpn=lpn.code,
                    operation='IMPRESSION',
                    ancien_statut=lpn.statut_impression,
                    nouveau_statut='IMPRIME',
                    user=user,
                    details=f"Imprimé via {imprimante or 'système'}"
                )
            except LpnPool.DoesNotExist:
                continue
        
        return count
    
    @transaction.atomic
    def imprimer_lot(
        self,
        lot: LpnLotImpression,
        imprimante: Optional[str] = None,
        user=None
    ) -> dict:
        """
        Lance l'impression d'un lot de LPN.
        Retourne un dictionnaire avec le résultat.
        """
        lpn_list = LpnPool.objects.filter(lot_impression=lot.code_lot)
        
        # Mettre à jour le statut du lot
        lot.statut = 'EN_IMPRESSION'
        lot.imprimante = imprimante
        lot.save()
        
        # Mettre à jour le statut des LPN
        lpn_list.update(statut_impression='EN_IMPRESSION')
        
        try:
            # Générer le contenu selon le format
            if lot.format_etiquette == 'ZPL':
                # Pour ZPL, on retourne le contenu à imprimer
                zpl_content = ""
                for lpn in lpn_list:
                    zpl_content += self.generer_etiquette_zpl(lpn) + "\n"
                
                # Marquer comme imprimé
                self.marquer_imprime(
                    list(lpn_list.values_list('id', flat=True)),
                    imprimante=imprimante,
                    user=user
                )
                
                lot.statut = 'IMPRIME'
                lot.date_impression = timezone.now()
                lot.nombre_imprime = lot.nombre_lpn
                lot.save()
                
                return {
                    'success': True,
                    'format': 'ZPL',
                    'content': zpl_content,
                    'message': f'{lot.nombre_lpn} LPN imprimés avec succès'
                }
            
            elif lot.format_etiquette == 'PDF':
                # Pour PDF, on génère le fichier
                pdf_response = self.exporter_lot_pdf(lot)
                
                # Marquer comme imprimé
                self.marquer_imprime(
                    list(lpn_list.values_list('id', flat=True)),
                    imprimante=imprimante,
                    user=user
                )
                
                lot.statut = 'IMPRIME'
                lot.date_impression = timezone.now()
                lot.nombre_imprime = lot.nombre_lpn
                lot.save()
                
                return {
                    'success': True,
                    'format': 'PDF',
                    'response': pdf_response,
                    'message': f'{lot.nombre_lpn} LPN exportés en PDF avec succès'
                }
            
            else:
                return {
                    'success': False,
                    'message': f'Format {lot.format_etiquette} non supporté pour impression directe'
                }
        
        except Exception as e:
            lot.statut = 'ERREUR'
            lot.save()
            lpn_list.update(statut_impression='ERREUR_IMPRESSION', erreur_impression=str(e))
            
            return {
                'success': False,
                'message': f'Erreur lors de l\'impression: {str(e)}'
            }

