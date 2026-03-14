"""
Utilitaires pour la gestion des statuts et synchronisation entre modèles.
"""

import logging
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)


class StatutMappingError(Exception):
    """Exception personnalisée pour les erreurs de mapping de statut"""
    pass


class StatutMapping:
    """
    Mapping clair entre les statuts des différents modèles.
    Gère les transitions autorisées et la synchronisation automatique.
    """
    
    # Mapping Preparation → Detail_commandeMobile
    PREPARATION_TO_DETAIL = {
        'PREPARATION': 'En attente',
        'PREPARER': 'Preparer',
    }
    
    # Mapping Detail_commandeMobile → Preparation (lors de la validation)
    DETAIL_TO_PREPARATION = {
        'En attente': 'PREPARATION',
        'Preparer': 'PREPARER',
    }
    
    # Transitions autorisées pour Detail_commandeMobile
    # Workflow direct : 'En attente' → 'Preparer' (sans étape intermédiaire "En cours")
    DETAIL_TRANSITIONS = {
        'En attente': ['Preparer'],  # Transition directe uniquement
        'Preparer': [],  # État final
    }
    
    # Transitions autorisées pour CommandeMobile
    COMMANDE_MOBILE_TRANSITIONS = {
        'En attente': ['En cours'],
        'En cours': ['Cloturer'],
        'Cloturer': [],  # État final
    }
    
    # Transitions autorisées pour Preparation
    PREPARATION_TRANSITIONS = {
        'Creer': ['Valider', 'DISPONIBLE', 'NON DISPONIBLE'],
        'Valider': ['DISPONIBLE', 'NON DISPONIBLE', 'PREPARATION'],
        'DISPONIBLE': ['PREPARATION'],
        'NON DISPONIBLE': ['DISPONIBLE', 'PREPARATION'],
        'PREPARATION': ['PREPARER'],
        'PREPARER': [],  # État final
    }
    
    # Transitions autorisées pour Commande (web)
    COMMANDE_TRANSITIONS = {
        'Creer': ['En cours', 'Suprimer'],
        'En cours': ['A Preparer', 'Suprimer'],
        'A Preparer': ['En Preparation', 'En cours'],
        'En Preparation': ['Preparer', 'En cours'],  # En cours si annulation
        'Preparer': ['Livraison'],
        'Livraison': ['Livrer'],
        'Livrer': ['Archiver'],
        'Suprimer': [],  # État final
        'Archiver': [],  # État final
    }
    
    @classmethod
    def can_transition(cls, model_name, from_status, to_status):
        """
        Vérifie si une transition est autorisée.
        
        Args:
            model_name: Nom du modèle ('Detail_commandeMobile', 'CommandeMobile', 'Preparation', 'Commande')
            from_status: Statut actuel
            to_status: Nouveau statut
            
        Returns:
            bool: True si la transition est autorisée
        """
        if model_name == 'Detail_commandeMobile':
            return to_status in cls.DETAIL_TRANSITIONS.get(from_status, [])
        elif model_name == 'CommandeMobile':
            return to_status in cls.COMMANDE_MOBILE_TRANSITIONS.get(from_status, [])
        elif model_name == 'Preparation':
            return to_status in cls.PREPARATION_TRANSITIONS.get(from_status, [])
        elif model_name == 'Commande':
            return to_status in cls.COMMANDE_TRANSITIONS.get(from_status, [])
        return False
    
    @classmethod
    def get_initial_detail_status(cls, preparation_status):
        """
        Retourne le statut initial de Detail_commandeMobile selon le statut de Preparation.
        
        Args:
            preparation_status: Statut de Preparation
            
        Returns:
            str: Statut initial pour Detail_commandeMobile ou None si non applicable
        """
        if preparation_status == 'PREPARATION':
            return 'En attente'
        return None
    
    @classmethod
    def sync_detail_from_preparation(cls, detail_mobile, preparation, force=False):
        """
        Synchronise Detail_commandeMobile depuis Preparation.
        
        Args:
            detail_mobile: Instance de Detail_commandeMobile
            preparation: Instance de Preparation
            force: Si True, force la synchronisation même si déjà synchronisé
        """
        if not preparation:
            logger.warning(f"Preparation None pour Detail_commandeMobile {detail_mobile.id}")
            return
        
        prep_status = preparation.statut_preparation
        detail_status = detail_mobile.statut_detail_commande
        
        if prep_status == 'PREPARATION':
            # Preparation en PREPARATION : Detail doit être 'En attente'
            if detail_status != 'En attente':
                if force:
                    detail_mobile.statut_detail_commande = 'En attente'
                    detail_mobile.date_statut_en_attente = timezone.now()
                    detail_mobile.save(update_fields=['statut_detail_commande', 'date_statut_en_attente'])
                    logger.info(f"Synchronisation forcée: Detail_commandeMobile {detail_mobile.id} → 'En attente'")
        elif prep_status == 'PREPARER':
            # Preparation préparée : Detail doit être 'Preparer'
            # Force la synchronisation si le statut est différent (corrige les incohérences)
            if detail_status != 'Preparer':
                old_detail_status = detail_status
                detail_mobile.statut_detail_commande = 'Preparer'
                if not detail_mobile.date_statut_preparer:
                    detail_mobile.date_statut_preparer = timezone.now()
                detail_mobile.save(update_fields=['statut_detail_commande', 'date_statut_preparer'])
                logger.info(
                    f"Synchronisation: Detail_commandeMobile {detail_mobile.id} "
                    f"'{old_detail_status}' → 'Preparer' (depuis Preparation {preparation.id} en 'PREPARER')"
                )
            elif force:
                # Force la mise à jour même si déjà 'Preparer' (pour mettre à jour les dates)
                if not detail_mobile.date_statut_preparer:
                    detail_mobile.date_statut_preparer = timezone.now()
                    detail_mobile.save(update_fields=['date_statut_preparer'])
    
    @classmethod
    def sync_preparation_from_detail(cls, detail_mobile, preparation, force=False):
        """
        Synchronise Preparation depuis Detail_commandeMobile.
        
        Args:
            detail_mobile: Instance de Detail_commandeMobile
            preparation: Instance de Preparation
            force: Si True, force la synchronisation même si déjà synchronisé
        """
        if not preparation:
            logger.warning(f"Preparation None pour Detail_commandeMobile {detail_mobile.id}")
            return
        
        detail_status = detail_mobile.statut_detail_commande
        prep_status = preparation.statut_preparation
        
        if detail_status == 'Preparer':
            # Detail préparé : Preparation doit être 'PREPARER'
            if prep_status != 'PREPARER' or force:
                old_status = prep_status
                preparation.statut_preparation = 'PREPARER'
                if not preparation.date_statut_preparer:
                    preparation.date_statut_preparer = timezone.now()
                preparation.save(update_fields=['statut_preparation', 'date_statut_preparer'])
                logger.info(
                    f"Synchronisation: Preparation {preparation.id} "
                    f"'{old_status}' → 'PREPARER' (depuis Detail_commandeMobile {detail_mobile.id})"
                )
        elif detail_status == 'En attente':
            # Detail en attente : Preparation doit être 'PREPARATION'
            if prep_status not in ('PREPARATION', 'PREPARER'):
                if force:
                    old_status = prep_status
                    preparation.statut_preparation = 'PREPARATION'
                    preparation.save(update_fields=['statut_preparation'])
                    logger.info(
                        f"Synchronisation forcée: Preparation {preparation.id} "
                        f"'{old_status}' → 'PREPARATION'"
                    )
    
    @classmethod
    def validate_sync_consistency(cls, detail_mobile, preparation):
        """
        Valide la cohérence entre Detail_commandeMobile et Preparation.
        
        Args:
            detail_mobile: Instance de Detail_commandeMobile
            preparation: Instance de Preparation
            
        Returns:
            tuple: (is_consistent: bool, errors: list)
        """
        errors = []
        
        if not preparation:
            return False, ["Preparation manquante pour Detail_commandeMobile"]
        
        detail_status = detail_mobile.statut_detail_commande
        prep_status = preparation.statut_preparation
        
        # Règles de cohérence
        if prep_status == 'PREPARER' and detail_status != 'Preparer':
            errors.append(
                f"Incohérence: Preparation est 'PREPARER' mais Detail_commandeMobile est '{detail_status}'"
            )
        
        if detail_status == 'Preparer' and prep_status != 'PREPARER':
            errors.append(
                f"Incohérence: Detail_commandeMobile est 'Preparer' mais Preparation est '{prep_status}'"
            )
        
        if prep_status == 'PREPARATION' and detail_status != 'En attente':
            errors.append(
                f"Incohérence: Preparation est 'PREPARATION' mais Detail_commandeMobile est '{detail_status}'"
            )
        
        return len(errors) == 0, errors


def sync_commande_mobile_status(commande_mobile):
    """
    Synchronise le statut de CommandeMobile en fonction des statuts de ses Detail_commandeMobile.
    
    Règles de synchronisation :
    - Si au moins un Detail_commandeMobile est 'Preparer' → CommandeMobile = 'En cours'
    - Si tous les Detail_commandeMobile sont 'Preparer' → CommandeMobile = 'Cloturer'
    - Si tous les Detail_commandeMobile sont 'En attente' → CommandeMobile = 'En attente'
    - Si CommandeMobile est 'Creer' et qu'il y a des tâches → CommandeMobile = 'En attente'
    
    Args:
        commande_mobile: Instance de CommandeMobile
    
    Returns:
        tuple: (status_changed: bool, old_status: str, new_status: str)
    """
    from mobile.models import Detail_commandeMobile
    
    if not commande_mobile:
        return False, None, None
    
    old_status = commande_mobile.statut_commande
    details = Detail_commandeMobile.objects.filter(commande=commande_mobile)
    
    if not details.exists():
        # Pas de détails, garder le statut actuel
        return False, old_status, old_status
    
    # Compter les statuts
    statuts = details.values_list('statut_detail_commande', flat=True)
    statuts_list = list(statuts)
    
    # Règle 1 : Si tous les détails sont 'Preparer' → CommandeMobile = 'Cloturer' (priorité)
    all_preparer = all(s == 'Preparer' for s in statuts_list)
    if all_preparer and len(statuts_list) > 0:
        if commande_mobile.statut_commande != 'Cloturer':
            commande_mobile.statut_commande = 'Cloturer'
            if not commande_mobile.date_statut_cloturer:
                commande_mobile.date_statut_cloturer = timezone.now()
            commande_mobile.save(update_fields=['statut_commande', 'date_statut_cloturer'])
            logger.info(
                f"[SYNC STATUS] CommandeMobile {commande_mobile.id} : '{old_status}' → 'Cloturer' "
                f"(tous les détails sont préparés)"
            )
            return True, old_status, 'Cloturer'
    
    # Règle 2 : Si au moins un détail est 'Preparer' → CommandeMobile = 'En cours'
    # (Workflow direct : passage direct de "En attente" à "Preparer")
    if 'Preparer' in statuts_list:
        if commande_mobile.statut_commande != 'En cours':
            commande_mobile.statut_commande = 'En cours'
            if not commande_mobile.date_statut_en_cours:
                commande_mobile.date_statut_en_cours = timezone.now()
            commande_mobile.save(update_fields=['statut_commande', 'date_statut_en_cours'])
            logger.info(
                f"[SYNC STATUS] CommandeMobile {commande_mobile.id} : '{old_status}' → 'En cours' "
                f"(au moins un détail préparé - workflow direct)"
            )
            return True, old_status, 'En cours'
    
    # Règle 3 : Si tous les détails sont 'En attente' → CommandeMobile = 'En attente'
    all_en_attente = all(s == 'En attente' for s in statuts_list)
    if all_en_attente and len(statuts_list) > 0:
        if commande_mobile.statut_commande not in ('En attente', 'En cours', 'Cloturer'):
            commande_mobile.statut_commande = 'En attente'
            if not commande_mobile.date_statut_en_attente:
                commande_mobile.date_statut_en_attente = timezone.now()
            commande_mobile.save(update_fields=['statut_commande', 'date_statut_en_attente'])
            logger.info(
                f"[SYNC STATUS] CommandeMobile {commande_mobile.id} : '{old_status}' → 'En attente' "
                f"(tous les détails sont en attente)"
            )
            return True, old_status, 'En attente'
    
    # Règle 4 : Si CommandeMobile est None et qu'il y a des tâches → 'En attente'
    if commande_mobile.statut_commande is None:
        commande_mobile.statut_commande = 'En attente'
        if not commande_mobile.date_statut_en_attente:
            commande_mobile.date_statut_en_attente = timezone.now()
        commande_mobile.save(update_fields=['statut_commande', 'date_statut_en_attente'])
        logger.info(
            f"[SYNC STATUS] CommandeMobile {commande_mobile.id} : '{old_status}' → 'En attente' "
            f"(initialisation avec tâches)"
        )
        return True, old_status, 'En attente'
    
    return False, old_status, old_status


@transaction.atomic
def transition_statut(obj, nouveau_statut, date_field=None, validate=True, sync_related=True, user=None):
    """
    Transition de statut avec validation, mise à jour date et synchronisation automatique.
    
    Args:
        obj: Instance du modèle (Detail_commandeMobile, CommandeMobile, Preparation)
        nouveau_statut: Nouveau statut
        date_field: Nom du champ date à mettre à jour (ou mapping dict pour plusieurs champs)
        validate: Si True, valide la transition
        sync_related: Si True, synchronise les objets liés automatiquement
        user: Utilisateur effectuant la transition (pour logging)
        
    Returns:
        obj: Instance mise à jour
        
    Raises:
        StatutMappingError: Si la transition est invalide
        ValueError: Si les paramètres sont incorrects
    """
    model_name = obj.__class__.__name__
    
    # Récupérer l'ancien statut
    if hasattr(obj, 'statut_detail_commande'):
        old_status = obj.statut_detail_commande
        status_field = 'statut_detail_commande'
    elif hasattr(obj, 'statut_commande'):
        old_status = obj.statut_commande
        status_field = 'statut_commande'
    elif hasattr(obj, 'statut_preparation'):
        old_status = obj.statut_preparation
        status_field = 'statut_preparation'
    else:
        raise ValueError(f"Objet {model_name} n'a pas de champ statut reconnu")
    
    # Validation de la transition
    if validate:
        if not StatutMapping.can_transition(model_name, old_status, nouveau_statut):
            # Construire le message d'erreur avec les transitions autorisées
            if model_name == 'Detail_commandeMobile':
                allowed = StatutMapping.DETAIL_TRANSITIONS.get(old_status, [])
            elif model_name == 'CommandeMobile':
                allowed = StatutMapping.COMMANDE_MOBILE_TRANSITIONS.get(old_status, [])
            elif model_name == 'Preparation':
                allowed = StatutMapping.PREPARATION_TRANSITIONS.get(old_status, [])
            elif model_name == 'Commande':
                allowed = StatutMapping.COMMANDE_TRANSITIONS.get(old_status, [])
            else:
                allowed = []
            
            error_msg = (
                f"Transition invalide pour {model_name} (ID: {obj.id}): "
                f"'{old_status}' → '{nouveau_statut}'. "
                f"Transitions autorisées depuis '{old_status}': {allowed}"
            )
            logger.error(error_msg)
            raise StatutMappingError(error_msg)
    
    # Mettre à jour le statut
    setattr(obj, status_field, nouveau_statut)
    
    # Mettre à jour la/les date(s)
    if date_field:
        if isinstance(date_field, dict):
            # Mapping multiple de champs date
            for field, value in date_field.items():
                if value is True:
                    setattr(obj, field, timezone.now())
                elif value:
                    setattr(obj, field, value)
        else:
            # Champ date unique
            setattr(obj, date_field, timezone.now())
    
    # Sauvegarder
    update_fields = [status_field]
    if date_field:
        if isinstance(date_field, dict):
            update_fields.extend(date_field.keys())
        else:
            update_fields.append(date_field)
    obj.save(update_fields=update_fields)
    
    # Logging
    user_info = f" par user {user.id}" if user else ""
    logger.info(
        f"[TRANSITION STATUT] {model_name} {obj.id}{user_info}: "
        f"'{old_status}' → '{nouveau_statut}'"
    )
    
    # Synchronisation automatique des objets liés
    if sync_related:
        if model_name == 'Detail_commandeMobile':
            # Synchroniser avec Preparation
            if hasattr(obj, 'preparation') and obj.preparation:
                StatutMapping.sync_preparation_from_detail(obj, obj.preparation)
            
            # Synchroniser CommandeMobile
            if hasattr(obj, 'commande') and obj.commande:
                try:
                    sync_commande_mobile_status(obj.commande)
                except Exception as e:
                    logger.warning(f"Erreur lors de la synchronisation CommandeMobile: {e}")
        
        elif model_name == 'Preparation':
            # Synchroniser avec Detail_commandeMobile
            # Essayer d'abord la relation directe
            detail_mobile = None
            if hasattr(obj, 'detail_commande_mobile'):
                try:
                    detail_mobile = obj.detail_commande_mobile
                except Exception:
                    detail_mobile = None
            
            # Fallback : chercher par critères si la relation directe n'existe pas
            if detail_mobile is None:
                try:
                    from mobile.models import Detail_commandeMobile, CommandeMobile
                    # Chercher via la commande
                    if hasattr(obj, 'reference_commande') and obj.reference_commande:
                        commande = obj.reference_commande
                        if hasattr(commande, 'n_commande') and commande.n_commande:
                            cmd_mobile = CommandeMobile.objects.filter(
                                reference_commande=commande.n_commande
                            ).first()
                            if cmd_mobile and obj.reference_detail_commande:
                                detail_mobile = Detail_commandeMobile.objects.filter(
                                    commande=cmd_mobile,
                                    reference_article=obj.reference_detail_commande.reference_article,
                                    reference_emplacement=obj.reference_emplacement
                                ).first()
                except Exception as e:
                    logger.warning(f"Erreur lors de la recherche de Detail_commandeMobile pour Preparation {obj.id}: {e}")
                    detail_mobile = None
            
            if detail_mobile:
                StatutMapping.sync_detail_from_preparation(detail_mobile, obj, force=False)
    
    return obj

