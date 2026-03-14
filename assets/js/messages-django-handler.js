// Gestionnaire pour convertir les messages Django en Toastr et éviter les doublons

$(document).ready(function() {
    // Fonction pour convertir les messages Django en Toastr
    function convertDjangoMessagesToToastr() {
        // Sélectionner tous les messages Django (alert Bootstrap)
        $('.alert[role="alert"]').each(function() {
            const $alert = $(this);
            const message = $alert.text().trim();
            const alertClass = $alert.attr('class');
            
            // Déterminer le type de message
            let toastType = 'info';
            let toastTitle = 'Information';
            
            if (alertClass.includes('alert-success')) {
                toastType = 'success';
                toastTitle = 'Succès';
            } else if (alertClass.includes('alert-danger')) {
                toastType = 'error';
                toastTitle = 'Erreur';
            } else if (alertClass.includes('alert-warning')) {
                toastType = 'warning';
                toastTitle = 'Attention';
            } else if (alertClass.includes('alert-info')) {
                toastType = 'info';
                toastTitle = 'Information';
            }
            
            // Afficher le toast seulement si le message n'est pas vide
            if (message && message.length > 0) {
                // Supprimer les icônes et boutons de fermeture du texte
                const cleanMessage = message
                    .replace(/[✓✗⚠ℹ]/g, '')
                    .replace(/Fermer/gi, '')
                    .trim();
                
                if (cleanMessage) {
                    // Afficher le toast
                    if (typeof showSuccessToast !== 'undefined' && toastType === 'success') {
                        showSuccessToast(cleanMessage, toastTitle);
                    } else if (typeof showErrorToast !== 'undefined' && toastType === 'error') {
                        showErrorToast(cleanMessage, toastTitle);
                    } else if (typeof showWarningToast !== 'undefined' && toastType === 'warning') {
                        showWarningToast(cleanMessage, toastTitle);
                    } else if (typeof showInfoToast !== 'undefined' && toastType === 'info') {
                        showInfoToast(cleanMessage, toastTitle);
                    }
                    
                    // Masquer l'alert Bootstrap après un court délai
                    setTimeout(function() {
                        $alert.fadeOut(300, function() {
                            $(this).remove();
                        });
                    }, 1000);
                }
            }
        });
    }
    
    // Exécuter au chargement de la page
    convertDjangoMessagesToToastr();
    
    // Écouter les nouveaux messages ajoutés dynamiquement
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                mutation.addedNodes.forEach(function(node) {
                    if (node.nodeType === 1 && $(node).hasClass('alert')) {
                        convertDjangoMessagesToToastr();
                    }
                });
            }
        });
    });
    
    // Observer les changements dans le body
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    // Fonction pour nettoyer les messages en double
    function removeDuplicateMessages() {
        const messages = [];
        $('.alert[role="alert"]').each(function() {
            const messageText = $(this).text().trim();
            if (messages.includes(messageText)) {
                $(this).remove();
            } else {
                messages.push(messageText);
            }
        });
    }
    
    // Nettoyer les doublons au chargement
    removeDuplicateMessages();
    
    // Nettoyer les doublons après conversion
    setTimeout(removeDuplicateMessages, 500);
});

