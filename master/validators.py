"""
Validators personnalisés pour les modèles WMS
"""
from django.core.exceptions import ValidationError
import re


class TransfertValidator:
    """
    Validateur pour les transferts selon les règles SAP WM.
    """
    
    @staticmethod
    def valider_transfert_lpn(stock_source, emplacement_dest):
        """
        Valide un transfert LPN selon les règles SAP WM.
        
        Args:
            stock_source: Instance de Stock (stock source)
            emplacement_dest: Instance de Emplacement (emplacement destination)
        
        Returns:
            dict: {'valide': bool, 'message': str}
        """
        # 1. Vérifier que l'emplacement destination n'est pas bloqué
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return {
                'valide': False,
                'message': f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué."
            }
        
        # 2. Vérifier les règles de zone
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle SAP WM : pas de transfert direct depuis zone de transit vers zone de stockage
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'TRANSIT' and
                zone_dest.zone_type.type_code == 'STORAGE'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de transit vers zone de stockage nécessite une réception."
                }
            
            # Règle : pas de transfert depuis zone de stockage vers zone de réception
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'STORAGE' and
                zone_dest.zone_type.type_code == 'RECEPTION'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de stockage vers zone de réception non autorisé."
                }
        
        # 3. Vérifier que l'emplacement source n'est pas le même que la destination
        if stock_source.reference_emplacement_id == emplacement_dest.id:
            return {
                'valide': False,
                'message': "L'emplacement source et destination sont identiques."
            }
        
        return {'valide': True, 'message': 'Transfert valide'}
    
    @staticmethod
    def valider_transfert_article(stock_source, emplacement_dest, quantite=None):
        """
        Valide un transfert d'article selon les règles SAP WM.
        
        Args:
            stock_source: Instance de Stock (stock source)
            emplacement_dest: Instance de Emplacement (emplacement destination)
            quantite: Quantité à transférer (optionnel)
        
        Returns:
            dict: {'valide': bool, 'message': str}
        """
        # 1. Vérifier que le stock source n'est pas réservé
        if stock_source.quantite_reserver > 0:
            return {
                'valide': False,
                'message': "Le stock source est réservé et ne peut pas être transféré."
            }
        
        # 2. Vérifier que l'emplacement destination n'est pas bloqué
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return {
                'valide': False,
                'message': f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué."
            }
        
        # 3. Vérifier la quantité disponible
        if quantite and quantite > stock_source.quantiter_dispo:
            return {
                'valide': False,
                'message': f"Quantité demandée ({quantite}) supérieure à la quantité disponible ({stock_source.quantiter_dispo})."
            }
        
        # 4. Vérifier les règles de zone (même logique que pour LPN)
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle SAP WM : pas de transfert direct depuis zone de transit vers zone de stockage
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'TRANSIT' and
                zone_dest.zone_type.type_code == 'STORAGE'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de transit vers zone de stockage nécessite une réception."
                }
            
            # Règle : pas de transfert depuis zone de stockage vers zone de réception
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'STORAGE' and
                zone_dest.zone_type.type_code == 'RECEPTION'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de stockage vers zone de réception non autorisé."
                }
        
        # 5. Vérifier que l'emplacement source n'est pas le même que la destination
        if stock_source.reference_emplacement_id == emplacement_dest.id:
            return {
                'valide': False,
                'message': "L'emplacement source et destination sont identiques."
            }
        
        return {'valide': True, 'message': 'Transfert valide'}


def validate_lpn(value):
    """
    Valide le format LPN (License Plate Number) selon les standards WMS.
    
    Format accepté :
    - Alphanumérique (lettres majuscules, chiffres, tirets)
    - Longueur entre 5 et 40 caractères
    - Pas d'espaces
    
    Args:
        value: La valeur à valider
        
    Raises:
        ValidationError: Si le format n'est pas valide
    """
    if not value:
        return  # Null/blank autorisé
    
    # Supprimer les espaces
    value = value.strip()
    
    if not value:
        return  # Chaîne vide après trim = OK
    
    # Vérifier que c'est alphanumérique avec tirets (format standard LPN)
    if not re.match(r'^[A-Z0-9-]+$', value):
        raise ValidationError(
            f"Le LPN doit être alphanumérique (lettres majuscules, chiffres, tirets). Reçu: {value}"
        )
    
    # Vérifier la longueur (entre 5 et 40 caractères)
    if len(value) < 5:
        raise ValidationError(
            f"Le LPN doit contenir au moins 5 caractères. Reçu: {value} ({len(value)} caractères)"
        )
    
    if len(value) > 40:
        raise ValidationError(
            f"Le LPN ne peut pas dépasser 40 caractères. Reçu: {value} ({len(value)} caractères)"
        )

