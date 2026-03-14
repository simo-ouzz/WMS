// Messages centralisés en français pour le système WMS
const Messages = {
    // Messages de succès
    success: {
        // CRUD Commande
        commandeCreated: 'Commande créée avec succès',
        commandeUpdated: 'Commande modifiée avec succès',
        commandeDeleted: 'Commande supprimée avec succès',
        commandeValidated: 'Commande validée avec succès',
        commandeClotured: 'Commande clôturée avec succès',
        commandeDelivered: 'Commande livrée avec succès',
        
        // CRUD Articles Commande
        articleAdded: 'Article ajouté avec succès',
        articleUpdated: 'Article modifié avec succès',
        articleDeleted: 'Article supprimé avec succès',
        ligneValidated: 'Ligne validée avec succès',
        
        // Opérations Préparation
        preparationLaunched: 'Préparation lancée avec succès',
        preparationValidated: 'Préparation validée avec succès',
        preparationLaunchedPDA: 'Préparation lancée sur PDA avec succès',
        recolteSerieLaunched: 'Récolte série lancée sur PDA avec succès',
        
        // CRUD Réception
        receptionCreated: 'Réception créée avec succès',
        receptionUpdated: 'Réception modifiée avec succès',
        receptionDeleted: 'Réception supprimée avec succès',
        receptionValidated: 'Réception validée avec succès',
        receptionLaunched: 'Réception lancée avec succès - Vous pouvez maintenant valider les articles',
        receptionDechargementValidated: 'Détails réception validés avec succès - Les articles sont prêts pour le rangement',
        receptionClotured: 'Réception clôturée avec succès',
        
        // CRUD Produits Réception
        produitAdded: 'Produit ajouté avec succès',
        produitUpdated: 'Produit modifié avec succès',
        produitDeleted: 'Produit supprimé avec succès',
        
        // Opérations Rangement
        articleRanged: 'Article rangé avec succès',
        articlesRanged: 'Article(s) rangé(s) avec succès',
        
        // Opérations Stock/LPN
        lpnGenerated: 'LPN généré avec succès',
        lpnTransferred: 'LPN transféré avec succès',
        lpnPoolUpdated: 'Pool LPN mis à jour avec succès',
        
        // Opérations générales
        dataSaved: 'Données enregistrées avec succès',
        actionCompleted: 'Action effectuée avec succès',
        importCompleted: 'Import terminé avec succès',
        autoSaveSuccess: 'Sauvegarde automatique réussie'
    },
    
    // Messages d'erreur
    error: {
        // Erreurs générales
        default: "Une erreur inattendue est survenue.",
        network: "Erreur réseau. Veuillez vérifier votre connexion.",
        server: "Erreur serveur. Veuillez réessayer plus tard.",
        unknownError: 'Une erreur est survenue. Veuillez réessayer.',
        networkError: 'Problème de connexion. Vérifiez votre réseau.',
        serverError: 'Erreur serveur. Contactez l\'administrateur.',
        dataLoadError: 'Erreur lors du chargement des données',
        actionFailed: 'L\'action a échoué. Veuillez réessayer.',
        
        // Erreurs validation
        fieldRequired: 'Ce champ est obligatoire',
        fieldsRequired: 'Veuillez compléter tous les champs obligatoires',
        invalidInput: "Saisie invalide. Veuillez vérifier vos données.",
        invalidDate: 'Date invalide. Format attendu : DD/MM/YYYY',
        invalidNumber: 'Nombre invalide',
        invalidQuantity: 'La quantité doit être supérieure à 0',
        validationRequired: 'Veuillez valider toutes les lignes avant de continuer',
        
        // Erreurs articles
        lotRequired: 'Le numéro de lot est obligatoire pour cet article',
        dlcRequired: "La date limite de consommation est obligatoire pour cet article !",
        stockInsufficient: 'Stock insuffisant pour {article} (demandé: {qty_demande}, disponible: {qty_dispo})',
        
        // Erreurs emplacement
        destinationRequired: "Veuillez sélectionner un emplacement destination.",
        emplacementRequired: "Veuillez sélectionner un emplacement.",
        lpnNotFound: "Ce stock n'a pas de LPN associé.",
        
        // Erreurs import
        importFormatInvalid: 'Format de fichier invalide',
        importColumnMissing: 'Colonne {colonne} manquante',
        importDuplicate: '{type} {reference} existe déjà',
        importPartialSuccess: 'Import partiel : {success} ligne(s) importée(s), {errors} erreur(s)',
        importNoData: 'Aucun détail article détecté',
        
        // Erreurs préparation
        noPreparationAvailable: 'Aucune préparation disponible',
        preparationCannotLaunch: 'Aucune préparation ne peut être lancée (problèmes de disponibilité)',
        preparationWrongStatus: 'La commande doit être en statut "{statut}" pour cette action',
        recolteSerieAlreadyClosed: 'La récolte série est déjà clôturée',
        noRecolteSerieNeeded: 'Aucune ligne de commande ne nécessite de récolte de numéros de série',
        
        // Erreurs LPN
        lpnParamsInvalid: 'Vérifiez les paramètres de génération LPN',
        lpnNoneGenerated: 'Aucun LPN n\'a pu être généré',
        lpnGenerationFailed: 'Erreur lors de la génération du LPN',
        
        // Erreurs permissions
        notAuthorized: "Vous n'êtes pas autorisé à effectuer cette action.",
        permissionDenied: 'Vous n\'avez pas les permissions nécessaires pour cette action',
        notFound: "La ressource demandée n'a pas été trouvée.",
        resourceNotFound: 'Ressource non trouvée'
    },
    
    // Messages de confirmation
    confirm: {
        deleteArticle: 'Êtes-vous sûr de vouloir supprimer cet article ?',
        deleteCommande: 'Êtes-vous sûr de vouloir supprimer cette commande ?',
        deleteReception: 'Êtes-vous sûr de vouloir supprimer cette réception ?',
        validateCommande: 'Êtes-vous sûr de vouloir valider cette commande ?',
        clotureCommande: 'Êtes-vous sûr de vouloir clôturer cette commande ?',
        cancelAction: 'Êtes-vous sûr de vouloir annuler cette action ?'
    },
    
    // Messages d'information
    info: {
        loading: 'Chargement en cours...',
        processing: 'Traitement en cours...',
        saving: 'Enregistrement en cours...',
        pleaseWait: 'Veuillez patienter...',
        searchResults: '{count} résultat(s) trouvé(s)',
        dataRefreshed: 'Données actualisées',
        noDataToValidate: 'Aucune donnée à valider'
    },
    
    // Messages d'avertissement
    warning: {
        stockLow: 'Attention : Stock faible pour l\'article {article}',
        deliveryDatePassed: 'Attention : Date de livraison dépassée',
        importPartialErrors: 'Attention : {count} ligne(s) en erreur lors de l\'import',
        validationIncomplete: 'Merci de valider toutes les lignes Détail Commande!',
        noPreparationToLaunch: 'Aucune préparation disponible à lancer.',
        formatInvalid: 'Format invalide',
        fileFormatInvalid: 'Format de fichier invalide'
    }
};

