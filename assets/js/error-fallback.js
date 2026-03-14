// Système de fallback pour les erreurs et données non chargées
(function() {
    'use strict';
    
    // Fonction pour afficher un message de fallback si les données ne chargent pas
    window.showDataLoadError = function(containerSelector, retryFunction) {
        const container = $(containerSelector);
        if (container.length) {
            container.html(`
                <div class="alert alert-warning d-flex align-items-center" role="alert">
                    <i class="mdi mdi-alert-circle me-2 fs-4"></i>
                    <div class="flex-grow-1">
                        <h5 class="alert-heading mb-1">Erreur de chargement</h5>
                        <p class="mb-0">Les données n'ont pas pu être chargées. Veuillez réessayer.</p>
                    </div>
                    ${retryFunction ? `
                        <button type="button" class="btn btn-sm btn-warning ms-2" onclick="${retryFunction}">
                            <i class="mdi mdi-refresh me-1"></i>Réessayer
                        </button>
                    ` : ''}
                </div>
            `);
        }
    };
    
    // Fonction pour afficher un état vide
    window.showEmptyState = function(containerSelector, message, icon = 'mdi-information-outline') {
        const container = $(containerSelector);
        if (container.length) {
            container.html(`
                <div class="text-center py-5">
                    <i class="mdi ${icon} text-muted" style="font-size: 4rem;"></i>
                    <p class="text-muted mt-3 mb-0">${message || 'Aucune donnée disponible'}</p>
                </div>
            `);
        }
    };
    
    // Gestion des erreurs DataTables
    $(document).ready(function() {
        // Intercepter les erreurs DataTables
        $.fn.dataTable.ext.errMode = 'none';
        
        $(document).on('error.dt', function(e, settings, techNote, message) {
            console.error('DataTables error:', message);
            
            // Trouver le conteneur de la table
            const table = settings.nTable;
            const $table = $(table);
            const $container = $table.closest('.card-body, .table-responsive').parent();
            
            // Afficher un message d'erreur
            if ($container.length) {
                $table.hide();
                showDataLoadError($container, function() {
                    location.reload();
                });
            } else {
                showErrorToast(Messages.error.dataLoadError);
            }
        });
    });
    
    // Gestion des erreurs de chargement AJAX pour les KPIs
    window.handleKPIError = function(kpiContainerId) {
        const container = $('#' + kpiContainerId);
        if (container.length) {
            container.html(`
                <div class="text-center text-muted">
                    <i class="mdi mdi-alert-circle"></i>
                    <small>Données indisponibles</small>
                </div>
            `);
        }
    };
    
    // Fonction pour vérifier la connexion réseau
    window.checkNetworkConnection = function() {
        if (!navigator.onLine) {
            showErrorToast(Messages.error.networkError);
            return false;
        }
        return true;
    };
    
    // Écouter les événements de connexion/déconnexion
    window.addEventListener('online', function() {
        showInfoToast('Connexion rétablie');
    });
    
    window.addEventListener('offline', function() {
        showWarningToast('Connexion perdue. Vérifiez votre réseau.');
    });
})();

