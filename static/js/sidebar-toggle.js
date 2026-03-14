// Gestion du toggle sidebar pour mobile
(function() {
    'use strict';
    
    $(document).ready(function() {
        // Créer le bouton toggle si on est sur mobile
        function createMobileToggle() {
            if ($('#sidebar-toggle-mobile').length === 0) {
                const toggleBtn = $('<button>', {
                    class: 'btn btn-sm btn-outline-secondary d-md-none me-2',
                    id: 'sidebar-toggle-mobile',
                    'aria-label': 'Afficher/Masquer le menu',
                    'aria-expanded': 'false',
                    html: '<i class="mdi mdi-menu"></i>'
                });
                
                // Insérer après le logo ou au début du header
                if ($('.navbar-brand-box').length) {
                    $('.navbar-brand-box').after(toggleBtn);
                } else if ($('#vertical-menu-btn').length) {
                    $('#vertical-menu-btn').before(toggleBtn);
                }
            }
        }
        
        // Créer le bouton au chargement
        createMobileToggle();
        
        // Toggle sidebar sur mobile
        $(document).on('click', '#sidebar-toggle-mobile', function() {
            $('body').toggleClass('sidebar-enable');
            const isExpanded = $('body').hasClass('sidebar-enable');
            $(this).attr('aria-expanded', isExpanded);
            
            // Changer l'icône
            const icon = $(this).find('i');
            if (isExpanded) {
                icon.removeClass('mdi-menu').addClass('mdi-close');
            } else {
                icon.removeClass('mdi-close').addClass('mdi-menu');
            }
        });
        
        // Fermer sidebar si on clique en dehors (mobile uniquement)
        $(window).on('resize', function() {
            if ($(window).width() >= 768) {
                $('body').removeClass('sidebar-enable');
                $('#sidebar-toggle-mobile').attr('aria-expanded', 'false')
                    .find('i').removeClass('mdi-close').addClass('mdi-menu');
            }
        });
        
        // Fermer sidebar au clic sur le contenu (mobile uniquement)
        $('.main-content').on('click', function(e) {
            if ($(window).width() < 768 && 
                $('body').hasClass('sidebar-enable') && 
                !$(e.target).closest('.vertical-menu, #sidebar-toggle-mobile').length) {
                $('body').removeClass('sidebar-enable');
                $('#sidebar-toggle-mobile').attr('aria-expanded', 'false')
                    .find('i').removeClass('mdi-close').addClass('mdi-menu');
            }
        });
        
        // Ajouter un overlay sur mobile quand sidebar est ouverte
        function addSidebarOverlay() {
            if ($('#sidebar-overlay').length === 0) {
                $('body').append('<div id="sidebar-overlay" class="sidebar-overlay"></div>');
            }
        }
        
        // Gérer l'overlay
        $(document).on('click', '#sidebar-toggle-mobile', function() {
            addSidebarOverlay();
            if ($('body').hasClass('sidebar-enable')) {
                $('#sidebar-overlay').fadeIn(200);
            } else {
                $('#sidebar-overlay').fadeOut(200);
            }
        });
        
        $(document).on('click', '#sidebar-overlay', function() {
            $('body').removeClass('sidebar-enable');
            $('#sidebar-toggle-mobile').attr('aria-expanded', 'false')
                .find('i').removeClass('mdi-close').addClass('mdi-menu');
            $(this).fadeOut(200);
        });
        
        // Styles pour l'overlay
        if (!$('#sidebarOverlayStyles').length) {
            $('head').append(`
                <style id="sidebarOverlayStyles">
                    .sidebar-overlay {
                        display: none;
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background-color: rgba(0, 0, 0, 0.5);
                        z-index: 998;
                    }
                    
                    @media (min-width: 768px) {
                        .sidebar-overlay {
                            display: none !important;
                        }
                    }
                </style>
            `);
        }
    });
})();

