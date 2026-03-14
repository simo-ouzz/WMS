/**
 * Script global pour désactiver les boutons après clic
 * Compatible avec Content Security Policy (CSP)
 * Utilise des event listeners au lieu de handlers inline
 */

(function() {
    'use strict';

    // Fonction pour désactiver un bouton après clic
    function desactiverBouton(bouton) {
        if (bouton && !bouton.disabled) {
            bouton.classList.add("disabled");
            bouton.setAttribute("disabled", "true");
        }
    }

    // Initialisation au chargement du DOM
    document.addEventListener('DOMContentLoaded', function() {
        // Gestion des boutons avec data-disable-on-click (nouvelle méthode CSP-compliant)
        const boutonsDataAttr = document.querySelectorAll('[data-disable-on-click]');
        boutonsDataAttr.forEach(function(bouton) {
            bouton.addEventListener('click', function(e) {
                desactiverBouton(this);
            });
        });

        // Gestion des boutons avec onclick="desactiverBouton(this)" (ancienne méthode)
        // On les convertit automatiquement pour la compatibilité
        const boutonsOnclick = document.querySelectorAll('a[onclick*="desactiverBouton"], button[onclick*="desactiverBouton"]');
        boutonsOnclick.forEach(function(bouton) {
            // Supprimer l'attribut onclick pour éviter les violations CSP
            const onclickAttr = bouton.getAttribute('onclick');
            if (onclickAttr && onclickAttr.includes('desactiverBouton')) {
                bouton.removeAttribute('onclick');
                bouton.addEventListener('click', function(e) {
                    desactiverBouton(this);
                });
            }
        });
    });

    // Exposer la fonction globalement pour la compatibilité avec l'ancien code
    // (si d'autres scripts l'utilisent directement)
    window.desactiverBouton = desactiverBouton;
})();

