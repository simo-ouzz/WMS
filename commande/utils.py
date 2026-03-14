from django.db.models import Sum, Q
from django.db import transaction
from django.utils import timezone
from master.models import Stock
from commande.models import Preparation, Commande
import logging

logger = logging.getLogger(__name__)


def get_total_stock_available(article, n_lot=None, commande_id=None):
    """
    Calcule le stock total disponible pour un article (tous emplacements confondus).
    Consolide simplement les quantités disponibles (quantiter_dispo) de tous les stocks.
    
    Args:
        article: Instance de Article
        n_lot: Numéro de lot (si traçabilité requise)
        commande_id: ID de la commande (non utilisé, conservé pour compatibilité)
    
    Returns:
        dict: {
            'total_available': int,  # Quantité totale disponible (somme de quantiter_dispo)
            'sufficient': bool,      # True si total_available >= 0 (au moins un stock existe)
            'has_stock': bool        # True si au moins un stock existe
        }
    """
    if not article:
        return {
            'total_available': 0,
            'sufficient': False,
            'has_stock': False
        }
    
    # Filtrer les stocks selon la traçabilité
    stock_queryset = Stock.objects.filter(
        reference_article=article,
        reference_emplacement__statut_emplacement='ACTIVER'
    )
    
    # Filtrer par lot si traçabilité requise
    if article.tracabilite and 'LOT' in article.tracabilite.upper():
        if n_lot:
            stock_queryset = stock_queryset.filter(n_lot=n_lot)
        else:
            # Si traçabilité requise mais pas de lot spécifié, prendre tous les stocks avec lot
            stock_queryset = stock_queryset.exclude(n_lot__isnull=True).exclude(n_lot='')
    
    # Exclure les emplacements Z.M (zone de manutention)
    stock_queryset = stock_queryset.exclude(
        reference_emplacement__reference_emplacement='Z.M'
    )
    
    if not stock_queryset.exists():
        return {
            'total_available': 0,
            'sufficient': False,
            'has_stock': False
        }
    
    # Consolider simplement les quantités disponibles (quantiter_dispo)
    total_available = sum(stock.quantiter_dispo or 0 for stock in stock_queryset)
    
    return {
        'total_available': total_available,
        'sufficient': total_available > 0,
        'has_stock': True
    }


def generate_commande_reference(commande=None, format_type='YEAR_SEQUENCE'):
    """
    Génère une référence de commande unique.
    Format par défaut : CMD-YYYY-XXXXX (séquence globale annuelle)
    
    Args:
        commande: Instance de Commande (optionnel, pour utiliser magasin/client si format le nécessite)
        format_type: Type de format ('YEAR_SEQUENCE', 'DATE_SEQUENCE', 'MAGASIN_DATE', 'CLIENT_DATE')
    
    Returns:
        str: Référence de commande unique
    """
    today = timezone.now().date()
    year = today.year
    
    if format_type == 'YEAR_SEQUENCE':
        # Format: CMD-YYYY-XXXXX
        prefix = f"CMD-{year}"
        
        # Trouver le dernier numéro de séquence pour cette année
        with transaction.atomic():
            # Récupérer toutes les commandes avec le préfixe pour trouver le maximum numérique
            commandes = Commande.objects.filter(
                n_commande__startswith=prefix
            ).select_for_update().values_list('n_commande', flat=True)
            
            max_sequence = 0
            for n_commande in commandes:
                if n_commande:
                    try:
                        # Extraire le numéro de séquence (dernière partie après le dernier tiret)
                        sequence = int(n_commande.split('-')[-1])
                        if sequence > max_sequence:
                            max_sequence = sequence
                    except (ValueError, IndexError):
                        # Ignorer les formats incorrects
                        continue
            
            # Incrémenter pour obtenir le prochain numéro
            next_sequence = max_sequence + 1
            
            # Formater avec 5 chiffres (00001, 00002, etc.)
            reference = f"{prefix}-{next_sequence:05d}"
            
            # Vérifier l'unicité (double vérification avec retry en cas de collision)
            max_retries = 10
            retry_count = 0
            while Commande.objects.filter(n_commande=reference).exists() and retry_count < max_retries:
                # Si doublon (cas très rare), incrémenter
                next_sequence += 1
                reference = f"{prefix}-{next_sequence:05d}"
                retry_count += 1
            
            if retry_count >= max_retries:
                logger.error(f"Impossible de générer une référence unique après {max_retries} tentatives")
                raise ValueError(f"Impossible de générer une référence unique pour le préfixe {prefix}")
            
            return reference
    
    else:
        # Par défaut, utiliser YEAR_SEQUENCE
        return generate_commande_reference(commande, 'YEAR_SEQUENCE')

