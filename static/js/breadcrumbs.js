// Système de breadcrumbs amélioré
(function() {
    'use strict';
    
    // Configuration des breadcrumbs par module
    const breadcrumbConfig = {
        'dashboard': {
            items: [
                { name: 'Accueil', url: '/dashboard/' }
            ]
        },
        'commande': {
            items: [
                { name: 'Accueil', url: '/dashboard/' },
                { name: 'Commandes', url: '/commande/' }
            ]
        },
        'reception': {
            items: [
                { name: 'Accueil', url: '/dashboard/' },
                { name: 'Réceptions', url: '/reception/' }
            ]
        },
        'rangement': {
            items: [
                { name: 'Accueil', url: '/dashboard/' },
                { name: 'Rangements', url: '/rangement/' }
            ]
        },
        'etat_stock': {
            items: [
                { name: 'Accueil', url: '/dashboard/' },
                { name: 'État de Stock', url: '/stock/' }
            ]
        },
        'mouvement': {
            items: [
                { name: 'Accueil', url: '/dashboard/' },
                { name: 'Mouvements', url: '/mouvement/' }
            ]
        }
    };
    
    // Fonction pour générer les breadcrumbs
    window.generateBreadcrumbs = function(module, currentPage, currentPageUrl) {
        const config = breadcrumbConfig[module] || breadcrumbConfig['dashboard'];
        const items = [...config.items];
        
        // Ajouter la page courante si fournie
        if (currentPage) {
            items.push({
                name: currentPage,
                url: currentPageUrl || null,
                active: true
            });
        }
        
        return items;
    };
    
    // Fonction pour rendre les breadcrumbs en HTML
    window.renderBreadcrumbs = function(items) {
        let html = '<nav aria-label="breadcrumb"><ol class="breadcrumb m-0">';
        
        items.forEach((item, index) => {
            if (item.active || index === items.length - 1) {
                html += `<li class="breadcrumb-item active" aria-current="page">${item.name}</li>`;
            } else {
                html += `<li class="breadcrumb-item"><a href="${item.url}">${item.name}</a></li>`;
            }
        });
        
        html += '</ol></nav>';
        return html;
    };
})();

