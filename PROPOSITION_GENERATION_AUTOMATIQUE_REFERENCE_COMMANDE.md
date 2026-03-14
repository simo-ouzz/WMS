# PROPOSITION DÉTAILLÉE - GÉNÉRATION AUTOMATIQUE DE RÉFÉRENCE COMMANDE

**Date** : 2025-01-XX  
**Auteur** : Expert WMS  
**Version** : 1.0  
**Objectif** : Implémenter la génération automatique de référence de commande (`n_commande`) lors de la création

---

## 1. ANALYSE DE LA SITUATION ACTUELLE

### 1.1 Processus actuel

**Fichier concerné** : `commande/models.py` (ligne 40), `commande/views.py` (ligne 129), `commande/forms.py` (ligne 17)

**Comportement actuel** :
- Le champ `n_commande` est un `CharField(max_length=50, null=True)`
- Il est saisi manuellement par l'utilisateur dans le formulaire `CommandeForms`
- Le champ est requis dans le formulaire (`required=True` dans `forms.py` ligne 47)
- Aucune génération automatique lors de la création
- Risque de doublons si saisie manuelle
- Pas de format standardisé

**Problèmes identifiés** :
- Risque d'erreurs de saisie
- Risque de doublons
- Pas de format standardisé
- Pas de traçabilité automatique (année, séquence)
- Charge de travail supplémentaire pour l'utilisateur

### 1.2 Format observé dans le code

Dans `create_commandes.py` (ligne 75), un format est utilisé :
```python
n_commande = f"CMD-{date_base.strftime('%Y%m%d')}-{i:03d}"
```
Format : `CMD-YYYYMMDD-XXX` (ex: `CMD-20250115-001`)

### 1.3 Points de création de commande

1. **Création manuelle** : `NouvelleCommandeView` (CreateView)
2. **Import Excel** : `import_commande_santoy` / `import_commande_santoy2`

---

## 2. OBJECTIFS DE LA SOLUTION

### 2.1 Objectifs fonctionnels

1. **Génération automatique** : Référence générée automatiquement lors de la création
2. **Unicité garantie** : Pas de doublons possibles
3. **Format standardisé** : Format cohérent et lisible
4. **Traçabilité** : Inclusion de la date/année dans la référence
5. **Flexibilité** : Possibilité de personnaliser le format
6. **Rétrocompatibilité** : Support des commandes existantes sans référence

### 2.2 Objectifs techniques

1. **Performance** : Génération rapide sans impact sur l'UX
2. **Robustesse** : Gestion des cas limites (concurrence, rollback)
3. **Maintenabilité** : Code clair et configurable
4. **Extensibilité** : Facile d'ajouter de nouveaux formats

---

## 3. SOLUTION PROPOSÉE

### 3.1 Architecture de la solution

**Approche** : Créer un système de génération de séquence avec plusieurs formats possibles.

**Composants** :
1. Modèle `SequenceCommande` pour gérer les séquences (optionnel, pour format avancé)
2. Fonction utilitaire `generate_commande_reference()` dans `commande/utils.py`
3. Signal Django `pre_save` ou méthode `save()` dans le modèle `Commande`
4. Modification du formulaire pour rendre le champ optionnel ou en lecture seule
5. Gestion de l'import Excel (génération ou conservation de la référence existante)

### 3.2 Formats de référence proposés

#### Format 1 : Simple avec date et séquence (Recommandé)
**Format** : `CMD-YYYYMMDD-XXX`
**Exemple** : `CMD-20250115-0001`, `CMD-20250115-0002`
**Avantages** :
- Inclut la date pour traçabilité
- Séquence par jour (redémarre chaque jour)
- Format court et lisible
- Facile à implémenter

**Inconvénients** :
- Séquence limitée à 999 par jour (peut être étendu)

#### Format 2 : Avec préfixe magasin
**Format** : `{MAGASIN}-CMD-YYYYMMDD-XXX`
**Exemple** : `WH1-CMD-20250115-0001`
**Avantages** :
- Identification du magasin dans la référence
- Utile pour multi-entrepôts

**Inconvénients** :
- Plus long
- Nécessite le magasin à la création

#### Format 3 : Séquence globale annuelle
**Format** : `CMD-YYYY-XXXXX`
**Exemple** : `CMD-2025-00001`, `CMD-2025-00002`
**Avantages** :
- Séquence continue sur l'année
- Pas de limite par jour
- Format court

**Inconvénients** :
- Pas de date précise dans la référence
- Séquence plus longue

#### Format 4 : Avec code client
**Format** : `{CLIENT}-CMD-YYYYMMDD-XXX`
**Exemple** : `CLI001-CMD-20250115-001`
**Avantages** :
- Identification du client dans la référence
- Utile pour facturation

**Inconvénients** :
- Nécessite le client à la création
- Plus long

### 3.3 Solution recommandée : Format 3 avec séquence globale annuelle

**Format** : `CMD-YYYY-XXXXX`

**Justification** :
- Séquence continue sur l'année (pas de limite par jour)
- Format court et lisible
- Traçabilité par année
- Pas de limite de séquence par jour (jusqu'à 99999 par an)
- Idéal pour un volume important de commandes

---

## 4. IMPLÉMENTATION DÉTAILLÉE

### 4.1 Fonction utilitaire de génération

**Fichier** : `commande/utils.py`

```python
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from datetime import datetime
from commande.models import Commande
import logging

logger = logging.getLogger(__name__)


def generate_commande_reference(commande=None, format_type='DATE_SEQUENCE'):
    """
    Génère une référence de commande unique.
    
    Args:
        commande: Instance de Commande (optionnel, pour utiliser magasin/client si format le nécessite)
        format_type: Type de format ('DATE_SEQUENCE', 'YEAR_SEQUENCE', 'MAGASIN_DATE', 'CLIENT_DATE')
    
    Returns:
        str: Référence de commande unique
    """
    today = timezone.now().date()
    date_str = today.strftime('%Y%m%d')
    
     if format_type == 'YEAR_SEQUENCE':
        # Format: CMD-YYYY-XXXXX
        year = today.year
        prefix = f"CMD-{year}"
        
        with transaction.atomic():
            last_commande = Commande.objects.filter(
                n_commande__startswith=prefix
            ).select_for_update().order_by('-n_commande').first()
            
            if last_commande and last_commande.n_commande:
                try:
                    last_sequence = int(last_commande.n_commande.split('-')[-1])
                    next_sequence = last_sequence + 1
                except (ValueError, IndexError):
                    next_sequence = 1
            else:
                next_sequence = 1
            
            reference = f"{prefix}-{next_sequence:05d}"
            
            if Commande.objects.filter(n_commande=reference).exists():
                next_sequence += 1
                reference = f"{prefix}-{next_sequence:05d}"
            
            return reference
    
    elif format_type == 'MAGASIN_DATE' and commande and commande.magasin:
        # Format: {MAGASIN}-CMD-YYYYMMDD-XXX
        magasin_code = commande.magasin.code_magasin if hasattr(commande.magasin, 'code_magasin') else str(commande.magasin.id)
        prefix = f"{magasin_code}-CMD-{date_str}"
        
        with transaction.atomic():
            last_commande = Commande.objects.filter(
                n_commande__startswith=prefix
            ).select_for_update().order_by('-n_commande').first()
            
            if last_commande and last_commande.n_commande:
                try:
                    last_sequence = int(last_commande.n_commande.split('-')[-1])
                    next_sequence = last_sequence + 1
                except (ValueError, IndexError):
                    next_sequence = 1
            else:
                next_sequence = 1
            
            reference = f"{prefix}-{next_sequence:03d}"
            
            if Commande.objects.filter(n_commande=reference).exists():
                next_sequence += 1
                reference = f"{prefix}-{next_sequence:03d}"
            
            return reference
    
    else:
        # Par défaut, utiliser YEAR_SEQUENCE
        return generate_commande_reference(commande, 'YEAR_SEQUENCE')
```

### 4.2 Modification du modèle Commande

**Fichier** : `commande/models.py`

**Option 1 : Utiliser un signal pre_save (Recommandé)**

```python
from django.db.models.signals import pre_save
from django.dispatch import receiver
from commande.utils import generate_commande_reference

@receiver(pre_save, sender=Commande)
def generate_commande_reference_signal(sender, instance, **kwargs):
    """
    Génère automatiquement la référence de commande si elle n'est pas fournie.
    """
    # Ne générer que si la référence est vide ou None
    if not instance.n_commande or instance.n_commande.strip() == '':
        instance.n_commande = generate_commande_reference(instance)
        logger.info(f"Référence de commande générée automatiquement : {instance.n_commande}")
```

**Option 2 : Surcharger la méthode save()**

```python
class Commande(models.Model):
    # ... champs existants ...
    
    def save(self, *args, **kwargs):
        # Générer la référence si elle n'est pas fournie
        if not self.n_commande or self.n_commande.strip() == '':
            from commande.utils import generate_commande_reference
            self.n_commande = generate_commande_reference(self)
        super().save(*args, **kwargs)
```

**Recommandation** : Utiliser le signal `pre_save` (Option 1) car :
- Séparation des responsabilités
- Plus facile à tester
- Ne modifie pas la logique métier du modèle

### 4.3 Modification du formulaire

**Fichier** : `commande/forms.py`

**Option 1 : Rendre le champ optionnel et en lecture seule**

```python
class CommandeForms(ModelForm):
    class Meta:
        model = Commande
        fields = ['n_commande', 'compte_commande', 'magasin', 'client', ...]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Si c'est une nouvelle commande (pas d'instance), rendre le champ en lecture seule
        if not self.instance.pk:
            self.fields['n_commande'].required = False
            self.fields['n_commande'].widget.attrs.update({
                'readonly': True,
                'placeholder': 'Généré automatiquement'
            })
            self.fields['n_commande'].help_text = "La référence sera générée automatiquement lors de l'enregistrement"
        else:
            # Pour une commande existante, permettre la modification si nécessaire
            self.fields['n_commande'].widget.attrs.update({
                'readonly': True  # Ou False si on veut permettre la modification
            })
```

**Option 2 : Cacher complètement le champ**

```python
def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    
    # Si c'est une nouvelle commande, cacher le champ
    if not self.instance.pk:
        self.fields['n_commande'].widget = forms.HiddenInput()
        self.fields['n_commande'].required = False
```

**Recommandation** : Option 1 (lecture seule avec placeholder) car :
- L'utilisateur voit que le champ existe
- Compréhension claire que c'est automatique
- Possibilité de voir la référence après génération

### 4.4 Modification de la vue CreateView

**Fichier** : `commande/views.py`

Aucune modification nécessaire si on utilise le signal `pre_save`. La référence sera générée automatiquement lors de l'appel à `save()`.

**Optionnel : Afficher la référence générée après création**

```python
class NouvelleCommandeView(LoginRequiredMixin, CreateView):
    template_name = 'components/commande/nouvelle-commande.html'
    form_class = CommandeForms
    
    def form_valid(self, form):
        # La référence sera générée automatiquement par le signal pre_save
        response = super().form_valid(form)
        
        # Afficher un message de confirmation avec la référence
        messages.success(
            self.request,
            f"Commande créée avec succès. Référence : {self.object.n_commande}"
        )
        
        return response
```

### 4.5 Gestion de l'import Excel

**Fichier** : `commande/views.py` (fonction `import_commande_santoy`)

**Stratégie** : 
- Si une référence est fournie dans l'Excel, l'utiliser (vérifier l'unicité)
- Si aucune référence n'est fournie, générer automatiquement

```python
def import_commande_santoy(request):
    # ... code existant ...
    
    for idx, row in data.iterrows():
        # ... récupération des données ...
        
        # Gestion de la référence de commande
        n_commande = row.get('n_commande', '').strip() if 'n_commande' in row else ''
        
        if not n_commande:
            # Générer automatiquement si non fourni
            from commande.utils import generate_commande_reference
            # Créer une instance temporaire pour la génération (si format nécessite magasin/client)
            temp_commande = Commande(
                magasin=magasin,
                client=client,
                compte_commande=compte
            )
            n_commande = generate_commande_reference(temp_commande)
        else:
            # Vérifier l'unicité si fourni manuellement
            if Commande.objects.filter(n_commande=n_commande).exists():
                messages.add_message(
                    request, messages.WARNING,
                    f"Ligne {idx+2} : Référence {n_commande} existe déjà, génération automatique..."
                )
                from commande.utils import generate_commande_reference
                temp_commande = Commande(magasin=magasin, client=client, compte_commande=compte)
                n_commande = generate_commande_reference(temp_commande)
        
        # Créer la commande
        commande = Commande.objects.create(
            n_commande=n_commande,
            # ... autres champs ...
        )
```

### 4.6 Configuration du format

**Fichier** : `prolog/settings.py` ou créer `commande/settings.py`

```python
# Configuration de la génération de référence de commande
COMMANDE_REFERENCE_FORMAT = 'YEAR_SEQUENCE'  # 'DATE_SEQUENCE', 'YEAR_SEQUENCE', 'MAGASIN_DATE', 'CLIENT_DATE'
COMMANDE_REFERENCE_PREFIX = 'CMD'  # Préfixe par défaut
COMMANDE_REFERENCE_SEQUENCE_LENGTH = 5  # Nombre de chiffres pour la séquence (5 = 00001 pour format annuel)
```

**Utilisation dans la fonction** :

```python
from django.conf import settings

def generate_commande_reference(commande=None, format_type=None):
    if format_type is None:
        format_type = getattr(settings, 'COMMANDE_REFERENCE_FORMAT', 'YEAR_SEQUENCE')
    
    # ... reste du code ...
```

---

## 5. GESTION DES CAS LIMITES

### 5.1 Cas limites à gérer

1. **Création simultanée** : Utiliser `select_for_update()` et transactions atomiques
2. **Rollback de transaction** : La séquence peut avoir des "trous" (acceptable)
3. **Commandes existantes sans référence** : Migration pour générer les références manquantes
4. **Import avec références existantes** : Vérifier l'unicité et générer si doublon
5. **Changement de format** : Migration des anciennes références si nécessaire
6. **Limite de séquence atteinte** : Gérer le cas où 999 commandes sont créées en un jour

### 5.2 Gestion de la limite de séquence

**Pour le format DATE_SEQUENCE avec 3 chiffres (001-999)** :

```python
def generate_commande_reference(commande=None, format_type='DATE_SEQUENCE'):
    # ... code existant ...
    
    if next_sequence > 999:
        # Si limite atteinte, utiliser 4 chiffres pour ce jour
        reference = f"{prefix}-{next_sequence:04d}"
        logger.warning(f"Limite de séquence 3 chiffres atteinte, utilisation de 4 chiffres : {reference}")
    
    return reference
```

**Alternative** : Utiliser 4 chiffres par défaut (0001-9999) pour éviter le problème.

---

## 6. MIGRATION DES DONNÉES EXISTANTES

### 6.1 Migration Django pour générer les références manquantes

**Fichier** : `commande/migrations/XXXX_generate_missing_commande_references.py`

```python
from django.db import migrations
from commande.utils import generate_commande_reference

def generate_missing_references(apps, schema_editor):
    Commande = apps.get_model('commande', 'Commande')
    
    # Trouver toutes les commandes sans référence
    commandes_sans_ref = Commande.objects.filter(
        n_commande__isnull=True
    ) | Commande.objects.filter(n_commande='')
    
    count = 0
    for commande in commandes_sans_ref:
        # Générer une référence (peut nécessiter une adaptation pour les migrations)
        # Note: En migration, on ne peut pas utiliser les signaux, donc génération manuelle
        from django.utils import timezone
        from django.db.models import Max
        
         today = timezone.now().date()
         year = today.year
         prefix = f"CMD-{year}"
         
         # Trouver le dernier numéro
         last_commande = Commande.objects.filter(
             n_commande__startswith=prefix
         ).order_by('-n_commande').first()
         
         if last_commande and last_commande.n_commande:
             try:
                 last_sequence = int(last_commande.n_commande.split('-')[-1])
                 next_sequence = last_sequence + 1
             except (ValueError, IndexError):
                 next_sequence = 1
         else:
             next_sequence = 1
         
         commande.n_commande = f"{prefix}-{next_sequence:05d}"
        commande.save(update_fields=['n_commande'])
        count += 1
    
    print(f"✓ {count} références générées pour les commandes existantes")

def reverse_migration(apps, schema_editor):
    # Optionnel : supprimer les références générées (non recommandé)
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('commande', 'XXXX_previous_migration'),
    ]

    operations = [
        migrations.RunPython(generate_missing_references, reverse_migration),
    ]
```

---

## 7. TESTS RECOMMANDÉS

### 7.1 Tests unitaires

1. Test génération référence simple
2. Test génération référence avec séquence incrémentée
3. Test génération référence avec création simultanée (threading)
4. Test génération référence avec format magasin
5. Test génération référence avec limite atteinte
6. Test unicité garantie

### 7.2 Tests d'intégration

1. Création commande via formulaire (référence générée)
2. Import Excel sans référence (génération automatique)
3. Import Excel avec référence (utilisation de la référence)
4. Import Excel avec référence dupliquée (génération automatique)
5. Migration des commandes existantes

### 7.3 Tests de performance

1. Temps de génération (< 50ms)
2. Impact sur création de commande (< 100ms supplémentaire)
3. Gestion de la concurrence (plusieurs créations simultanées)

---

## 8. IMPACTS ET BÉNÉFICES

### 8.1 Bénéfices fonctionnels

1. **Réduction des erreurs** : Plus de risque de doublons ou d'erreurs de saisie
2. **Gain de temps** : Plus besoin de saisir manuellement la référence
3. **Standardisation** : Format cohérent pour toutes les commandes
4. **Traçabilité** : Date incluse dans la référence
5. **Professionnalisme** : Références cohérentes et lisibles

### 8.2 Bénéfices techniques

1. **Code réutilisable** : Fonction centralisée
2. **Maintenabilité** : Facile à modifier le format
3. **Extensibilité** : Facile d'ajouter de nouveaux formats
4. **Robustesse** : Gestion de la concurrence

### 8.3 Impacts sur les processus

1. **Création de commande** : Légèrement plus lente (génération de référence)
2. **Import Excel** : Peut nécessiter une adaptation
3. **Formation utilisateurs** : Informer que la référence est automatique

---

## 9. PLAN D'IMPLÉMENTATION

### 9.1 Phase 1 : Fonction utilitaire (0.5 jour)

1. Créer/modifier `commande/utils.py`
2. Implémenter `generate_commande_reference()`
3. Tests unitaires

### 9.2 Phase 2 : Signal pre_save (0.5 jour)

1. Ajouter le signal dans `commande/models.py`
2. Tester la génération automatique
3. Tests d'intégration

### 9.3 Phase 3 : Modification formulaire (0.5 jour)

1. Modifier `CommandeForms` pour rendre le champ en lecture seule
2. Modifier le template si nécessaire
3. Tests interface

### 9.4 Phase 4 : Gestion import Excel (0.5 jour)

1. Modifier `import_commande_santoy()`
2. Tester l'import avec et sans référence
3. Tests d'intégration

### 9.5 Phase 5 : Migration données (0.5 jour)

1. Créer la migration pour les commandes existantes
2. Tester la migration
3. Exécuter en production

**Total estimé** : 2.5 jours

---

## 10. RECOMMANDATION FINALE

**Solution recommandée** : Format `CMD-YYYY-XXXXX` (Format 3 - Séquence globale annuelle) avec signal `pre_save`

**Justification** :
- Séquence continue sur l'année (pas de limite par jour)
- Format court et lisible
- Traçabilité par année
- Pas de limite de séquence par jour (jusqu'à 99999 par an)
- Idéal pour un volume important de commandes
- Unicité garantie
- Facilement extensible

**Priorité** : MOYENNE (amélioration UX, pas critique)

**Effort estimé** : 2.5 jours de développement + tests

---

**Document généré par** : Expert WMS  
**Version** : 1.0  
**Date** : 2025-01-XX

