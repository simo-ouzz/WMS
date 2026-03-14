"""
Utilitaires de génération et de validation LPN (License Plate Number)
Conformes aux pratiques SAP WM/EWM.
"""
from datetime import datetime

from django.core.exceptions import ValidationError
from django.db import transaction

from master.models import MouvementStock, Stock, Parametrage, LpnPool
from master.validators import validate_lpn


class LpnGenerationError(Exception):
    """Erreur générique de génération LPN."""


class LpnCollisionError(LpnGenerationError):
    """Collision détectée lors de la génération LPN."""


def _is_unique(candidate: str) -> bool:
    """Vérifie l'unicité globale du LPN dans Stock, MouvementStock et LpnPool."""
    return not (
        Stock.objects.filter(lpn=candidate).exists()
        or MouvementStock.objects.filter(lpn=candidate).exists()
        or LpnPool.objects.filter(code=candidate).exists()
    )


def generate_unique_lpn(prefix: str = "LPN", date=None, warehouse_code: str | None = None, max_retries: int = 10) -> str:
    """
    Génère un LPN unique au format <prefix>-YYYYMMDD-NNNNN.
    Supporte un code entrepôt optionnel et un retry limité.
    """
    date_str = (date or datetime.now()).strftime("%Y%m%d")
    if warehouse_code:
        prefix = f"{prefix}-{warehouse_code}"
    base = f"{prefix}-{date_str}-"

    for attempt in range(max_retries):
        # Récupérer le dernier LPN généré (Stock, Mouvement, LpnPool)
        last_stock = (
            Stock.objects.filter(lpn__startswith=base)
            .order_by("-lpn")
            .first()
        )
        last_move = (
            MouvementStock.objects.filter(lpn__startswith=base)
            .order_by("-lpn")
            .first()
        )
        last_pool = (
            LpnPool.objects.filter(code__startswith=base)
            .order_by("-code")
            .first()
        )

        last_candidates = [
            obj.lpn for obj in [last_stock, last_move] if obj and getattr(obj, "lpn", None)
        ]
        if last_pool and last_pool.code:
            last_candidates.append(last_pool.code)

        last = max(last_candidates) if last_candidates else None

        seq = 1
        if last:
            try:
                seq = int(str(last).split("-")[-1]) + 1
            except (ValueError, IndexError):
                seq = 1

        candidate = f"{base}{seq:05d}"
        if _is_unique(candidate):
            return candidate

        if attempt == max_retries - 1:
            raise LpnCollisionError(
                f"Impossible de générer un LPN unique après {max_retries} tentatives"
            )

    raise LpnGenerationError("Erreur inattendue lors de la génération LPN")


def generate_unique_lpn_metier(type_operation: str, date=None, warehouse_code: str | None = None) -> str:
    """
    Génère un LPN avec préfixe métier.
    Exemples : TRANSFERT -> TRAN, RECEPTION -> LPN, RETOUR -> RET.
    """
    prefixes = {
        "TRANSFERT": "TRAN",
        "RECEPTION": "LPN",
        "RETOUR": "RET",
        "CROSSDOCK": "XDOCK",
        "PREPARATION": "PREP",
    }
    # Vérifier le paramétrage global : si use_prefix_metier décoché, toujours LPN
    try:
        param = Parametrage.get_solo()
        use_metier = bool(getattr(param, "use_prefix_metier", False))
    except Exception:
        use_metier = False

    if not use_metier:
        prefix = "LPN"
    else:
        prefix = prefixes.get(type_operation.upper(), "LPN") if type_operation else "LPN"

    return generate_unique_lpn(prefix=prefix, date=date, warehouse_code=warehouse_code)


def generate_unique_lpn_pool(prefix: str = "LPNP", date=None, warehouse_code: str | None = None) -> str:
    """
    Génère un LPN pour le pool de pré-impression avec préfixe dédié (par défaut PRN).
    Utilise la même logique d'unicité globale (Stock/Mouvement/LpnPool).
    """
    return generate_unique_lpn(prefix=prefix, date=date, warehouse_code=warehouse_code)


@transaction.atomic
def generate_batch_lpn(nb: int, prefix: str = "LPN", date=None, warehouse_code: str | None = None) -> list[str]:
    """
    Génère un lot de LPN de manière atomique.
    Retourne la liste des codes générés.
    """
    generated: list[str] = []
    for _ in range(nb):
        lpn = generate_unique_lpn(prefix=prefix, date=date, warehouse_code=warehouse_code)
        generated.append(lpn)
    return generated


@transaction.atomic
def generate_batch_lpn_pool(nb: int, prefix: str = "LPNP", date=None, warehouse_code: str | None = None) -> list[str]:
    """
    Génère un lot de LPN pour le pool de pré-impression de manière atomique.
    Vérifie l'unicité dans LpnPool avant chaque génération pour éviter les doublons.
    Retourne la liste des codes générés.
    """
    from master.models import LpnPool
    
    generated: list[str] = []
    date_str = (date or datetime.now()).strftime("%Y%m%d")
    if warehouse_code:
        prefix = f"{prefix}-{warehouse_code}"
    base = f"{prefix}-{date_str}-"
    
    # Récupérer le dernier LPN dans le pool pour ce préfixe/date
    last_pool = (
        LpnPool.objects.filter(code__startswith=base)
        .order_by("-code")
        .first()
    )
    
    seq = 1
    if last_pool and last_pool.code:
        try:
            seq = int(last_pool.code.split("-")[-1]) + 1
        except (ValueError, IndexError):
            seq = 1
    
    for i in range(nb):
        max_retries = 10
        for attempt in range(max_retries):
            candidate = f"{base}{seq:05d}"
            
            # Vérifier l'unicité globale (Stock, Mouvement, LpnPool)
            if _is_unique(candidate):
                generated.append(candidate)
                seq += 1
                break
            
            # Si collision, incrémenter et réessayer
            seq += 1
            if attempt == max_retries - 1:
                raise LpnCollisionError(
                    f"Impossible de générer un LPN unique après {max_retries} tentatives pour le {i+1}ème LPN"
                )
    
    return generated


def valider_lpn_scanne(lpn: str, mode_strict: bool = True) -> dict:
    """
    Valide un LPN scanné selon la politique de l'entrepôt.
    mode_strict=True : le LPN doit être dans le pool (pré-imprimé) et disponible.
    """
    from master.models import LpnPool  # import local pour éviter les cycles

    # Format
    try:
        validate_lpn(lpn)
    except ValidationError as e:
        return {"valide": False, "message": f"Format LPN invalide : {str(e)}"}

    # Unicité globale
    if not _is_unique(lpn):
        return {"valide": False, "message": f"Le LPN {lpn} est déjà utilisé dans le système"}

    lpn_pool = LpnPool.objects.filter(code=lpn).first()

    if mode_strict:
        if not lpn_pool:
            return {
                "valide": False,
                "dans_pool": False,
                "message": f"Le LPN {lpn} n'est pas dans le pool de pré-impression",
            }
        if lpn_pool.statut != "DISPONIBLE":
            return {
                "valide": False,
                "dans_pool": True,
                "statut": lpn_pool.statut,
                "message": f"Le LPN {lpn} n'est pas disponible (statut: {lpn_pool.statut})",
            }

    return {
        "valide": True,
        "dans_pool": lpn_pool is not None,
        "statut": lpn_pool.statut if lpn_pool else None,
        "message": "LPN valide",
    }

