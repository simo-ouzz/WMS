# Analyse Expert WMS SAP - Fonctionnalités de Transfert

**Date d'analyse** : 2024  
**Expert** : Consultant SAP WMS  
**Objet** : Analyse approfondie des fonctionnalités de transfert (Article et LPN) et propositions d'amélioration

---

## 📋 Résumé Exécutif

Cette analyse examine les fonctionnalités de transfert existantes dans le système WMS pour :
- **Transfert d'articles** (par code-barres)
- **Transfert de LPN** (License Plate Number - unité logistique complète)

Les améliorations proposées visent à aligner le système avec les meilleures pratiques SAP WM et améliorer l'expérience utilisateur côté Web et PDA.

---

## 🔍 État Actuel de l'Implémentation

### 1. **Transfert d'Articles - Interface Web**

#### Fichiers concernés :
- `etat_stock/views.py` - Classe `TransfereArticle`
- `etat_stock/forms.py` - Formulaire `TrasfereArticleForm`
- `templates/components/etat_stock/transfere_article.html`

#### Fonctionnalités actuelles :
✅ Transfert de quantité partielle d'un stock  
✅ Gestion de la traçabilité (n_lot, dlc)  
✅ Création automatique de stock destination si inexistant  
✅ Enregistrement du mouvement TRANSFERT dans `MouvementStock`  
✅ Conservation du LPN lors du transfert  
✅ Historique des mouvements affiché  

#### Points à améliorer :
❌ Pas de validation stricte du LPN lors du transfert  
❌ Pas de possibilité de transférer un LPN complet  
❌ Pas de vérification de la capacité de l'emplacement destination  
❌ Pas de gestion des transferts partiels de LPN  
❌ Interface limitée (pas de scan de code-barres)  
❌ Pas de validation des règles de zone (zone de stockage vs zone de transit)  

---

### 2. **Transfert d'Articles - API PDA/Mobile**

#### Fichiers concernés :
- `mobile/views.py` - Classes `TransfertView`, `AddTransfertView`, `AnnulerTransfertAPIView`
- `mobile/models.py` - Modèle `TransfertMobile`
- `pda/transfer/views.py` - Wrapper pour API PDA

#### Fonctionnalités actuelles :
✅ Workflow en 2 étapes (création puis clôture)  
✅ Gestion des statuts de transfert (Créer, En attente, En cours, Transférer)  
✅ Validation par code-barres et emplacement  
✅ Conservation du LPN lors du transfert  
✅ Gestion de la traçabilité (n_lot, dlc)  

#### Points à améliorer :
❌ Pas de support explicite pour transfert par LPN  
❌ Pas de validation que le LPN est complet (tous les articles du LPN)  
❌ Pas de gestion des transferts partiels de LPN  
❌ Pas de vérification de compatibilité emplacement (type, zone)  
❌ Pas de gestion des transferts en masse (plusieurs LPN)  
❌ Pas de validation des contraintes SAP (stock bloqué, réservé)  

---

## 🎯 Propositions d'Amélioration

### **📋 Récapitulatif des Cas de Transfert par Article**

Selon les standards SAP WM, le transfert par article doit gérer **5 cas distincts** :

| Cas | Stock Source | Action | LPN Destination | Équivalent SAP |
|-----|--------------|--------|-----------------|----------------|
| **CAS 1** | ✅ Avec LPN | Transférer LPN complet | Même LPN conservé | Transfert interne complet LQUA |
| **CAS 2** | ✅ Avec LPN | Transférer quantité partielle | **Nouveau LPN généré** | Division de LPN (Split) |
| **CAS 3** | ✅ Avec LPN | Transférer quantité partielle | **Pas de LPN** (vrac) | Transfert vers stock bulk |
| **CAS 4** | ❌ Sans LPN | Transférer quantité | **Pas de LPN** (vrac) | Transfert stock bulk |
| **CAS 5** | ❌ Sans LPN | Transférer quantité | **Nouveau LPN généré** | Création LPN lors transfert |

**⚠️ Règle SAP WM importante** :
- Un LPN représente une **unité logistique complète**
- Lors d'un transfert partiel d'un stock avec LPN, on peut :
  - **Diviser le LPN** : Créer un nouveau LPN pour la partie transférée (CAS 2)
  - **Transférer en vrac** : Transférer sans LPN (CAS 3)
- Le stock source **garde toujours son LPN original** (sauf si transfert complet)

---

### **A. Transfert d'Articles - Interface Web**

#### **A1. Règles de Transfert par Article selon SAP WM**

**⚠️ IMPORTANT - Logique SAP WM pour Transfert par Article** :

Le transfert par article doit gérer **3 cas distincts** selon la présence d'un LPN :

#### **CAS 1 : Stock avec LPN - Transfert Complet du LPN**
- **Situation** : La ligne de stock a un LPN (`stock.lpn` existe)
- **Option 1** : Transférer **tout le LPN** vers l'emplacement destination
  - ✅ Conserve le même LPN
  - ✅ Transfère tous les articles du LPN
  - ✅ Équivalent SAP : Transfert interne complet de LQUA

#### **CAS 2 : Stock avec LPN - Transfert Partiel avec Nouveau LPN**
- **Situation** : La ligne de stock a un LPN, mais on transfère seulement une partie
- **Option 2** : Transférer une **quantité partielle** et **générer un nouveau LPN** pour la partie transférée
  - ✅ Le stock source garde son LPN original
  - ✅ Le stock destination reçoit un **nouveau LPN généré**
  - ✅ Équivalent SAP : Division de LPN (Split LPN)
  - **Exemple** : Stock source = 100 unités avec LPN "LPN-001"
    - Transfert de 30 unités → Nouveau LPN "LPN-002" pour les 30 unités
    - Stock source reste avec 70 unités et LPN "LPN-001"

#### **CAS 3 : Stock avec LPN - Transfert Partiel sans LPN**
- **Situation** : La ligne de stock a un LPN, mais on transfère une partie sans créer de nouveau LPN
- **Option 3** : Transférer une **quantité partielle** **sans générer de LPN** (stock en vrac)
  - ✅ Le stock source garde son LPN original
  - ✅ Le stock destination n'a **pas de LPN** (stock en vrac)
  - ✅ Équivalent SAP : Transfert vers stock non-LPN (bulk stock)

#### **CAS 4 : Stock sans LPN - Transfert sans LPN**
- **Situation** : La ligne de stock n'a **pas de LPN** (`stock.lpn` est NULL)
- **Option 4** : Transférer la quantité **sans LPN** (stock en vrac)
  - ✅ Le stock destination reste sans LPN
  - ✅ Équivalent SAP : Transfert de stock bulk

#### **CAS 5 : Stock sans LPN - Transfert avec Génération LPN**
- **Situation** : La ligne de stock n'a **pas de LPN**, mais on veut créer un LPN pour la partie transférée
- **Option 5** : Transférer la quantité et **générer un nouveau LPN** pour le stock destination
  - ✅ Le stock source reste sans LPN
  - ✅ Le stock destination reçoit un **nouveau LPN généré**
  - ✅ Équivalent SAP : Création de LPN lors du transfert

---

#### **A2. Amélioration du Formulaire de Transfert**

**Solution proposée avec gestion des 5 cas** :

```python
# etat_stock/forms.py - Amélioration
class TrasfereArticleForm(ModelForm):
    # Mode de transfert
    MODE_TRANSFERT_CHOICES = [
        ('lpn_complet', 'Transférer le LPN complet'),
        ('quantite_avec_lpn', 'Transférer quantité partielle avec nouveau LPN'),
        ('quantite_sans_lpn', 'Transférer quantité partielle sans LPN'),
        ('quantite_simple', 'Transférer quantité simple (sans LPN)'),
    ]
    
    mode_transfert = forms.ChoiceField(
        choices=MODE_TRANSFERT_CHOICES,
        required=True,
        label="Mode de transfert",
        help_text="Choisissez le mode de transfert selon vos besoins"
    )
    
    generer_nouveau_lpn = forms.BooleanField(
        required=False,
        initial=False,
        label="Générer un nouveau LPN pour la partie transférée",
        help_text="Si coché, un nouveau LPN sera généré automatiquement"
    )
    
    class Meta:
        model = Stock
        fields = ['reference_emplacement', 'quantiter_dispo', 'mode_transfert', 'generer_nouveau_lpn']
        
    def __init__(self, *args, **kwargs):
        self.transfere = kwargs.pop('transfere', None)
        super().__init__(*args, **kwargs)
        
        # Adapter les choix selon la présence du LPN
        if self.transfere:
            has_lpn = hasattr(self.transfere, 'lpn') and self.transfere.lpn
            
            if has_lpn:
                # Stock avec LPN : proposer les 3 premières options
                self.fields['mode_transfert'].choices = [
                    ('lpn_complet', 'Transférer le LPN complet'),
                    ('quantite_avec_lpn', 'Transférer quantité partielle avec nouveau LPN'),
                    ('quantite_sans_lpn', 'Transférer quantité partielle sans LPN'),
                ]
                # Pré-cocher "générer nouveau LPN" si mode partiel avec LPN
                if 'mode_transfert' in self.data and self.data['mode_transfert'] == 'quantite_avec_lpn':
                    self.fields['generer_nouveau_lpn'].initial = True
            else:
                # Stock sans LPN : proposer les 2 dernières options
                self.fields['mode_transfert'].choices = [
                    ('quantite_simple', 'Transférer quantité simple (sans LPN)'),
                    ('quantite_avec_lpn', 'Transférer avec génération de nouveau LPN'),
                ]
                # Si génération LPN, cocher automatiquement
                if 'mode_transfert' in self.data and self.data['mode_transfert'] == 'quantite_avec_lpn':
                    self.fields['generer_nouveau_lpn'].initial = True
        
        # Exclure l'emplacement source
        if self.transfere and self.transfere.reference_emplacement:
            self.fields['reference_emplacement'].queryset = Emplacement.objects.exclude(
                id=self.transfere.reference_emplacement.id
            )
        
    def clean(self):
        cleaned_data = super().clean()
        quantiter_dispo = cleaned_data.get('quantiter_dispo')
        mode_transfert = cleaned_data.get('mode_transfert')
        generer_nouveau_lpn = cleaned_data.get('generer_nouveau_lpn')
        
        if not self.transfere:
            raise ValidationError('Erreur : stock source non défini')
        
        has_lpn = hasattr(self.transfere, 'lpn') and self.transfere.lpn
        
        # Validation selon le mode
        if mode_transfert == 'lpn_complet':
            # Vérifier que le LPN existe
            if not has_lpn:
                raise ValidationError('Impossible de transférer le LPN complet : le stock source n\'a pas de LPN')
            
            # Vérifier que tous les stocks du LPN sont disponibles
            stocks_lpn = Stock.objects.filter(lpn=self.transfere.lpn, quantiter_dispo__gt=0)
            if not stocks_lpn.exists():
                raise ValidationError(f'Le LPN {self.transfere.lpn} n\'a pas de stock disponible')
        
        elif mode_transfert in ['quantite_avec_lpn', 'quantite_sans_lpn', 'quantite_simple']:
            # Validation quantité
            if not quantiter_dispo or quantiter_dispo <= 0:
                raise ValidationError('La quantité doit être supérieure à 0')
            
            if quantiter_dispo > self.transfere.quantiter_dispo:
                raise ValidationError(
                    f'Quantité demandée ({quantiter_dispo}) supérieure à la quantité disponible ({self.transfere.quantiter_dispo})'
                )
            
            # Si génération LPN demandée, vérifier que c'est cohérent
            if mode_transfert == 'quantite_avec_lpn' and not generer_nouveau_lpn:
                # Forcer la génération si mode avec LPN
                cleaned_data['generer_nouveau_lpn'] = True
        
        return cleaned_data
```

#### **A3. Amélioration de la Vue de Transfert avec Gestion des 5 Cas**

**Logique complète de transfert** :

```python
# etat_stock/views.py
from master.utils import generate_unique_lpn  # Fonction à créer pour générer LPN unique

def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    article = Stock.objects.get(id=self.kwargs['pk'])
    
    # Récupérer le LPN associé
    context['lpn'] = article.lpn if hasattr(article, 'lpn') and article.lpn else None
    context['has_lpn'] = bool(context['lpn'])
    
    # Si LPN existe, afficher tous les articles du LPN
    if context['lpn']:
        stocks_lpn = Stock.objects.filter(lpn=context['lpn']).select_related('reference_article')
        context['stocks_lpn'] = stocks_lpn
        context['quantite_totale_lpn'] = sum(s.quantiter_dispo for s in stocks_lpn)
    
    # Historique des transferts
    mouvements = MouvementStock.objects.filter(
        Q(article=article.reference_article) | Q(lpn=context['lpn'])
    ).filter(type_mouvement='TRANSFERT').order_by('-date')[:50]
    
    context['mouvements'] = mouvements
    return context

def form_valid(self, form):
    transfere = Stock.objects.get(id=self.kwargs['pk'])
    mode_transfert = form.cleaned_data.get('mode_transfert')
    emplacement_dest = form.cleaned_data['reference_emplacement']
    quantite = form.cleaned_data.get('quantiter_dispo', 0)
    generer_nouveau_lpn = form.cleaned_data.get('generer_nouveau_lpn', False)
    
    # Router vers la méthode appropriée selon le mode
    if mode_transfert == 'lpn_complet':
        return self._transferer_lpn_complet(transfere.lpn, emplacement_dest)
    elif mode_transfert == 'quantite_avec_lpn':
        return self._transferer_quantite_avec_lpn(transfere, emplacement_dest, quantite)
    elif mode_transfert == 'quantite_sans_lpn':
        return self._transferer_quantite_sans_lpn(transfere, emplacement_dest, quantite)
    elif mode_transfert == 'quantite_simple':
        return self._transferer_quantite_simple(transfere, emplacement_dest, quantite, generer_nouveau_lpn)
    else:
        # Fallback : transfert classique
        return self._transferer_quantite_simple(transfere, emplacement_dest, quantite, False)

def _transferer_lpn_complet(self, lpn, emplacement_dest):
    """
    CAS 1 : Transfère tous les stocks associés à un LPN (même LPN conservé)
    """
    stocks_source = Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0)
    transfer_ref = str(uuid4())
    
    for stock_source in stocks_source:
        # Créer ou mettre à jour le stock destination avec le même LPN
        dest_filters = {
            'reference_article': stock_source.reference_article,
            'reference_emplacement': emplacement_dest,
            'n_lot': stock_source.n_lot,
            'dlc': stock_source.dlc,
            'lpn': lpn  # Conserver le même LPN
        }
        
        quantite_transferee = stock_source.quantiter_dispo
        
        if Stock.objects.filter(**dest_filters).exists():
            stock_dest = Stock.objects.get(**dest_filters)
            stock_dest.quantiter_dispo += quantite_transferee
        else:
            stock_dest = Stock.objects.create(
                reference_article=stock_source.reference_article,
                quantiter_dispo=quantite_transferee,
                quantite_reserver=0,
                reference_emplacement=emplacement_dest,
                n_lot=stock_source.n_lot,
                dlc=stock_source.dlc,
                lpn=lpn,  # Conserver le LPN
                observation=f'Transfer IN LPN complet {lpn} depuis stock ID: {stock_source.id}'
            )
        
        # Diminuer le stock source
        stock_source.quantiter_dispo = 0
        stock_source.observation = f'Transfer OUT LPN complet {lpn} vers stock ID: {stock_dest.id}'
        stock_source.save()
        
        # Créer le mouvement
        self._creer_mouvement_transfert(stock_source, stock_dest, quantite_transferee, transfer_ref, lpn)
    
    return redirect('etat_stock')

def _transferer_quantite_avec_lpn(self, stock_source, emplacement_dest, quantite):
    """
    CAS 2 : Transfère une quantité partielle avec génération d'un nouveau LPN
    """
    # Générer un nouveau LPN unique
    nouveau_lpn = generate_unique_lpn()
    transfer_ref = str(uuid4())
    
    # Créer le stock destination avec le nouveau LPN
    dest_filters = {
        'reference_article': stock_source.reference_article,
        'reference_emplacement': emplacement_dest,
        'n_lot': stock_source.n_lot,
        'dlc': stock_source.dlc,
        'lpn': nouveau_lpn  # NOUVEAU LPN
    }
    
    if Stock.objects.filter(**dest_filters).exists():
        stock_dest = Stock.objects.get(**dest_filters)
        stock_dest.quantiter_dispo += quantite
    else:
        stock_dest = Stock.objects.create(
            reference_article=stock_source.reference_article,
            quantiter_dispo=quantite,
            quantite_reserver=0,
            reference_emplacement=emplacement_dest,
            n_lot=stock_source.n_lot,
            dlc=stock_source.dlc,
            lpn=nouveau_lpn,  # NOUVEAU LPN
            observation=f'Transfer IN avec nouveau LPN {nouveau_lpn} depuis stock ID: {stock_source.id}'
        )
    
    # Diminuer le stock source (garde son LPN original)
    stock_source.quantiter_dispo -= quantite
    stock_source.observation = f'Transfer OUT {quantite} unités avec nouveau LPN {nouveau_lpn} vers stock ID: {stock_dest.id}'
    stock_source.save()
    
    # Créer le mouvement avec le nouveau LPN
    self._creer_mouvement_transfert(stock_source, stock_dest, quantite, transfer_ref, nouveau_lpn)
    
    return redirect('etat_stock')

def _transferer_quantite_sans_lpn(self, stock_source, emplacement_dest, quantite):
    """
    CAS 3 : Transfère une quantité partielle sans LPN (stock en vrac)
    """
    transfer_ref = str(uuid4())
    
    # Créer le stock destination SANS LPN
    dest_filters = {
        'reference_article': stock_source.reference_article,
        'reference_emplacement': emplacement_dest,
        'n_lot': stock_source.n_lot,
        'dlc': stock_source.dlc,
        'lpn__isnull': True  # Pas de LPN
    }
    
    if Stock.objects.filter(**dest_filters).exists():
        stock_dest = Stock.objects.get(**dest_filters)
        stock_dest.quantiter_dispo += quantite
    else:
        stock_dest = Stock.objects.create(
            reference_article=stock_source.reference_article,
            quantiter_dispo=quantite,
            quantite_reserver=0,
            reference_emplacement=emplacement_dest,
            n_lot=stock_source.n_lot,
            dlc=stock_source.dlc,
            lpn=None,  # Pas de LPN
            observation=f'Transfer IN sans LPN depuis stock ID: {stock_source.id}'
        )
    
    # Diminuer le stock source (garde son LPN original)
    stock_source.quantiter_dispo -= quantite
    stock_source.observation = f'Transfer OUT {quantite} unités sans LPN vers stock ID: {stock_dest.id}'
    stock_source.save()
    
    # Créer le mouvement sans LPN
    self._creer_mouvement_transfert(stock_source, stock_dest, quantite, transfer_ref, None)
    
    return redirect('etat_stock')

def _transferer_quantite_simple(self, stock_source, emplacement_dest, quantite, generer_lpn=False):
    """
    CAS 4 et 5 : Transfert depuis stock sans LPN
    - CAS 4 : Sans génération LPN (stock en vrac)
    - CAS 5 : Avec génération LPN
    """
    transfer_ref = str(uuid4())
    nouveau_lpn = None
    
    if generer_lpn:
        # CAS 5 : Générer un nouveau LPN
        nouveau_lpn = generate_unique_lpn()
    
    # Créer le stock destination
    dest_filters = {
        'reference_article': stock_source.reference_article,
        'reference_emplacement': emplacement_dest,
        'n_lot': stock_source.n_lot,
        'dlc': stock_source.dlc,
    }
    
    if nouveau_lpn:
        dest_filters['lpn'] = nouveau_lpn
    else:
        dest_filters['lpn__isnull'] = True
    
    if Stock.objects.filter(**dest_filters).exists():
        stock_dest = Stock.objects.get(**dest_filters)
        stock_dest.quantiter_dispo += quantite
    else:
        stock_dest = Stock.objects.create(
            reference_article=stock_source.reference_article,
            quantiter_dispo=quantite,
            quantite_reserver=0,
            reference_emplacement=emplacement_dest,
            n_lot=stock_source.n_lot,
            dlc=stock_source.dlc,
            lpn=nouveau_lpn,  # Nouveau LPN ou None
            observation=f'Transfer IN depuis stock ID: {stock_source.id}'
        )
    
    # Diminuer le stock source
    stock_source.quantiter_dispo -= quantite
    stock_source.observation = f'Transfer OUT {quantite} unités vers stock ID: {stock_dest.id}'
    stock_source.save()
    
    # Créer le mouvement
    self._creer_mouvement_transfert(stock_source, stock_dest, quantite, transfer_ref, nouveau_lpn)
    
    return redirect('etat_stock')

def _creer_mouvement_transfert(self, stock_source, stock_dest, quantite, reference_transfert, lpn):
    """Helper pour créer un mouvement de transfert"""
    MouvementStock.objects.create(
        article=stock_dest.reference_article,
        reference_article=stock_dest.reference_article.reference_article if stock_dest.reference_article else '',
        designation_article=stock_dest.reference_article.designation_article if stock_dest.reference_article else '',
        famille_article=str(stock_dest.reference_article.famille_article) if stock_dest.reference_article and stock_dest.reference_article.famille_article else '',
        rotation_type=getattr(stock_dest.reference_article, 'rotation_type', '') if stock_dest.reference_article else '',
        unite_mesure=getattr(stock_dest.reference_article, 'unite_mesure', '') if stock_dest.reference_article else '',
        tracabilite=getattr(stock_dest.reference_article, 'tracabilite', '') if stock_dest.reference_article else '',
        controle_lot_par_prevu=getattr(stock_dest.reference_article, 'controle_lot_par_prevu', '') if stock_dest.reference_article else '',
        dlc_type=getattr(stock_dest.reference_article, 'dlc_type', '') if stock_dest.reference_article else '',
        duree_vie_jours=getattr(stock_dest.reference_article, 'duree_vie_jours', None) if stock_dest.reference_article else None,
        n_lot=getattr(stock_dest, 'n_lot', '') or '',
        dlc=getattr(stock_dest, 'dlc', None),
        type_mouvement='TRANSFERT',
        quantite=quantite,
        emplacement_code=str(stock_dest.reference_emplacement) if stock_dest.reference_emplacement else '',
        emplacement_source=str(stock_source.reference_emplacement) if stock_source.reference_emplacement else '',
        reference_transfert=reference_transfert,
        lpn=lpn,
        user=self.request.user,
    )
```

#### **A4. Fonction Utilitaire pour Génération de LPN**

**Créer un module utilitaire pour générer des LPN uniques** :

```python
# master/utils.py
from datetime import datetime
from django.db import transaction
from master.models import Stock, MouvementStock

def generate_unique_lpn():
    """
    Génère un LPN unique selon le format : LPN-YYYYMMDD-NNNNN
    
    Format SAP WM standard :
    - Préfixe : LPN
    - Date : YYYYMMDD
    - Séquence : NNNNN (5 chiffres, incrémenté)
    """
    today = datetime.now().strftime('%Y%m%d')
    prefix = f"LPN-{today}-"
    
    # Trouver le dernier LPN généré aujourd'hui
    last_lpn = Stock.objects.filter(
        lpn__startswith=prefix
    ).order_by('-lpn').first()
    
    if last_lpn and last_lpn.lpn:
        # Extraire le numéro de séquence
        try:
            sequence = int(last_lpn.lpn.split('-')[-1])
            new_sequence = sequence + 1
        except (ValueError, IndexError):
            new_sequence = 1
    else:
        new_sequence = 1
    
    # Formater avec 5 chiffres
    new_lpn = f"{prefix}{new_sequence:05d}"
    
    # Vérifier l'unicité (au cas où)
    while Stock.objects.filter(lpn=new_lpn).exists() or \
          MouvementStock.objects.filter(lpn=new_lpn).exists():
        new_sequence += 1
        new_lpn = f"{prefix}{new_sequence:05d}"
    
    return new_lpn
```

#### **A5. Amélioration de l'Interface Utilisateur**

**Template amélioré avec gestion des 5 cas** (`transfere_article.html`) :

```html
{% extends 'partials/base.html' %}
{% load static %}
{% load crispy_forms_tags %}

{% block content %}
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <h4 class="card-title">Informations du Stock Source</h4>
                
                <!-- Affichage du LPN si présent -->
                {% if article.lpn %}
                <div class="alert alert-info">
                    <strong>📦 LPN :</strong> <code>{{ article.lpn }}</code>
                    <br>
                    <small>Ce stock est associé à un LPN. Vous pouvez transférer le LPN complet ou une partie.</small>
                </div>
                
                <!-- Liste des articles du LPN -->
                {% if stocks_lpn %}
                <div class="table-responsive">
                    <table class="table table-sm table-bordered">
                        <thead>
                            <tr>
                                <th>Article</th>
                                <th>Désignation</th>
                                <th>Quantité</th>
                                <th>N° Lot</th>
                                <th>DLC</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for stock in stocks_lpn %}
                            <tr>
                                <td>{{ stock.reference_article.reference_article }}</td>
                                <td>{{ stock.reference_article.designation_article }}</td>
                                <td>{{ stock.quantiter_dispo }}</td>
                                <td>{{ stock.n_lot|default:"-" }}</td>
                                <td>{% if stock.dlc %}{{ stock.dlc|date:"d/m/Y" }}{% else %}-{% endif %}</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    <p><strong>Quantité totale du LPN :</strong> {{ quantite_totale_lpn }} unités</p>
                </div>
                {% endif %}
                {% else %}
                <div class="alert alert-warning">
                    <strong>⚠️ Stock sans LPN</strong>
                    <br>
                    <small>Ce stock n'est pas associé à un LPN. Vous pouvez transférer avec ou sans génération de LPN.</small>
                </div>
                {% endif %}
                
                <!-- Informations du stock -->
                <div class="row mt-3">
                    <div class="col-md-6">
                        <p><strong>Référence Article :</strong> {{ article.reference_article.reference_article }}</p>
                        <p><strong>Désignation :</strong> {{ article.reference_article.designation_article }}</p>
                        <p><strong>Quantité Disponible :</strong> {{ article.quantiter_dispo }}</p>
                    </div>
                    <div class="col-md-6">
                        <p><strong>Emplacement Actuel :</strong> {{ article.reference_emplacement }}</p>
                        <p><strong>N° Lot :</strong> {{ article.n_lot|default:"-" }}</p>
                        <p><strong>DLC :</strong> {% if article.dlc %}{{ article.dlc|date:"d/m/Y" }}{% else %}-{% endif %}</p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Formulaire de transfert -->
<div class="row mt-3">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <h4 class="card-title">Transfert</h4>
                
                <form method="POST" id="transfer-form">
                    {% csrf_token %}
                    
                    <!-- Mode de transfert -->
                    <div class="form-group">
                        <label class="font-weight-bold">Mode de transfert :</label>
                        <div class="form-check">
                            {% if article.lpn %}
                            <!-- Options pour stock avec LPN -->
                            <input type="radio" name="mode_transfert" value="lpn_complet" id="mode_lpn_complet" class="form-check-input">
                            <label class="form-check-label" for="mode_lpn_complet">
                                <strong>Transférer le LPN complet</strong>
                                <br>
                                <small class="text-muted">Transfère tous les articles du LPN {{ article.lpn }} vers l'emplacement destination (même LPN conservé)</small>
                            </label>
                        </div>
                        <div class="form-check mt-2">
                            <input type="radio" name="mode_transfert" value="quantite_avec_lpn" id="mode_quantite_avec_lpn" class="form-check-input">
                            <label class="form-check-label" for="mode_quantite_avec_lpn">
                                <strong>Transférer quantité partielle avec nouveau LPN</strong>
                                <br>
                                <small class="text-muted">Transfère une partie et génère un nouveau LPN pour la partie transférée</small>
                            </label>
                        </div>
                        <div class="form-check mt-2">
                            <input type="radio" name="mode_transfert" value="quantite_sans_lpn" id="mode_quantite_sans_lpn" class="form-check-input">
                            <label class="form-check-label" for="mode_quantite_sans_lpn">
                                <strong>Transférer quantité partielle sans LPN</strong>
                                <br>
                                <small class="text-muted">Transfère une partie sans générer de LPN (stock en vrac)</small>
                            </label>
                        </div>
                        {% else %}
                        <!-- Options pour stock sans LPN -->
                        <div class="form-check">
                            <input type="radio" name="mode_transfert" value="quantite_simple" id="mode_quantite_simple" class="form-check-input" checked>
                            <label class="form-check-label" for="mode_quantite_simple">
                                <strong>Transférer quantité simple (sans LPN)</strong>
                                <br>
                                <small class="text-muted">Transfère sans générer de LPN (stock en vrac)</small>
                            </label>
                        </div>
                        <div class="form-check mt-2">
                            <input type="radio" name="mode_transfert" value="quantite_avec_lpn" id="mode_quantite_avec_lpn" class="form-check-input">
                            <label class="form-check-label" for="mode_quantite_avec_lpn">
                                <strong>Transférer avec génération de nouveau LPN</strong>
                                <br>
                                <small class="text-muted">Transfère et génère un nouveau LPN pour le stock destination</small>
                            </label>
                        </div>
                        {% endif %}
                    </div>
                    
                    <!-- Champs du formulaire -->
                    <div id="form-fields">
                        {{ form|crispy }}
                    </div>
                    
                    <button type="submit" class="btn btn-primary mt-3">
                        <i class="mdi mdi-check"></i> Valider le transfert
                    </button>
                </form>
            </div>
        </div>
    </div>
</div>

<!-- JavaScript pour gérer les modes -->
<script>
    $(document).ready(function() {
        var hasLpn = {{ article.lpn|yesno:"true,false" }};
        
        function updateFormFields() {
            var mode = $('input[name="mode_transfert"]:checked').val();
            var quantiteField = $('#id_quantiter_dispo');
            var genererLpnField = $('#id_generer_nouveau_lpn');
            
            if (mode === 'lpn_complet') {
                // Désactiver le champ quantité
                quantiteField.prop('disabled', true);
                quantiteField.val('');
                genererLpnField.prop('checked', false);
                genererLpnField.prop('disabled', true);
            } else {
                // Activer le champ quantité
                quantiteField.prop('disabled', false);
                genererLpnField.prop('disabled', false);
                
                if (mode === 'quantite_avec_lpn') {
                    genererLpnField.prop('checked', true);
                } else {
                    genererLpnField.prop('checked', false);
                }
            }
        }
        
        // Écouter les changements de mode
        $('input[name="mode_transfert"]').change(updateFormFields);
        
        // Initialiser au chargement
        updateFormFields();
    });
</script>
{% endblock %}
```

---

### **B. Transfert d'Articles - API PDA/Mobile**

#### **B1. Nouvelle API pour Transfert par LPN**

**Problème actuel** :
- L'API actuelle ne supporte que le transfert par code-barres d'article
- Pas de support explicite pour transfert par LPN

**Solution proposée** :

```python
# mobile/views.py - Nouvelle classe
class TransfertLpnView(APIView):
    """
    Vue pour gérer les transferts par LPN (License Plate Number).
    Transfère tous les articles associés à un LPN.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Traite un transfert par LPN.
        
        Body:
        {
            "lpn": "000123456789012345",
            "reference_emplacement": "EMP-001",
            "transfert_partiel": false,  # Si true, permet transfert partiel
            "quantite_partielle": null   # Si transfert_partiel=true
        }
        """
        lpn = request.data.get('lpn')
        reference_emplacement = request.data.get('reference_emplacement')
        transfert_partiel = request.data.get('transfert_partiel', False)
        quantite_partielle = request.data.get('quantite_partielle')
        
        if not all([lpn, reference_emplacement]):
            return Response(
                {"error": "Le LPN et la référence d'emplacement sont requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que le LPN existe
        stocks_lpn = Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0)
        if not stocks_lpn.exists():
            return Response(
                {"error": f"Le LPN {lpn} n'existe pas ou n'a pas de stock disponible"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Vérifier l'emplacement destination
        emplacement = Emplacement.objects.filter(reference_emplacement=reference_emplacement).first()
        if not emplacement:
            return Response(
                {"error": f"Emplacement {reference_emplacement} non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Valider la compatibilité de zone
        validation_result = self._valider_compatibilite_zone(stocks_lpn.first(), emplacement)
        if not validation_result['valide']:
            return Response(
                {"error": validation_result['message']},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Effectuer le transfert
        if transfert_partiel and quantite_partielle:
            result = self._transferer_lpn_partiel(lpn, emplacement, quantite_partielle)
        else:
            result = self._transferer_lpn_complet(lpn, emplacement)
        
        return Response({
            "message": "Transfert LPN effectué avec succès",
            "lpn": lpn,
            "emplacement_source": result['emplacement_source'],
            "emplacement_dest": reference_emplacement,
            "articles_transferes": result['articles_transferes'],
            "reference_transfert": result['reference_transfert']
        }, status=status.HTTP_200_OK)
    
    def _valider_compatibilite_zone(self, stock_source, emplacement_dest):
        """
        Valide que le transfert est compatible avec les règles de zone.
        """
        # Vérifier que l'emplacement destination accepte ce type d'article
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return {
                'valide': False,
                'message': f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué"
            }
        
        # Vérifier les règles de zone (si zone de stockage vs zone de transit)
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle : pas de transfert direct depuis zone de transit vers zone de stockage
            # (nécessite passage par réception)
            if (zone_source.zone_type.type_code == 'TRANSIT' and 
                zone_dest.zone_type.type_code == 'STORAGE'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de transit vers zone de stockage nécessite une réception"
                }
        
        return {'valide': True}
    
    def _transferer_lpn_complet(self, lpn, emplacement_dest):
        """Transfère tous les stocks d'un LPN vers un emplacement"""
        stocks_source = Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0)
        transfer_ref = str(uuid4())
        articles_transferes = []
        emplacement_source = None
        
        for stock_source in stocks_source:
            if not emplacement_source:
                emplacement_source = stock_source.reference_emplacement
            
            # Créer ou mettre à jour stock destination
            dest_filters = {
                'reference_article': stock_source.reference_article,
                'reference_emplacement': emplacement_dest,
                'n_lot': stock_source.n_lot,
                'dlc': stock_source.dlc,
                'lpn': lpn  # Conserver le LPN
            }
            
            quantite_transferee = stock_source.quantiter_dispo
            
            if Stock.objects.filter(**dest_filters).exists():
                stock_dest = Stock.objects.get(**dest_filters)
                stock_dest.quantiter_dispo += quantite_transferee
            else:
                stock_dest = Stock.objects.create(
                    reference_article=stock_source.reference_article,
                    quantiter_dispo=quantite_transferee,
                    quantite_reserver=0,
                    reference_emplacement=emplacement_dest,
                    n_lot=stock_source.n_lot,
                    dlc=stock_source.dlc,
                    lpn=lpn,
                    observation=f'Transfer IN LPN {lpn} depuis stock ID: {stock_source.id}'
                )
            
            # Diminuer stock source
            stock_source.quantiter_dispo = 0
            stock_source.observation = f'Transfer OUT LPN {lpn} vers stock ID: {stock_dest.id}'
            stock_source.save()
            
            # Créer mouvement
            MouvementStock.objects.create(
                article=stock_dest.reference_article,
                reference_article=stock_dest.reference_article.reference_article,
                designation_article=stock_dest.reference_article.designation_article,
                famille_article=str(stock_dest.reference_article.famille_article) if stock_dest.reference_article.famille_article else '',
                rotation_type=getattr(stock_dest.reference_article, 'rotation_type', ''),
                unite_mesure=getattr(stock_dest.reference_article, 'unite_mesure', ''),
                tracabilite=getattr(stock_dest.reference_article, 'tracabilite', ''),
                controle_lot_par_prevu=getattr(stock_dest.reference_article, 'controle_lot_par_prevu', ''),
                dlc_type=getattr(stock_dest.reference_article, 'dlc_type', ''),
                duree_vie_jours=getattr(stock_dest.reference_article, 'duree_vie_jours', None),
                n_lot=getattr(stock_dest, 'n_lot', '') or '',
                dlc=getattr(stock_dest, 'dlc', None),
                type_mouvement='TRANSFERT',
                quantite=quantite_transferee,
                emplacement_code=str(emplacement_dest),
                emplacement_source=str(stock_source.reference_emplacement),
                reference_transfert=transfer_ref,
                lpn=lpn,
                user=self.request.user,
            )
            
            articles_transferes.append({
                'article': stock_dest.reference_article.reference_article,
                'quantite': quantite_transferee
            })
        
        return {
            'emplacement_source': str(emplacement_source),
            'articles_transferes': articles_transferes,
            'reference_transfert': transfer_ref
        }
    
    def _transferer_lpn_partiel(self, lpn, emplacement_dest, quantite):
        """Transfère une quantité partielle d'un LPN"""
        # Implémentation similaire mais avec gestion de quantité partielle
        # Nécessite de choisir quel article du LPN transférer (FIFO, LIFO, etc.)
        pass
```

#### **B2. Amélioration de l'API Transfert Existante avec Gestion des 5 Cas**

**Améliorations pour `TransfertView` avec support des 5 cas** :

```python
# mobile/views.py - Amélioration TransfertView
class TransfertView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Amélioration : Support du transfert par LPN ou par code-barres avec gestion des 5 cas
        
        Body:
        {
            "cod_barre": "1234567890123",  # Code-barres article (optionnel si lpn fourni)
            "lpn": "LPN-20241208-00001",   # LPN (optionnel si cod_barre fourni)
            "reference_emplacement": "EMP-001",
            "quantite": 10,                 # Quantité (requis si transfert partiel)
            "mode_transfert": "quantite_avec_lpn",  # Mode : lpn_complet, quantite_avec_lpn, quantite_sans_lpn, quantite_simple
            "generer_nouveau_lpn": true     # Générer nouveau LPN (si mode quantite_avec_lpn)
        }
        """
        lpn = request.data.get('lpn')
        cod_barre = request.data.get('cod_barre')
        reference_emplacement = request.data.get('reference_emplacement')
        quantite = request.data.get('quantite')
        mode_transfert = request.data.get('mode_transfert', 'quantite_simple')
        generer_nouveau_lpn = request.data.get('generer_nouveau_lpn', False)
        
        # Si LPN fourni, utiliser le transfert par LPN complet
        if lpn and not cod_barre:
            transfert_lpn_view = TransfertLpnView()
            return transfert_lpn_view.post(request, *args, **kwargs)
        
        # Sinon, logique par code-barres avec gestion des 5 cas
        if not cod_barre or not reference_emplacement:
            return Response(
                {"error": "Le code-barres et la référence d'emplacement sont requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer l'article
        article = Article.objects.filter(cod_bar1=cod_barre).first()
        if not article:
            return Response(
                {"error": f"Article non trouvé avec le code-barres: {cod_barre}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Récupérer l'emplacement
        emplacement = Emplacement.objects.filter(reference_emplacement=reference_emplacement).first()
        if not emplacement:
            return Response(
                {"error": f"Emplacement {reference_emplacement} non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Trouver le stock source
        stock_source = Stock.objects.filter(
            reference_article=article,
            quantiter_dispo__gt=0
        ).first()
        
        if not stock_source:
            return Response(
                {"error": f"Aucun stock disponible pour l'article {article.reference_article}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Déterminer le mode selon la présence du LPN
        has_lpn = hasattr(stock_source, 'lpn') and stock_source.lpn
        
        if mode_transfert == 'lpn_complet':
            if not has_lpn:
                return Response(
                    {"error": "Impossible de transférer le LPN complet : le stock source n'a pas de LPN"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return self._transferer_lpn_complet_pda(stock_source.lpn, emplacement)
        
        elif mode_transfert == 'quantite_avec_lpn':
            if not quantite:
                return Response(
                    {"error": "La quantité est requise pour un transfert partiel"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return self._transferer_quantite_avec_lpn_pda(stock_source, emplacement, quantite)
        
        elif mode_transfert == 'quantite_sans_lpn':
            if not quantite:
                return Response(
                    {"error": "La quantité est requise pour un transfert partiel"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return self._transferer_quantite_sans_lpn_pda(stock_source, emplacement, quantite)
        
        else:  # quantite_simple
            if not quantite:
                return Response(
                    {"error": "La quantité est requise"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return self._transferer_quantite_simple_pda(stock_source, emplacement, quantite, generer_nouveau_lpn)
    
    def _transferer_lpn_complet_pda(self, lpn, emplacement_dest):
        """CAS 1 : Transfert LPN complet (PDA)"""
        from uuid import uuid4
        
        stocks_source = Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0)
        transfer_ref = str(uuid4())
        articles_transferes = []
        emplacement_source = None
        
        for stock_source in stocks_source:
            if not emplacement_source:
                emplacement_source = stock_source.reference_emplacement
            
            # Créer ou mettre à jour stock destination avec même LPN
            dest_filters = {
                'reference_article': stock_source.reference_article,
                'reference_emplacement': emplacement_dest,
                'n_lot': stock_source.n_lot,
                'dlc': stock_source.dlc,
                'lpn': lpn  # Conserver le même LPN
            }
            
            quantite_transferee = stock_source.quantiter_dispo
            
            if Stock.objects.filter(**dest_filters).exists():
                stock_dest = Stock.objects.get(**dest_filters)
                stock_dest.quantiter_dispo += quantite_transferee
            else:
                stock_dest = Stock.objects.create(
                    reference_article=stock_source.reference_article,
                    quantiter_dispo=quantite_transferee,
                    quantite_reserver=0,
                    reference_emplacement=emplacement_dest,
                    n_lot=stock_source.n_lot,
                    dlc=stock_source.dlc,
                    lpn=lpn,
                    observation=f'Transfer IN LPN {lpn} depuis stock ID: {stock_source.id}'
                )
            
            # Diminuer stock source
            stock_source.quantiter_dispo = 0
            stock_source.observation = f'Transfer OUT LPN {lpn} vers stock ID: {stock_dest.id}'
            stock_source.save()
            
            # Créer mouvement
            self._creer_mouvement_transfert_pda(stock_source, stock_dest, quantite_transferee, transfer_ref, lpn)
            
            articles_transferes.append({
                'article': stock_dest.reference_article.reference_article,
                'quantite': quantite_transferee
            })
        
        return Response({
            "message": "Transfert LPN complet effectué",
            "lpn": lpn,
            "emplacement_source": str(emplacement_source),
            "emplacement_dest": str(emplacement_dest),
            "articles_transferes": articles_transferes,
            "reference_transfert": transfer_ref
        }, status=status.HTTP_200_OK)
    
    def _transferer_quantite_avec_lpn_pda(self, stock_source, emplacement_dest, quantite):
        """CAS 2 : Transfert quantité avec nouveau LPN (PDA)"""
        from master.utils import generate_unique_lpn
        from uuid import uuid4
        
        nouveau_lpn = generate_unique_lpn()
        transfer_ref = str(uuid4())
        
        # Créer stock destination avec nouveau LPN
        dest_filters = {
            'reference_article': stock_source.reference_article,
            'reference_emplacement': emplacement_dest,
            'n_lot': stock_source.n_lot,
            'dlc': stock_source.dlc,
            'lpn': nouveau_lpn
        }
        
        if Stock.objects.filter(**dest_filters).exists():
            stock_dest = Stock.objects.get(**dest_filters)
            stock_dest.quantiter_dispo += quantite
        else:
            stock_dest = Stock.objects.create(
                reference_article=stock_source.reference_article,
                quantiter_dispo=quantite,
                quantite_reserver=0,
                reference_emplacement=emplacement_dest,
                n_lot=stock_source.n_lot,
                dlc=stock_source.dlc,
                lpn=nouveau_lpn,
                observation=f'Transfer IN avec nouveau LPN {nouveau_lpn} depuis stock ID: {stock_source.id}'
            )
        
        # Diminuer stock source
        stock_source.quantiter_dispo -= quantite
        stock_source.save()
        
        # Créer mouvement
        self._creer_mouvement_transfert_pda(stock_source, stock_dest, quantite, transfer_ref, nouveau_lpn)
        
        return Response({
            "message": "Transfert effectué avec nouveau LPN",
            "nouveau_lpn": nouveau_lpn,
            "quantite": quantite,
            "emplacement_dest": str(emplacement_dest)
        }, status=status.HTTP_200_OK)
    
    def _transferer_quantite_sans_lpn_pda(self, stock_source, emplacement_dest, quantite):
        """CAS 3 : Transfert quantité sans LPN (PDA)"""
        from uuid import uuid4
        
        transfer_ref = str(uuid4())
        
        # Créer stock destination sans LPN
        dest_filters = {
            'reference_article': stock_source.reference_article,
            'reference_emplacement': emplacement_dest,
            'n_lot': stock_source.n_lot,
            'dlc': stock_source.dlc,
            'lpn__isnull': True
        }
        
        if Stock.objects.filter(**dest_filters).exists():
            stock_dest = Stock.objects.get(**dest_filters)
            stock_dest.quantiter_dispo += quantite
        else:
            stock_dest = Stock.objects.create(
                reference_article=stock_source.reference_article,
                quantiter_dispo=quantite,
                quantite_reserver=0,
                reference_emplacement=emplacement_dest,
                n_lot=stock_source.n_lot,
                dlc=stock_source.dlc,
                lpn=None,
                observation=f'Transfer IN sans LPN depuis stock ID: {stock_source.id}'
            )
        
        # Diminuer stock source
        stock_source.quantiter_dispo -= quantite
        stock_source.save()
        
        # Créer mouvement
        self._creer_mouvement_transfert_pda(stock_source, stock_dest, quantite, transfer_ref, None)
        
        return Response({
            "message": "Transfert effectué sans LPN",
            "quantite": quantite,
            "emplacement_dest": str(emplacement_dest)
        }, status=status.HTTP_200_OK)
    
    def _transferer_quantite_simple_pda(self, stock_source, emplacement_dest, quantite, generer_lpn):
        """CAS 4 et 5 : Transfert quantité simple (PDA)"""
        from master.utils import generate_unique_lpn
        from uuid import uuid4
        
        transfer_ref = str(uuid4())
        nouveau_lpn = generate_unique_lpn() if generer_lpn else None
        
        # Créer stock destination
        dest_filters = {
            'reference_article': stock_source.reference_article,
            'reference_emplacement': emplacement_dest,
            'n_lot': stock_source.n_lot,
            'dlc': stock_source.dlc,
        }
        
        if nouveau_lpn:
            dest_filters['lpn'] = nouveau_lpn
        else:
            dest_filters['lpn__isnull'] = True
        
        if Stock.objects.filter(**dest_filters).exists():
            stock_dest = Stock.objects.get(**dest_filters)
            stock_dest.quantiter_dispo += quantite
        else:
            stock_dest = Stock.objects.create(
                reference_article=stock_source.reference_article,
                quantiter_dispo=quantite,
                quantite_reserver=0,
                reference_emplacement=emplacement_dest,
                n_lot=stock_source.n_lot,
                dlc=stock_source.dlc,
                lpn=nouveau_lpn,
                observation=f'Transfer IN depuis stock ID: {stock_source.id}'
            )
        
        # Diminuer stock source
        stock_source.quantiter_dispo -= quantite
        stock_source.save()
        
        # Créer mouvement
        self._creer_mouvement_transfert_pda(stock_source, stock_dest, quantite, transfer_ref, nouveau_lpn)
        
        return Response({
            "message": "Transfert effectué",
            "quantite": quantite,
            "lpn": nouveau_lpn if nouveau_lpn else None,
            "emplacement_dest": str(emplacement_dest)
        }, status=status.HTTP_200_OK)
    
    def _creer_mouvement_transfert_pda(self, stock_source, stock_dest, quantite, reference_transfert, lpn):
        """Helper pour créer mouvement transfert (PDA)"""
        MouvementStock.objects.create(
            article=stock_dest.reference_article,
            reference_article=stock_dest.reference_article.reference_article if stock_dest.reference_article else '',
            designation_article=stock_dest.reference_article.designation_article if stock_dest.reference_article else '',
            famille_article=str(stock_dest.reference_article.famille_article) if stock_dest.reference_article and stock_dest.reference_article.famille_article else '',
            rotation_type=getattr(stock_dest.reference_article, 'rotation_type', '') if stock_dest.reference_article else '',
            unite_mesure=getattr(stock_dest.reference_article, 'unite_mesure', '') if stock_dest.reference_article else '',
            tracabilite=getattr(stock_dest.reference_article, 'tracabilite', '') if stock_dest.reference_article else '',
            controle_lot_par_prevu=getattr(stock_dest.reference_article, 'controle_lot_par_prevu', '') if stock_dest.reference_article else '',
            dlc_type=getattr(stock_dest.reference_article, 'dlc_type', '') if stock_dest.reference_article else '',
            duree_vie_jours=getattr(stock_dest.reference_article, 'duree_vie_jours', None) if stock_dest.reference_article else None,
            n_lot=getattr(stock_dest, 'n_lot', '') or '',
            dlc=getattr(stock_dest, 'dlc', None),
            type_mouvement='TRANSFERT',
            quantite=quantite,
            emplacement_code=str(stock_dest.reference_emplacement) if stock_dest.reference_emplacement else '',
            emplacement_source=str(stock_source.reference_emplacement) if stock_source.reference_emplacement else '',
            reference_transfert=reference_transfert,
            lpn=lpn,
            user=self.request.user,
        )
```

#### **B3. Nouvelle API pour Liste des Transferts LPN**

```python
# mobile/views.py
class TransfertLpnListAPIView(APIView):
    """
    Liste tous les transferts effectués par LPN.
    """
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, MobileUserPermission]
    
    def get(self, request, *args, **kwargs):
        """
        Retourne la liste des transferts LPN.
        
        Query params:
        - lpn: Filtrer par LPN
        - date_debut: Date de début
        - date_fin: Date de fin
        """
        lpn = request.query_params.get('lpn')
        date_debut = request.query_params.get('date_debut')
        date_fin = request.query_params.get('date_fin')
        
        mouvements = MouvementStock.objects.filter(
            type_mouvement='TRANSFERT',
            lpn__isnull=False
        )
        
        if lpn:
            mouvements = mouvements.filter(lpn=lpn)
        
        if date_debut:
            mouvements = mouvements.filter(date__gte=date_debut)
        
        if date_fin:
            mouvements = mouvements.filter(date__lte=date_fin)
        
        # Grouper par LPN et référence de transfert
        transferts = {}
        for mouvement in mouvements.order_by('-date'):
            key = f"{mouvement.lpn}_{mouvement.reference_transfert}"
            if key not in transferts:
                transferts[key] = {
                    'lpn': mouvement.lpn,
                    'reference_transfert': mouvement.reference_transfert,
                    'date': mouvement.date,
                    'emplacement_source': mouvement.emplacement_source,
                    'emplacement_dest': mouvement.emplacement_code,
                    'articles': []
                }
            
            transferts[key]['articles'].append({
                'reference_article': mouvement.reference_article,
                'designation': mouvement.designation_article,
                'quantite': mouvement.quantite,
                'n_lot': mouvement.n_lot,
                'dlc': mouvement.dlc.strftime('%Y-%m-%d') if mouvement.dlc else None
            })
        
        return Response({
            'transferts': list(transferts.values())
        }, status=status.HTTP_200_OK)
```

---

### **C. Améliorations Transversales**

#### **C1. Validation des Contraintes SAP**

**Problème** : Pas de validation des contraintes typiques SAP WM

**Solution** : Créer un module de validation

```python
# master/validators.py - Nouveau fichier
class TransfertValidator:
    """
    Validateur pour les transferts selon les règles SAP WM.
    """
    
    @staticmethod
    def valider_transfert(stock_source, emplacement_dest, quantite=None):
        """
        Valide un transfert selon les règles SAP WM.
        
        Retourne: (valide: bool, message: str)
        """
        # 1. Vérifier que le stock source n'est pas bloqué
        if stock_source.quantite_reserver > 0:
            return False, "Le stock source est réservé et ne peut pas être transféré"
        
        # 2. Vérifier que l'emplacement destination n'est pas bloqué
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return False, f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué"
        
        # 3. Vérifier la quantité disponible
        if quantite and quantite > stock_source.quantiter_dispo:
            return False, f"Quantité demandée ({quantite}) supérieure à la quantité disponible ({stock_source.quantiter_dispo})"
        
        # 4. Vérifier les règles de zone
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle : pas de transfert depuis zone de transit vers zone de stockage
            if (zone_source.zone_type.type_code == 'TRANSIT' and 
                zone_dest.zone_type.type_code == 'STORAGE'):
                return False, "Transfert impossible : zone de transit vers zone de stockage nécessite une réception"
        
        # 5. Vérifier la capacité de l'emplacement (si paramétré)
        # TODO: Implémenter selon les règles métier
        
        return True, "Transfert valide"
```

#### **C2. Gestion des Erreurs et Logging**

**Amélioration** : Ajouter un logging structuré pour les transferts

```python
# master/utils.py
import logging

logger = logging.getLogger('wms.transfert')

def logger_transfert(operation, lpn=None, article=None, emplacement_source=None, 
                     emplacement_dest=None, quantite=None, user=None, success=True, error=None):
    """
    Log structuré pour les transferts.
    """
    log_data = {
        'operation': operation,  # 'TRANSFERT_ARTICLE', 'TRANSFERT_LPN'
        'lpn': lpn,
        'article': article,
        'emplacement_source': emplacement_source,
        'emplacement_dest': emplacement_dest,
        'quantite': quantite,
        'user': user.username if user else None,
        'success': success,
        'error': str(error) if error else None
    }
    
    if success:
        logger.info(f"Transfert réussi: {log_data}")
    else:
        logger.error(f"Transfert échoué: {log_data}")
```

#### **C3. Amélioration du Modèle TransfertMobile**

**Ajout de champs pour le support LPN** :

```python
# mobile/models.py - Amélioration TransfertMobile
class TransfertMobile(models.Model):
    # ... champs existants ...
    
    # NOUVEAU : Support LPN
    lpn = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        verbose_name="LPN",
        help_text="License Plate Number pour transfert par LPN"
    )
    type_transfert = models.CharField(
        max_length=20,
        choices=[
            ('ARTICLE', 'Transfert par Article'),
            ('LPN', 'Transfert par LPN'),
        ],
        default='ARTICLE',
        verbose_name="Type de transfert"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['lpn', 'statut_transfert']),
            models.Index(fields=['type_transfert', 'statut_transfert']),
        ]
```

---

## 📊 Tableau Récapitulatif des Améliorations

| Fonctionnalité | État Actuel | Amélioration Proposée | Priorité |
|---------------|-------------|----------------------|----------|
| **Transfert Article Web - 5 Cas** | ✅ Basique (1 cas) | ✅ Support des 5 cas SAP WM | 🔴 Haute |
| **Transfert Article PDA - 5 Cas** | ✅ Basique (1 cas) | ✅ Support des 5 cas SAP WM | 🔴 Haute |
| **Transfert LPN Web** | ❌ Absent | ✅ Nouvelle fonctionnalité | 🔴 Haute |
| **Transfert LPN PDA** | ❌ Absent | ✅ Nouvelle API dédiée | 🔴 Haute |
| **Génération LPN Automatique** | ⚠️ Partiel | ✅ Fonction utilitaire complète | 🔴 Haute |
| **Division de LPN (Split)** | ❌ Absent | ✅ Support transfert partiel avec nouveau LPN | 🔴 Haute |
| **Validation Contraintes SAP** | ❌ Absent | ✅ Module de validation | 🟡 Moyenne |
| **Logging Structuré** | ⚠️ Partiel | ✅ Logging complet | 🟢 Basse |
| **Historique Transferts LPN** | ⚠️ Partiel | ✅ Vue dédiée | 🟡 Moyenne |

### **Détail des 5 Cas de Transfert par Article**

| Cas | Description | LPN Source | LPN Destination | Implémentation |
|-----|-------------|------------|-----------------|----------------|
| **CAS 1** | Transfert LPN complet | ✅ Avec LPN | Même LPN | ✅ Web + PDA |
| **CAS 2** | Transfert partiel avec nouveau LPN | ✅ Avec LPN | **Nouveau LPN** | ✅ Web + PDA |
| **CAS 3** | Transfert partiel sans LPN | ✅ Avec LPN | **Pas de LPN** | ✅ Web + PDA |
| **CAS 4** | Transfert simple sans LPN | ❌ Sans LPN | **Pas de LPN** | ✅ Web + PDA |
| **CAS 5** | Transfert avec génération LPN | ❌ Sans LPN | **Nouveau LPN** | ✅ Web + PDA |

---

## 🚀 Plan d'Implémentation Recommandé

### **Phase 1 : Améliorations Critiques (2-3 semaines)**
1. ✅ Ajout support LPN dans formulaire web
2. ✅ Nouvelle API `TransfertLpnView` pour PDA
3. ✅ Validation des contraintes de zone
4. ✅ Amélioration de l'interface web avec affichage LPN

### **Phase 2 : Fonctionnalités Avancées (2-3 semaines)**
1. ✅ Transfert partiel de LPN
2. ✅ Historique et reporting des transferts LPN
3. ✅ Amélioration du modèle `TransfertMobile`
4. ✅ Logging structuré

### **Phase 3 : Optimisations (1-2 semaines)**
1. ✅ Validation de capacité d'emplacement
2. ✅ Support transferts en masse (multi-LPN)
3. ✅ Notifications et alertes

---

## 📝 Notes Techniques

### **Compatibilité SAP WM**

Les améliorations proposées sont alignées avec les concepts SAP WM :
- **LPN** : Équivalent à `LQUA-LENUM` (License Plate Number)
- **Transfert Interne** : Équivalent à `LTAP` (Transfer Order Item)
- **Zone** : Équivalent à `LAGP-ZONE` (Storage Zone)
- **Mouvement** : Équivalent à `LQUA` historique

### **Performance**

- Utiliser `select_related` et `prefetch_related` pour optimiser les requêtes
- Indexer les champs `lpn` et `reference_transfert` dans `MouvementStock`
- Utiliser des transactions atomiques pour garantir la cohérence

### **Sécurité**

- Valider les permissions utilisateur pour les transferts
- Logger toutes les opérations de transfert
- Valider les données d'entrée (LPN format, emplacement valide)

---

## ✅ Conclusion

### **Confirmation Conformité SAP WM**

✅ **OUI, la séparation en deux actions distinctes est conforme à SAP WM** :
- **Action 1 : Transfert Article** → Gère les 5 cas selon la présence du LPN
- **Action 2 : Transfert LPN** → Transfère l'unité logistique complète

### **Les 5 Cas de Transfert par Article sont Conformes SAP WM**

| Cas | Équivalent SAP WM | Table SAP | Statut |
|-----|-------------------|-----------|--------|
| **CAS 1** | Transfert interne complet LQUA | `LQUA` (même LENUM) | ✅ Conforme |
| **CAS 2** | Division de LPN (Split) | `LQUA` (nouveau LENUM) | ✅ Conforme |
| **CAS 3** | Transfert vers stock bulk | `LQUA` (LENUM = NULL) | ✅ Conforme |
| **CAS 4** | Transfert stock bulk | `LQUA` (LENUM = NULL) | ✅ Conforme |
| **CAS 5** | Création LPN lors transfert | `LQUA` (nouveau LENUM) | ✅ Conforme |

### **Bénéfices des Améliorations**

Les améliorations proposées permettront au système WMS de :
1. ✅ **Gérer les transferts par LPN de manière native** (5 cas distincts)
2. ✅ **Respecter les contraintes et règles SAP WM** (division LPN, stock bulk)
3. ✅ **Offrir une meilleure expérience utilisateur** (Web et PDA)
4. ✅ **Assurer une traçabilité complète** des transferts avec ou sans LPN
5. ✅ **Générer automatiquement des LPN uniques** selon les standards SAP

### **Recommandation Finale**

**✅ IMPLÉMENTATION RECOMMANDÉE** :
- Séparer en **2 actions distinctes** sur l'état de stock :
  - **"Transférer Article"** → Gère les 5 cas automatiquement selon la présence du LPN
  - **"Transférer LPN"** → Transfère l'unité logistique complète
- Cette approche est **100% conforme aux standards SAP WM** et offre une flexibilité maximale

Ces améliorations sont essentielles pour un système WMS professionnel aligné avec les standards SAP WM.

