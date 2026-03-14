// Validation améliorée des formulaires avec formatage automatique

(function() {
    'use strict';
    
    // Formatage automatique des nombres
    function formatNumber(input) {
        let value = input.value.replace(/\s/g, ''); // Supprimer les espaces
        if (value && !isNaN(value)) {
            // Ajouter des séparateurs de milliers
            value = parseInt(value).toLocaleString('fr-FR');
            input.value = value;
        }
    }
    
    // Formatage automatique des dates
    function formatDate(input) {
        // Le navigateur gère déjà le formatage pour type="date"
        // Mais on peut ajouter une validation
        if (input.type === 'date' && input.value) {
            const date = new Date(input.value);
            if (isNaN(date.getTime())) {
                input.setCustomValidity('Date invalide');
            } else {
                input.setCustomValidity('');
            }
        }
    }
    
    // Validation en temps réel améliorée
    function validateField(field) {
        const $field = $(field);
        const value = $field.val().trim();
        const isRequired = $field.prop('required') || $field.attr('aria-required') === 'true';
        const type = $field.attr('type');
        const min = $field.attr('min');
        const max = $field.attr('max');
        
        // Supprimer les messages d'erreur précédents
        $field.removeClass('is-invalid is-valid');
        $field.siblings('.invalid-feedback').remove();
        $field.siblings('.valid-feedback').remove();
        
        // Validation champ obligatoire
        if (isRequired && !value) {
            showFieldError($field, Messages.error.fieldRequired);
            return false;
        }
        
        // Validation selon le type
        if (value) {
            // Validation nombre
            if (type === 'number') {
                const num = parseFloat(value);
                if (isNaN(num)) {
                    showFieldError($field, Messages.error.invalidNumber);
                    return false;
                }
                
                if (min && num < parseFloat(min)) {
                    showFieldError($field, `La valeur minimale est ${min}`);
                    return false;
                }
                if (max && num > parseFloat(max)) {
                    showFieldError($field, `La valeur maximale est ${max}`);
                    return false;
                }
                
                if (num <= 0) {
                    showFieldError($field, Messages.error.invalidQuantity);
                    return false;
                }
            }
            
            // Validation email
            if (type === 'email' && !isValidEmail(value)) {
                showFieldError($field, 'Adresse email invalide');
                return false;
            }
            
            // Validation date
            if (type === 'date' || type === 'datetime-local') {
                const date = new Date(value);
                if (isNaN(date.getTime())) {
                    showFieldError($field, Messages.error.invalidDate);
                    return false;
                }
            }
        }
        
        // Champ valide
        $field.addClass('is-valid');
        return true;
    }
    
    function showFieldError($field, message) {
        $field.addClass('is-invalid');
        const feedbackId = $field.attr('id') + '_error';
        $field.attr('aria-describedby', ($field.attr('aria-describedby') || '') + ' ' + feedbackId);
        $field.after(`<div class="invalid-feedback" id="${feedbackId}">${message}</div>`);
    }
    
    function isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
    
    // Formatage automatique sur blur
    $(document).ready(function() {
        // Formatage des nombres
        $(document).on('blur', 'input[type="number"]', function() {
            const value = $(this).val();
            if (value && !isNaN(value)) {
                // Garder la valeur numérique pour les calculs
                // Mais afficher formaté dans un tooltip ou aide
            }
        });
        
        // Validation en temps réel
        $(document).on('blur', 'input[required], select[required], textarea[required]', function() {
            validateField(this);
        });
        
        // Validation sur input pour feedback immédiat
        $(document).on('input', 'input[required]', function() {
            const $field = $(this);
            if ($field.val().trim()) {
                // Valider seulement si une valeur est saisie
                validateField(this);
            }
        });
        
        // Validation des formulaires à la soumission
        $('form').on('submit', function(e) {
            let isValid = true;
            const $form = $(this);
            
            // Valider tous les champs requis
            $form.find('input[required], select[required], textarea[required]').each(function() {
                if (!validateField(this)) {
                    isValid = false;
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showErrorToast('Veuillez corriger les erreurs dans le formulaire');
                
                // Scroller vers la première erreur
                const $firstError = $form.find('.is-invalid').first();
                if ($firstError.length) {
                    $('html, body').animate({
                        scrollTop: $firstError.offset().top - 100
                    }, 500);
                    $firstError.focus();
                }
            }
        });
        
        // Amélioration visuelle des champs obligatoires
        $('input[required], select[required], textarea[required]').each(function() {
            const $field = $(this);
            const $label = $('label[for="' + $field.attr('id') + '"]');
            
            if ($label.length && !$label.find('.required-indicator').length) {
                $label.addClass('required-field');
            }
        });
    });
})();

