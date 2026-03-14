// Gestionnaire de l'overlay de chargement
(function() {
    'use strict';
    
    // Créer l'overlay de chargement s'il n'existe pas
    function createLoadingOverlay() {
        if ($('#loadingOverlay').length === 0) {
            $('body').append(`
                <div class="loading-overlay" id="loadingOverlay" style="display: none;">
                    <div class="loading-spinner">
                        <div class="spinner-border text-primary" role="status" style="width: 3rem; height: 3rem;">
                            <span class="sr-only">Chargement...</span>
                        </div>
                        <p class="mt-3 text-white">Chargement en cours...</p>
                    </div>
                </div>
            `);
        }
    }
    
    // Styles pour l'overlay
    if (!$('#loadingOverlayStyles').length) {
        $('head').append(`
            <style id="loadingOverlayStyles">
                .loading-overlay {
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background-color: rgba(0, 0, 0, 0.6);
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    z-index: 9999;
                    backdrop-filter: blur(2px);
                }
                
                .loading-overlay .loading-spinner {
                    text-align: center;
                }
                
                .loading-overlay .spinner-border {
                    border-width: 0.3em;
                }
            </style>
        `);
    }
    
    // Fonctions globales pour afficher/masquer le loading
    window.showLoading = function(message) {
        createLoadingOverlay();
        const overlay = $('#loadingOverlay');
        if (message) {
            overlay.find('p').text(message);
        }
        overlay.fadeIn(200);
    };
    
    window.hideLoading = function() {
        $('#loadingOverlay').fadeOut(200);
    };
    
    // Initialiser au chargement du document
    $(document).ready(function() {
        createLoadingOverlay();
    });
})();

