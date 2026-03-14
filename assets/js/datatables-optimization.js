/**
 * Script d'optimisation globale pour DataTables
 * Applique les optimisations d'espace vertical sur toutes les pages
 */

(function($) {
    'use strict';

    /**
     * Optimise le header d'une datatable pour tout mettre sur une ligne
     * @param {string} tableId - ID de la table DataTable
     * @param {string} customHeaderId - ID du conteneur personnalisé (optionnel)
     * @param {string} tableTitle - Titre à afficher (optionnel)
     */
    function optimizeDatatableHeader(tableId, customHeaderId, tableTitle) {
        const table = $(tableId);
        if (!table.length) return;

        const wrapper = table.closest('.card-body, .table-responsive').parent();
        let customHeader = customHeaderId ? $(customHeaderId) : null;

        // Créer le header personnalisé s'il n'existe pas
        if (!customHeader || !customHeader.length) {
            const cardBody = wrapper.find('.card-body').first();
            if (!cardBody.length) return;

            // Chercher le titre existant ou créer un header personnalisé
            const existingTitle = cardBody.find('h4.card-title, h5.card-title').first();
            if (existingTitle.length) {
                customHeader = $('<div>', {
                    id: customHeaderId || tableId.replace('#', '') + '-header-custom',
                    class: 'd-flex align-items-center justify-content-between flex-wrap gap-2 mb-2',
                    style: 'min-height: 32px;'
                });
                
                const titleText = tableTitle || existingTitle.text().trim();
                existingTitle.replaceWith(
                    $('<div>', {
                        class: 'd-flex align-items-center gap-2 flex-wrap'
                    }).append(
                        $('<h6>', {
                            class: 'mb-0',
                            style: 'font-size: 14px; font-weight: 600;',
                            text: titleText
                        })
                    )
                );
                
                cardBody.prepend(customHeader);
            }
        }

        // Fonction pour réorganiser les éléments
        function reorganizeElements() {
            const dtWrapper = table.closest('.dataTables_wrapper');
            if (!dtWrapper.length) return;

            const topRow = dtWrapper.find('.row:first');
            const lengthDiv = dtWrapper.find('.dataTables_length');
            const filterDiv = dtWrapper.find('.dataTables_filter');
            const buttonsDiv = dtWrapper.find('.dt-buttons');

            if (customHeader && customHeader.length) {
                // Déplacer les éléments vers le header personnalisé
                if (lengthDiv.length && !lengthDiv.parent().is(customHeader)) {
                    lengthDiv.appendTo(customHeader);
                }
                if (filterDiv.length && !filterDiv.parent().is(customHeader)) {
                    filterDiv.appendTo(customHeader);
                }
                if (buttonsDiv.length && !buttonsDiv.parent().is(customHeader)) {
                    buttonsDiv.appendTo(customHeader);
                }

                // Masquer la row DataTables originale si elle est vide
                if (topRow.length && topRow.children().length === 0) {
                    topRow.hide();
                }
            }
        }

        // Réorganiser après initialisation
        table.on('init.dt', function() {
            setTimeout(reorganizeElements, 50);
        });

        // Réorganiser après chaque draw
        table.on('draw.dt', function() {
            reorganizeElements();
        });

        // Réorganiser immédiatement si la table est déjà initialisée
        if (table.DataTable) {
            setTimeout(reorganizeElements, 100);
        }
    }

    /**
     * Optimise le header de page (titre + breadcrumbs sur une ligne)
     */
    function optimizePageHeader() {
        // Masquer le header généré par base.html si on a un header personnalisé
        $('.container-fluid > .row:first-child .page-title-box').each(function() {
            const $this = $(this);
            const hasCustomHeader = $this.closest('.container-fluid').find('[id$="-header-custom"], .page-header-optimized').length;
            if (hasCustomHeader) {
                $this.closest('.row').hide();
            }
        });
    }

    /**
     * Initialise les optimisations pour toutes les datatables de la page
     */
    function initOptimizations() {
        // Optimiser le header de page
        optimizePageHeader();

        // Trouver toutes les datatables et les optimiser
        $('table[id*="datatable"], table[id*="table"]').each(function() {
            const tableId = '#' + $(this).attr('id');
            const customHeaderId = tableId.replace('#', '') + '-header-custom';
            
            // Attendre que DataTables soit initialisé
            const checkInterval = setInterval(function() {
                if ($(tableId).DataTable) {
                    clearInterval(checkInterval);
                    optimizeDatatableHeader(tableId, customHeaderId);
                }
            }, 100);

            // Timeout après 5 secondes
            setTimeout(function() {
                clearInterval(checkInterval);
            }, 5000);
        });
    }

    // Initialiser quand le DOM est prêt
    $(document).ready(function() {
        initOptimizations();
    });

    // Réinitialiser après les chargements AJAX
    $(document).ajaxComplete(function() {
        setTimeout(initOptimizations, 100);
    });

})(jQuery);

