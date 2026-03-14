// Gestionnaire d'erreurs AJAX global
$(document).ajaxError(function(event, xhr, settings, thrownError) {
    // Ne pas afficher d'erreur pour les requêtes silencieuses
    if (settings.silent || settings.suppressError) {
        return;
    }
    
    // Masquer le loading si présent
    if (typeof hideLoading === 'function') {
        hideLoading();
    }
    
    let message = Messages.error.unknownError;
    
    if (xhr.status === 0) {
        message = Messages.error.networkError;
    } else if (xhr.status === 400) {
        // Erreur de validation
        try {
            const response = JSON.parse(xhr.responseText);
            if (response && response.message) {
                message = response.message;
            } else if (response && response.error) {
                message = response.error;
            } else {
                message = 'Données invalides. Vérifiez les champs.';
            }
        } catch (e) {
            message = 'Données invalides. Vérifiez les champs.';
        }
    } else if (xhr.status === 403) {
        message = Messages.error.permissionDenied;
    } else if (xhr.status === 404) {
        message = Messages.error.resourceNotFound;
    } else if (xhr.status === 500) {
        message = Messages.error.serverError;
    }
    
    // Afficher l'erreur
    if (typeof showErrorToast === 'function') {
        showErrorToast(message);
    } else {
        alert('Erreur: ' + message);
    }
    
    // Logger l'erreur en développement
    if (typeof console !== 'undefined' && console.error) {
        console.error('AJAX Error:', {
            url: settings.url,
            status: xhr.status,
            error: thrownError,
            response: xhr.responseText
        });
    }
});

// Gestionnaire pour les requêtes AJAX réussies (masquer le loading)
$(document).ajaxSuccess(function(event, xhr, settings) {
    // Masquer le loading si présent (sauf si la requête est silencieuse)
    if (!settings.silent && typeof hideLoading === 'function') {
        // Petit délai pour éviter le clignotement
        setTimeout(hideLoading, 100);
    }
});

