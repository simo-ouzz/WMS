// Configuration Toastr en français pour le système WMS
// Toastr doit être chargé avant ce fichier

if (typeof toastr !== 'undefined') {
    toastr.options = {
        "closeButton": true,
        "debug": false,
        "newestOnTop": true,
        "progressBar": true,
        "positionClass": "toast-top-right",
        "preventDuplicates": true,
        "onclick": null,
        "showDuration": "300",
        "hideDuration": "1000",
        "timeOut": "3000", // 3 secondes pour les messages de succès
        "extendedTimeOut": "1000",
        "showEasing": "swing",
        "hideEasing": "linear",
        "showMethod": "fadeIn",
        "hideMethod": "fadeOut"
    };
    
    // Fonctions utilitaires pour afficher les notifications avec durées standardisées
    function showSuccessToast(message, title = 'Succès', timeout = 3000) {
        toastr.options.timeOut = timeout;
        toastr.success(message, title);
        // Restaurer timeout par défaut
        toastr.options.timeOut = 3000;
    }
    
    function showErrorToast(message, title = 'Erreur', timeout = 5000) {
        // Erreurs : 5 secondes pour permettre la lecture
        toastr.options.timeOut = timeout;
        toastr.error(message, title);
        // Restaurer timeout par défaut
        toastr.options.timeOut = 3000;
    }
    
    function showWarningToast(message, title = 'Attention', timeout = 4000) {
        // Warnings : 4 secondes
        toastr.options.timeOut = timeout;
        toastr.warning(message, title);
        // Restaurer timeout par défaut
        toastr.options.timeOut = 3000;
    }
    
    function showInfoToast(message, title = 'Information', timeout = 3000) {
        toastr.options.timeOut = timeout;
        toastr.info(message, title);
        // Restaurer timeout par défaut
        toastr.options.timeOut = 3000;
    }
    
    // Exposer les fonctions globalement
    window.showSuccessToast = showSuccessToast;
    window.showErrorToast = showErrorToast;
    window.showWarningToast = showWarningToast;
    window.showInfoToast = showInfoToast;
} else {
    // Fallback si Toastr n'est pas chargé
    console.warn('Toastr n\'est pas chargé. Les notifications ne fonctionneront pas.');
    
    // Fonctions de fallback avec alert
    window.showSuccessToast = function(message) {
        alert('✓ ' + message);
    };
    
    window.showErrorToast = function(message) {
        alert('✗ ' + message);
    };
    
    window.showWarningToast = function(message) {
        alert('⚠ ' + message);
    };
    
    window.showInfoToast = function(message) {
        alert('ℹ ' + message);
    };
}

