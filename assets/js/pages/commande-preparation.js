/**
 * Script pour la page de préparation de commande
 * Compatible avec Content Security Policy (CSP)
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
        // Gestion des boutons avec data-disable-on-click
        const boutons = document.querySelectorAll('[data-disable-on-click]');
        boutons.forEach(function(bouton) {
            bouton.addEventListener('click', function(e) {
                desactiverBouton(this);
            });
        });

        // Animation du chevron dans le collapse
        const collapseElement = document.getElementById('collapseDetailsPrep');
        const chevronIcon = document.getElementById('chevronIcon');
        
        if (collapseElement && chevronIcon) {
            collapseElement.addEventListener('show.bs.collapse', function() {
                if (chevronIcon) {
                    chevronIcon.style.transform = 'rotate(180deg)';
                }
            });
            collapseElement.addEventListener('hide.bs.collapse', function() {
                if (chevronIcon) {
                    chevronIcon.style.transform = 'rotate(0deg)';
                }
            });
        }
        
        // Initialiser les tooltips Bootstrap
        const tooltipTriggerList = Array.from(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.forEach(function(tooltipTriggerEl) {
            if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
                new bootstrap.Tooltip(tooltipTriggerEl);
            }
        });
        
        // Refresh automatique si des tâches sont en cours
        const tasksStatusElement = document.getElementById('tasks-status');
        if (tasksStatusElement) {
            const hasTasksInProgress = tasksStatusElement.getAttribute('data-has-tasks-in-progress') === 'true';
            const refreshInterval = 30000; // 30 secondes
            let refreshTimer = null;
            
            if (hasTasksInProgress) {
                // Afficher une notification discrète dans la console
                console.log('[AUTO-REFRESH] Tâches en cours détectées, activation du refresh automatique toutes les 30 secondes');
                
                // Démarrer le refresh automatique
                refreshTimer = setInterval(function() {
                    // Vérifier si l'utilisateur est toujours sur la page et que la page est visible
                    if (document.visibilityState === 'visible') {
                        console.log('[AUTO-REFRESH] Actualisation automatique de la page...');
                        location.reload();
                    }
                }, refreshInterval);
                
                // Arrêter le refresh si l'utilisateur quitte la page (pour économiser les ressources)
                document.addEventListener('visibilitychange', function() {
                    if (document.visibilityState === 'hidden' && refreshTimer) {
                        clearInterval(refreshTimer);
                        refreshTimer = null;
                        console.log('[AUTO-REFRESH] Refresh suspendu (page en arrière-plan)');
                    } else if (document.visibilityState === 'visible' && !refreshTimer && hasTasksInProgress) {
                        // Reprendre le refresh quand l'utilisateur revient sur la page
                        refreshTimer = setInterval(function() {
                            if (document.visibilityState === 'visible') {
                                console.log('[AUTO-REFRESH] Actualisation automatique de la page...');
                                location.reload();
                            }
                        }, refreshInterval);
                        console.log('[AUTO-REFRESH] Refresh repris (page au premier plan)');
                    }
                });
            }
        }
    });
})();

