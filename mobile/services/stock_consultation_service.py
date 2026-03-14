"""
Service de consultation stock mobile - Inspiré SAP EWM
Permet de consulter le stock réel et exploitable après scan (Article, LPN, Lot)
"""

from django.db.models import Q, Sum, Count
from django.core.exceptions import ValidationError
from master.models import Stock, Article, Emplacement, Zone, MouvementStock
from collections import defaultdict
import re
import logging

logger = logging.getLogger(__name__)


class StockConsultationError(Exception):
    """Exception base pour consultation stock"""
    pass


class ArticleNonTrouve(StockConsultationError):
    """Article non trouvé"""
    pass


class LPNNonTrouve(StockConsultationError):
    """LPN non trouvé"""
    pass


class LotNonTrouve(StockConsultationError):
    """Lot non trouvé"""
    pass


class StockConsultationService:
    """
    Service de consultation stock inspiré SAP EWM
    Gère la consultation après scan Article / LPN / Lot
    """
    
    @staticmethod
    def identifier_type_scan(scan_value):
        """
        Identifie automatiquement le type de scan
        Retourne : 'ARTICLE', 'LPN', ou 'LOT'
        """
        if not scan_value:
            return 'ARTICLE'
        
        scan_value = scan_value.strip().upper()
        
        # 1. Vérifier si c'est un LPN (format connu)
        # Format LPN-YYYYMMDD-NNNNN ou SSCC (18 caractères)
        if scan_value.startswith('LPN-') or len(scan_value) == 18:
            # Vérifier existence dans Stock
            if Stock.objects.filter(lpn=scan_value).exists():
                return 'LPN'
        
        # 2. Vérifier si c'est un numéro de lot (format connu)
        # Format LOT-XXX ou alphanumérique 6+ caractères
        if scan_value.startswith('LOT-') or re.match(r'^[A-Z0-9]{6,}$', scan_value):
            # Vérifier existence dans Stock
            if Stock.objects.filter(n_lot=scan_value).exists():
                return 'LOT'
        
        # 3. Par défaut : Article (code article ou code-barres)
        return 'ARTICLE'
    
    @staticmethod
    def consulter_stock(scan_value, scan_type='AUTO', user=None):
        """
        Consultation stock principale
        
        Args:
            scan_value: Valeur scannée (code article, LPN, ou n° lot)
            scan_type: Type de scan ('AUTO', 'ARTICLE', 'LPN', 'LOT')
            user: Utilisateur PDA (optionnel)
        
        Returns:
            dict: Résultat consultation avec stock global, par emplacement, alertes
        """
        try:
            # 1. Identifier type scan si AUTO
            if scan_type == 'AUTO':
                scan_type = StockConsultationService.identifier_type_scan(scan_value)
            
            logger.info(f"Consultation stock - Type: {scan_type}, Valeur: {scan_value}")
            
            # 2. Requêter stock
            stocks_queryset = StockConsultationService._requeter_stock(scan_value, scan_type)
            
            if not stocks_queryset.exists():
                raise StockConsultationError(f"Aucun stock trouvé pour {scan_value}")
            
            # 3. Filtrer stocks valides (exclure bloqués/inactifs)
            stocks = StockConsultationService._filtrer_stocks_valides(stocks_queryset)
            
            if not stocks:
                raise StockConsultationError(f"Aucun stock valide trouvé pour {scan_value} (tous bloqués ou inactifs)")
            
            # 4. Récupérer informations article (pour tous les types de scan)
            article_info = None
            if stocks:
                article_info = StockConsultationService._get_article_info(stocks[0])
            
            # 5. Calculer ATP global
            stock_global = StockConsultationService._calculer_atp(stocks)
            
            # 6. Agrégation par emplacement
            stock_par_emplacement = StockConsultationService._agreger_par_emplacement(stocks)
            
            # 7. Détecter cas particuliers (alertes)
            alertes = StockConsultationService._detecter_alertes(stocks, scan_type)
            
            # 8. Agrégation par zone
            stock_par_zone = StockConsultationService._agreger_par_zone(stocks)
            
            # 9. Détail ligne par ligne (sans agrégation) - pour correspondre au format état stock
            stock_detail_lignes = StockConsultationService._get_stock_detail_lignes(stocks)
            
            return {
                "scan_type": scan_type,
                "scan_value": scan_value,
                "article": article_info,
                "stock_global": stock_global,
                "stock_par_zone": stock_par_zone,
                "stock_par_emplacement": stock_par_emplacement,
                "stock_detail_lignes": stock_detail_lignes,  # Détail ligne par ligne
                "alertes": alertes
            }
        
        except (ArticleNonTrouve, LPNNonTrouve, LotNonTrouve) as e:
            logger.warning(f"Consultation stock - Erreur: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Consultation stock - Erreur inattendue: {str(e)}", exc_info=True)
            raise StockConsultationError(f"Erreur lors de la consultation: {str(e)}")
    
    @staticmethod
    def _requeter_stock(scan_value, scan_type):
        """
        Construit la requête selon le type de scan
        Optimisé avec select_related pour éviter requêtes N+1
        """
        scan_value = scan_value.strip()
        
        if scan_type == 'ARTICLE':
            # Scan article : chercher par référence ou code-barres
            article = Article.objects.filter(
                Q(reference_article=scan_value) |
                Q(cod_bar1=scan_value)
            ).first()
            
            if not article:
                raise ArticleNonTrouve(f"Article non trouvé : {scan_value}")
            
            stocks = Stock.objects.filter(
                reference_article=article
            ).select_related(
                'reference_article',
                'reference_article__famille_article',
                'reference_emplacement',
                'reference_emplacement__zone',
                'reference_emplacement__zone__zone_type'
            )
        
        elif scan_type == 'LPN':
            # Scan LPN : chercher directement
            stocks = Stock.objects.filter(lpn=scan_value).select_related(
                'reference_article',
                'reference_article__famille_article',
                'reference_emplacement',
                'reference_emplacement__zone',
                'reference_emplacement__zone__zone_type'
            )
            
            if not stocks.exists():
                raise LPNNonTrouve(f"LPN non trouvé : {scan_value}")
        
        elif scan_type == 'LOT':
            # Scan lot : chercher par n_lot
            stocks = Stock.objects.filter(n_lot=scan_value).select_related(
                'reference_article',
                'reference_article__famille_article',
                'reference_emplacement',
                'reference_emplacement__zone',
                'reference_emplacement__zone__zone_type'
            )
            
            if not stocks.exists():
                raise LotNonTrouve(f"Lot non trouvé : {scan_value}")
        
        else:
            raise ValueError(f"Type de scan invalide : {scan_type}")
        
        return stocks
    
    @staticmethod
    def _filtrer_stocks_valides(stocks):
        """
        Filtre les stocks valides (exclut bloqués/inactifs)
        """
        stocks_valides = []
        
        for stock in stocks:
            # Exclure si emplacement bloqué
            if stock.reference_emplacement and stock.reference_emplacement.statut_emplacement == 'BLOQUER':
                continue
            
            # Exclure si zone inactive
            if stock.reference_emplacement and stock.reference_emplacement.zone:
                if stock.reference_emplacement.zone.zone_status == 'INACTIVE':
                    continue
            
            stocks_valides.append(stock)
        
        return stocks_valides
    
    @staticmethod
    def _get_article_info(stock):
        """
        Récupère les informations de l'article depuis un stock
        """
        if not stock or not stock.reference_article:
            return None
        
        article = stock.reference_article
        return {
            "id": article.id,
            "reference_article": article.reference_article,
            "designation": article.designation_article,
            "cod_barre": article.cod_bar1 if hasattr(article, 'cod_bar1') else None,
            "famille": article.famille_article.code_famille if article.famille_article else None
        }
    
    @staticmethod
    def _calculer_atp(stocks):
        """
        Calcule l'ATP (Available To Promise) global
        """
        quantite_totale = 0
        quantite_disponible = 0
        quantite_reservee = 0
        quantite_reservee_transfert = 0
        quantite_bloquee = 0
        
        for stock in stocks:
            quantite_totale += stock.quantite_totale
            quantite_disponible += (stock.quantiter_dispo or 0)
            quantite_reservee += (stock.quantite_reserver or 0)
            quantite_reservee_transfert += (stock.quantite_reserver_transfert or 0)
            
            # Calculer stock bloqué (emplacement bloqué ou zone inactive)
            # Note: Les stocks bloqués sont déjà filtrés dans _filtrer_stocks_valides
            # Ici on peut ajouter d'autres critères de blocage (qualité, inventaire, etc.)
        
        # Calculer ATP
        quantite_atp = quantite_disponible - quantite_bloquee
        
        return {
            "quantite_totale": quantite_totale,
            "quantite_disponible": quantite_disponible,
            "quantite_reservee": quantite_reservee,
            "quantite_reservee_transfert": quantite_reservee_transfert,
            "quantite_bloquee": quantite_bloquee,
            "quantite_atp": max(0, quantite_atp)  # ATP ne peut pas être négatif
        }
    
    @staticmethod
    def _agreger_par_emplacement(stocks):
        """
        Agrège le stock par emplacement avec détails
        """
        stock_par_emp = defaultdict(lambda: {
            'emplacement': None,
            'zone': None,
            'quantite_totale': 0,
            'quantite_disponible': 0,
            'quantite_reservee': 0,
            'quantite_reservee_transfert': 0,
            'lpn_list': set(),
            'lot_list': set(),
            'dlc_list': set()
        })
        
        for stock in stocks:
            if not stock.reference_emplacement:
                continue
            
            emp_ref = stock.reference_emplacement.reference_emplacement
            
            stock_par_emp[emp_ref]['emplacement'] = {
                'reference': emp_ref,
                'statut': stock.reference_emplacement.statut_emplacement
            }
            
            if stock.reference_emplacement.zone:
                stock_par_emp[emp_ref]['zone'] = {
                    'code': stock.reference_emplacement.zone.zone_code,
                    'nom': stock.reference_emplacement.zone.zone_name,
                    'type': stock.reference_emplacement.zone.zone_type.type_code if stock.reference_emplacement.zone.zone_type else None
                }
            
            stock_par_emp[emp_ref]['quantite_totale'] += stock.quantite_totale
            stock_par_emp[emp_ref]['quantite_disponible'] += (stock.quantiter_dispo or 0)
            stock_par_emp[emp_ref]['quantite_reservee'] += (stock.quantite_reserver or 0)
            stock_par_emp[emp_ref]['quantite_reservee_transfert'] += (stock.quantite_reserver_transfert or 0)
            
            if stock.lpn:
                stock_par_emp[emp_ref]['lpn_list'].add(stock.lpn)
            if stock.n_lot:
                stock_par_emp[emp_ref]['lot_list'].add(stock.n_lot)
            if stock.dlc:
                stock_par_emp[emp_ref]['dlc_list'].add(stock.dlc.isoformat())
        
        # Convertir sets en listes et formater
        result = []
        for emp_ref, data in stock_par_emp.items():
            result.append({
                'emplacement': data['emplacement'],
                'zone': data['zone'],
                'quantite_totale': data['quantite_totale'],
                'quantite_disponible': data['quantite_disponible'],
                'quantite_reservee': data['quantite_reservee'],
                'quantite_reservee_transfert': data['quantite_reservee_transfert'],
                'type_stock': StockConsultationService._determiner_type_stock(data),
                'lpn_list': list(data['lpn_list']),
                'lot_list': list(data['lot_list']),
                'dlc_list': sorted(list(data['dlc_list'])) if data['dlc_list'] else []
            })
        
        # Trier par zone puis emplacement
        result.sort(key=lambda x: (
            x['zone']['code'] if x['zone'] else '',
            x['emplacement']['reference'] if x['emplacement'] else ''
        ))
        
        return result
    
    @staticmethod
    def _agreger_par_zone(stocks):
        """
        Agrège le stock par zone (comme SAP EWM)
        """
        stock_par_zone = defaultdict(lambda: {
            'zone': None,
            'quantite_totale': 0,
            'quantite_disponible': 0,
            'quantite_reservee': 0,
            'quantite_reservee_transfert': 0,
            'nombre_emplacements': set()
        })
        
        for stock in stocks:
            if not stock.reference_emplacement or not stock.reference_emplacement.zone:
                continue
            
            zone_code = stock.reference_emplacement.zone.zone_code
            
            if not stock_par_zone[zone_code]['zone']:
                stock_par_zone[zone_code]['zone'] = {
                    'code': zone_code,
                    'nom': stock.reference_emplacement.zone.zone_name,
                    'type': stock.reference_emplacement.zone.zone_type.type_code if stock.reference_emplacement.zone.zone_type else None
                }
            
            stock_par_zone[zone_code]['quantite_totale'] += stock.quantite_totale
            stock_par_zone[zone_code]['quantite_disponible'] += (stock.quantiter_dispo or 0)
            stock_par_zone[zone_code]['quantite_reservee'] += (stock.quantite_reserver or 0)
            stock_par_zone[zone_code]['quantite_reservee_transfert'] += (stock.quantite_reserver_transfert or 0)
            stock_par_zone[zone_code]['nombre_emplacements'].add(stock.reference_emplacement.reference_emplacement)
        
        # Convertir en liste
        result = []
        for zone_code, data in stock_par_zone.items():
            result.append({
                'zone': data['zone'],
                'quantite_totale': data['quantite_totale'],
                'quantite_disponible': data['quantite_disponible'],
                'quantite_reservee': data['quantite_reservee'],
                'quantite_reservee_transfert': data['quantite_reservee_transfert'],
                'nombre_emplacements': len(data['nombre_emplacements'])
            })
        
        # Trier par code zone
        result.sort(key=lambda x: x['zone']['code'] if x['zone'] else '')
        
        return result
    
    @staticmethod
    def _determiner_type_stock(data):
        """
        Détermine le type de stock (LIBRE, RESERVE, BLOQUE)
        """
        if data['quantite_disponible'] > 0:
            return 'LIBRE'
        elif data['quantite_reservee'] > 0 or data['quantite_reservee_transfert'] > 0:
            return 'RESERVE'
        else:
            return 'BLOQUE'
    
    @staticmethod
    def _detecter_alertes(stocks, scan_type):
        """
        Détecte les cas particuliers et génère des alertes
        """
        alertes = []
        
        # 1. Détecter LPN en transfert interne
        lpn_list = [s.lpn for s in stocks if s.lpn]
        if lpn_list:
            transferts_en_cours = MouvementStock.objects.filter(
                type_mouvement='TRANSFERT',
                lpn__in=lpn_list
            ).select_related('article')
            
            for transfert in transferts_en_cours:
                alertes.append({
                    'type': 'LPN_EN_TRANSFERT',
                    'severite': 'WARNING',
                    'message': f"LPN {transfert.lpn} en transfert vers {transfert.emplacement_code}",
                    'lpn': transfert.lpn,
                    'emplacement_destination': transfert.emplacement_code
                })
        
        # 2. Détecter stock réservé par préparation
        # (À implémenter selon modèle Preparation)
        
        # 3. Détecter DLC proche (si applicable)
        from datetime import date, timedelta
        aujourdhui = date.today()
        dlc_proche = aujourdhui + timedelta(days=30)
        
        for stock in stocks:
            if stock.dlc and stock.dlc <= dlc_proche:
                alertes.append({
                    'type': 'DLC_PROCHE',
                    'severite': 'WARNING',
                    'message': f"DLC proche : {stock.dlc.isoformat()} (lot {stock.n_lot or 'N/A'})",
                    'dlc': stock.dlc.isoformat(),
                    'lot': stock.n_lot
                })
        
        # 4. Détecter emplacements bloqués (déjà filtrés, mais on peut alerter)
        
        return alertes
    
    @staticmethod
    def _get_stock_detail_lignes(stocks):
        """
        Retourne le détail ligne par ligne (sans agrégation)
        Format similaire à l'état de stock : Article + Lot + LPN + Emplacement
        """
        lignes = []
        
        for stock in stocks:
            ligne = {
                "reference_article": stock.reference_article.reference_article if stock.reference_article else None,
                "designation": stock.reference_article.designation_article if stock.reference_article else None,
                "n_lot": stock.n_lot or None,
                "dlc": stock.dlc.isoformat() if stock.dlc else None,
                "cod_barre": stock.reference_article.cod_bar1 if stock.reference_article and hasattr(stock.reference_article, 'cod_bar1') else None,
                "famille": stock.reference_article.famille_article.code_famille if stock.reference_article and stock.reference_article.famille_article else None,
                "quantite_disponible": stock.quantiter_dispo or 0,
                "quantite_reservee": stock.quantite_reserver or 0,
                "quantite_reservee_transfert": stock.quantite_reserver_transfert or 0,
                "quantite_totale": stock.quantite_totale,
                "emplacement": stock.reference_emplacement.reference_emplacement if stock.reference_emplacement else None,
                "statut_emplacement": stock.reference_emplacement.statut_emplacement if stock.reference_emplacement else None,
                "lpn": stock.lpn or None,
                "zone": stock.reference_emplacement.zone.zone_code if stock.reference_emplacement and stock.reference_emplacement.zone else None
            }
            lignes.append(ligne)
        
        # Trier par emplacement puis par lot puis par LPN
        lignes.sort(key=lambda x: (
            x['emplacement'] or '',
            x['n_lot'] or '',
            x['lpn'] or ''
        ))
        
        return lignes

