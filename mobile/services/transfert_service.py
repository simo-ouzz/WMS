"""
Service centralisé pour les transferts mobiles.
Utilise les fonctions helper du module etat_stock pour garantir la cohérence avec SAP WM.
"""
from django.db import transaction
from uuid import uuid4
from master.models import Stock, MouvementStock, Emplacement
from master.validators import TransfertValidator
from etat_stock.views import (
    _determiner_lpn_transfert,
    _creer_filtre_destination,
    _creer_mouvement_transfert
)


class TransfertService:
    """
    Service centralisé pour les transferts mobiles.
    Utilise les fonctions helper du module etat_stock pour garantir la cohérence.
    """
    
    @staticmethod
    @transaction.atomic
    def transferer_article(
        stock_source,
        emplacement_dest,
        quantite,
        user,
        generer_nouveau_lpn=False,
        transfert_mobile=None
    ):
        """
        Transfère un article selon les règles SAP WM.
        
        Args:
            stock_source: Stock source à transférer
            emplacement_dest: Emplacement destination
            quantite: Quantité à transférer
            user: Utilisateur effectuant le transfert
            generer_nouveau_lpn: True si génération nouveau LPN pour transfert partiel
            transfert_mobile: TransfertMobile (optionnel) - Lien vers le transfert mobile
        
        Returns:
            dict: Résultat du transfert avec stock_dest et mouvement
        """
        # Validation selon règles SAP WM
        validation = TransfertValidator.valider_transfert_article(
            stock_source, emplacement_dest, quantite
        )
        if not validation['valide']:
            raise ValueError(validation['message'])
        
        # Déterminer si transfert partiel
        is_partial = quantite < stock_source.quantiter_dispo
        
        # Déterminer le LPN selon les règles SAP WM
        lpn_dest = _determiner_lpn_transfert(
            stock_source, is_partial, generer_nouveau_lpn
        )
        
        # Modifier quantité stock source
        stock_source.quantiter_dispo -= quantite
        
        # Filtre destination standardisé (inclut LPN)
        dest_filters = _creer_filtre_destination(
            reference_article=stock_source.reference_article,
            emplacement_dest=emplacement_dest,
            n_lot=stock_source.n_lot,
            dlc=stock_source.dlc,
            lpn=lpn_dest,
        )
        
        # Créer ou mettre à jour stock destination
        if Stock.objects.filter(**dest_filters).exists():
            stock_dest = Stock.objects.get(**dest_filters)
            stock_dest.quantiter_dispo += quantite
            stock_dest.lpn = lpn_dest
        else:
            stock_dest = Stock.objects.create(
                reference_article=stock_source.reference_article,
                quantiter_dispo=quantite,
                quantite_reserver=0,
                reference_emplacement=emplacement_dest,
                n_lot=stock_source.n_lot,
                dlc=stock_source.dlc,
                lpn=lpn_dest,
                observation=f'Transfer IN mobile depuis stock ID: {stock_source.id}'
            )
        
        stock_dest.save()
        stock_source.observation = f'Transfer OUT mobile vers stock ID: {stock_dest.id}'
        stock_source.save()
        
        # Créer mouvement via helper
        transfer_ref = str(uuid4())
        mouvement = _creer_mouvement_transfert(
            stock_dest=stock_dest,
            stock_source=stock_source,
            quantite=quantite,
            emplacement_dest=emplacement_dest,
            emplacement_source=stock_source.reference_emplacement,
            lpn=lpn_dest,
            reference_transfert=transfer_ref,
            user=user,
            transfert_mobile=transfert_mobile,  # ✅ NOUVEAU : Passer le transfert si disponible
        )
        
        return {
            'stock_dest': stock_dest,
            'mouvement': mouvement,
            'reference_transfert': transfer_ref,
            'lpn': lpn_dest,
        }
    
    @staticmethod
    @transaction.atomic
    def transferer_lpn_complet(
        lpn,
        emplacement_dest,
        emplacement_source,
        user,
        transfert_mobile=None
    ):
        """
        Transfère un LPN complet selon les règles SAP WM.
        PAS DE VALIDATION ZONE pour transfert LPN (selon votre proposition).
        
        Args:
            lpn: LPN à transférer
            emplacement_dest: Emplacement destination
            emplacement_source: Emplacement source
            user: Utilisateur effectuant le transfert
            transfert_mobile: TransfertMobile (optionnel) - Lien vers le transfert mobile
        
        Returns:
            dict: Résultat avec nombre d'articles et référence transfert
        """
        # Validation LPN
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0,
            reference_emplacement=emplacement_source
        )
        
        if not stocks_lpn.exists():
            raise ValueError(
                f"LPN {lpn} non trouvé ou vide à l'emplacement {emplacement_source.reference_emplacement}"
            )
        
        # ❌ PAS DE VALIDATION ZONE pour transfert LPN (selon votre proposition)
        
        # Vérifier que source != destination
        if emplacement_source.id == emplacement_dest.id:
            raise ValueError("L'emplacement source et destination doivent être différents")
        
        # Référence unique pour regrouper les mouvements
        transfer_ref = str(uuid4())
        articles_transferes = []
        
        for stock in stocks_lpn:
            # Filtre destination standardisé
            dest_filters = _creer_filtre_destination(
                reference_article=stock.reference_article,
                emplacement_dest=emplacement_dest,
                n_lot=stock.n_lot,
                dlc=stock.dlc,
                lpn=lpn,  # Conserver le même LPN
            )
            
            # Créer ou mettre à jour stock destination
            if Stock.objects.filter(**dest_filters).exists():
                dest = Stock.objects.get(**dest_filters)
                dest.quantiter_dispo += stock.quantiter_dispo
            else:
                dest = Stock.objects.create(
                    reference_article=stock.reference_article,
                    quantiter_dispo=stock.quantiter_dispo,
                    quantite_reserver=0,
                    reference_emplacement=emplacement_dest,
                    n_lot=stock.n_lot,
                    dlc=stock.dlc,
                    lpn=lpn,
                    observation=f'Transfer IN LPN {lpn} mobile depuis {emplacement_source.reference_emplacement}'
                )
            
            dest.save()
            
            # Créer mouvement via helper
            _creer_mouvement_transfert(
                stock_dest=dest,
                stock_source=stock,
                quantite=stock.quantiter_dispo,
                emplacement_dest=emplacement_dest,
                emplacement_source=stock.reference_emplacement,
                lpn=lpn,
                reference_transfert=transfer_ref,  # Même référence pour tous
                user=user,
                transfert_mobile=transfert_mobile,  # ✅ NOUVEAU : Passer le transfert si disponible
            )
            
            # ✅ Sauvegarder la quantité AVANT modification (correction bug)
            quantite_transferee = stock.quantiter_dispo
            
            # Mettre à jour stock source
            stock.quantiter_dispo = 0
            stock.observation = f'LPN {lpn} transféré mobile vers {emplacement_dest.reference_emplacement}'
            stock.save()
            
            # ✅ Utiliser la quantité sauvegardée (correction bug)
            articles_transferes.append({
                'article': dest.reference_article.reference_article if dest.reference_article else '',
                'quantite': quantite_transferee  # ✅ Utiliser la valeur sauvegardée avant modification
            })
        
        return {
            'nombre_articles': len(articles_transferes),
            'articles_transferes': articles_transferes,
            'reference_transfert': transfer_ref,
            'lpn': lpn,
        }

