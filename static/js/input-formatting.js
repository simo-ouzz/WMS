// Formatage automatique des inputs (dates, numéros)

(function() {
    'use strict';
    
    // Formatage automatique des nombres avec séparateurs
    function formatNumberWithSeparators(input) {
        let value = input.value.replace(/\D/g, ''); // Garder seulement les chiffres
        
        if (value) {
            // Formater avec séparateurs de milliers
            const numValue = parseInt(value);
            if (!isNaN(numValue)) {
                input.value = numValue.toLocaleString('fr-FR');
            }
        }
    }
    
    // Formatage des dates au format DD/MM/YYYY
    function formatDateDisplay(input) {
        if (input.type === 'date' && input.value) {
            const date = new Date(input.value + 'T00:00:00');
            if (!isNaN(date.getTime())) {
                const day = String(date.getDate()).padStart(2, '0');
                const month = String(date.getMonth() + 1).padStart(2, '0');
                const year = date.getFullYear();
                
                // Afficher dans un tooltip ou aide visuelle
                const $field = $(input);
                let $helper = $field.siblings('.date-helper');
                if (!$helper.length) {
                    $helper = $('<small class="form-text text-muted date-helper"></small>');
                    $field.after($helper);
                }
                $helper.text(`Date sélectionnée : ${day}/${month}/${year}`);
            }
        }
    }
    
    // Masquer l'aide de date quand le champ est vide
    function hideDateHelper(input) {
        if (!input.value) {
            $(input).siblings('.date-helper').text('');
        }
    }
    
    $(document).ready(function() {
        // Formatage des nombres (optionnel, peut être désactivé si gênant)
        // $(document).on('blur', 'input[type="number"]', function() {
        //     // Le formatage automatique peut être gênant pour les nombres
        //     // On le laisse désactivé par défaut
        // });
        
        // Formatage des dates
        $(document).on('change', 'input[type="date"], input[type="datetime-local"]', function() {
            formatDateDisplay(this);
        });
        
        $(document).on('blur', 'input[type="date"], input[type="datetime-local"]', function() {
            hideDateHelper(this);
        });
        
        // Amélioration visuelle des champs de date
        $('input[type="date"], input[type="datetime-local"]').each(function() {
            const $field = $(this);
            if (!$field.attr('placeholder')) {
                // Ajouter un placeholder informatif
                if ($field.attr('type') === 'date') {
                    $field.attr('placeholder', 'JJ/MM/AAAA');
                } else {
                    $field.attr('placeholder', 'JJ/MM/AAAA HH:MM');
                }
            }
        });
        
        // Amélioration des inputs number
        $('input[type="number"]').each(function() {
            const $field = $(this);
            const min = $field.attr('min');
            const max = $field.attr('max');
            
            // Ajouter une aide visuelle pour les limites
            if (min || max) {
                let helpText = '';
                if (min && max) {
                    helpText = `Valeur entre ${min} et ${max}`;
                } else if (min) {
                    helpText = `Valeur minimale : ${min}`;
                } else if (max) {
                    helpText = `Valeur maximale : ${max}`;
                }
                
                if (helpText && !$field.siblings('.number-helper').length) {
                    $field.after(`<small class="form-text text-muted number-helper">${helpText}</small>`);
                }
            }
        });
    });
})();

