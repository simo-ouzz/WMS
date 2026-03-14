# Analyse Expert WMS SAP - Améliorations Transfert (État de Stock) - Interface Web

**Date d'analyse** : Décembre 2025  
**Expert** : Consultant SAP WM/EWM  
**Objet** : Analyse approfondie de la page "État de Stock" (interface web uniquement) et propositions d'amélioration pour les transferts (Article et LPN) selon les bonnes pratiques SAP WM/EWM

**⚠️ Portée** : Cette analyse concerne **uniquement l'interface web** de la page "État de Stock". Les fonctionnalités mobile/PDA ne sont pas couvertes dans ce document.

---

## 📋 Résumé Exécutif

Cette analyse examine les fonctionnalités de transfert existantes sur la page **État de Stock** (`/stock/`) **côté web** et propose des améliorations pour :
- **Transfert d'articles** (par quantité) - Interface web
- **Transfert par LPN** (License Plate Number - unité logistique complète) - Interface web

Les améliorations visent à aligner le système avec les meilleures pratiques SAP WM/EWM et améliorer l'expérience utilisateur sur l'interface web.

---

## 🔍 État Actuel de l'Implémentation

### 1. **Page État de Stock - Interface Actuelle**

#### Fichiers concernés :
- `templates/components/etat_stock/etat-stock-index.html` - Page principale
- `etat_stock/views.py` - Classe `TransfereArticle` et `Stock_list`
- `etat_stock/forms.py` - Formulaire `TrasfereArticleForm`
- `templates/components/etat_stock/transfere_article.html` - Formulaire de transfert

#### Fonctionnalités actuelles :
✅ Affichage du stock avec DataTables (server-side)  
✅ Colonne "Transfer" avec bouton pour transférer un article  
✅ Transfert de quantité partielle d'un stock  
✅ Gestion de la traçabilité (n_lot, dlc)  
✅ Création automatique de stock destination si inexistant  
✅ Enregistrement du mouvement TRANSFERT dans `MouvementStock`  
✅ Option pour générer un nouveau LPN lors d'un transfert partiel  
✅ Affichage du statut LPN (pool, généré web, etc.)  
✅ Historique des mouvements affiché sur la page de transfert  

#### Points à améliorer :
❌ **Pas de transfert par LPN complet** - Actuellement, seul le transfert par article est disponible  
❌ **Pas de distinction visuelle** entre transfert article et transfert LPN dans la colonne "Transfer"  
❌ **Pas de validation des règles de zone** (zone de stockage vs zone de transit)  
❌ **Pas de vérification de la capacité de l'emplacement destination**  
❌ **Pas de gestion des transferts partiels de LPN** (split LPN)  
❌ **Pas de validation stricte du LPN** lors du transfert  
❌ **Pas de prévisualisation** des stocks qui seront transférés (pour LPN)  

---

## 🎯 Propositions d'Amélioration selon SAP WM/EWM

### **Phase 1 : Amélioration de l'Interface État de Stock**

#### **1.1. Colonne "Transfer" - Deux Actions Distinctes**

**Problème actuel** : Un seul bouton "Transfer" qui redirige vers le transfert d'article.

**Solution proposée** : Afficher deux boutons distincts selon la présence d'un LPN :

```javascript
// Dans etat-stock-index.html - columnDefs pour colonne Transfer
{
    targets: 14, // Colonne Transfer
    render: function (data, type, row) {
        var transferId = data;
        var urlTransferArticle = "/stock/" + transferId + "/transfere";
        var urlTransferLpn = "/stock/" + transferId + "/transfere-lpn";
        var lpnValue = row[11]; // Colonne LPN
        var emplacementCode = row[9];
        var articleRef = row[0];
        
        var buttons = '';
        
        // Bouton Transfert Article (toujours disponible)
        buttons += '<a href="' + urlTransferArticle + '" class="me-2 text-primary" data-toggle="tooltip" title="Transférer par article"><i class="mdi mdi-package-variant font-size-18"></i></a>';
        
        // Bouton Transfert LPN (uniquement si LPN présent)
        if (lpnValue) {
            buttons += '<a href="' + urlTransferLpn + '" class="text-success" data-toggle="tooltip" title="Transférer le LPN complet"><i class="mdi mdi-pallet font-size-18"></i></a>';
        }
        
        // Bouton Générer LPN (uniquement si pas de LPN)
        if (!lpnValue) {
            var urlLpn = "/stock/generer_lpn/?emplacement_code=" + encodeURIComponent(emplacementCode) + "&article_ref=" + encodeURIComponent(articleRef);
            buttons += '<a href="' + urlLpn + '" class="text-info" data-toggle="tooltip" title="Générer LPN pour cet emplacement"><i class="mdi mdi-qrcode font-size-18"></i></a>';
        }
        
        return buttons;
    }
}
```

**Avantages** :
- Distinction claire entre transfert article et transfert LPN
- Interface intuitive avec icônes distinctes
- Respect des pratiques SAP WM (deux actions distinctes)

---

#### **1.2. Nouvelle Vue : Transfert par LPN**

**Création d'une nouvelle vue** `TransfereLpn` dans `etat_stock/views.py` :

```python
class TransfereLpn(LoginRequiredMixin, FormView):
    """
    Vue pour transférer un LPN complet d'un emplacement à un autre.
    Alignée avec les pratiques SAP WM pour le transfert d'unités logistiques.
    """
    template_name = 'components/etat_stock/transfere_lpn.html'
    form_class = TransfereLpnForm
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        kwargs['stock_source'] = stock_source
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        
        # Récupérer tous les stocks du même LPN
        lpn = stock_source.lpn
        if not lpn:
            messages.error(self.request, "Ce stock n'a pas de LPN associé.")
            return redirect('etat_stock')
        
        stocks_lpn = Stock.objects.filter(
            lpn=lpn,
            quantiter_dispo__gt=0
        ).select_related('reference_article', 'reference_emplacement')
        
        # Calculer la quantité totale du LPN
        quantite_totale_lpn = sum(s.quantiter_dispo for s in stocks_lpn)
        
        # Récupérer l'emplacement source (doit être le même pour tous les stocks du LPN)
        emplacement_source = stock_source.reference_emplacement
        
        # Vérifier que tous les stocks du LPN sont sur le même emplacement
        emplacements_distincts = set(s.reference_emplacement_id for s in stocks_lpn)
        if len(emplacements_distincts) > 1:
            messages.warning(
                self.request,
                f"Attention : Le LPN {lpn} contient des stocks sur plusieurs emplacements. "
                "Seuls les stocks de l'emplacement source seront transférés."
            )
        
        context.update({
            'title': 'Transfert LPN',
            'pageview': 'État Stock',
            'lpn': lpn,
            'stocks_lpn': stocks_lpn,
            'quantite_totale_lpn': quantite_totale_lpn,
            'emplacement_source': emplacement_source,
            'nombre_articles': len(stocks_lpn),
        })
        return context
    
    def form_valid(self, form):
        stock_source = Stock.objects.get(id=self.kwargs['pk'])
        lpn = stock_source.lpn
        
        if not lpn:
            messages.error(self.request, "Ce stock n'a pas de LPN associé.")
            return redirect('etat_stock')
        
        emplacement_dest = form.cleaned_data['reference_emplacement']
        mode_transfert = form.cleaned_data.get('mode_transfert', 'complet')
        
        # Valider les règles de zone
        validation = self._valider_transfert_lpn(stock_source, emplacement_dest)
        if not validation['valide']:
            messages.error(self.request, validation['message'])
            return self.form_invalid(form)
        
        # Effectuer le transfert selon le mode
        if mode_transfert == 'complet':
            result = self._transferer_lpn_complet(lpn, emplacement_dest)
        elif mode_transfert == 'partiel':
            quantite_partielle = form.cleaned_data.get('quantite_partielle')
            result = self._transferer_lpn_partiel(lpn, emplacement_dest, quantite_partielle)
        else:
            messages.error(self.request, "Mode de transfert invalide.")
            return self.form_invalid(form)
        
        messages.success(
            self.request,
            f"LPN {lpn} transféré avec succès vers {emplacement_dest.reference_emplacement}. "
            f"{result['nombre_articles']} article(s) transféré(s)."
        )
        return redirect('etat_stock')
    
    def _valider_transfert_lpn(self, stock_source, emplacement_dest):
        """
        Valide un transfert LPN selon les règles SAP WM.
        """
        # 1. Vérifier que l'emplacement destination n'est pas bloqué
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return {
                'valide': False,
                'message': f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué."
            }
        
        # 2. Vérifier les règles de zone
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle SAP WM : pas de transfert direct depuis zone de transit vers zone de stockage
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'TRANSIT' and
                zone_dest.zone_type.type_code == 'STORAGE'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de transit vers zone de stockage nécessite une réception."
                }
        
        # 3. Vérifier que l'emplacement source n'est pas le même que la destination
        if stock_source.reference_emplacement_id == emplacement_dest.id:
            return {
                'valide': False,
                'message': "L'emplacement source et destination sont identiques."
            }
        
        return {'valide': True}
    
    def _transferer_lpn_complet(self, lpn, emplacement_dest):
        """
        Transfère un LPN complet vers un nouvel emplacement.
        Tous les stocks du LPN sont déplacés avec le même LPN.
        """
        from django.db import transaction
        from uuid import uuid4
        
        stocks_lpn = Stock.objects.filter(lpn=lpn, quantiter_dispo__gt=0)
        transfer_ref = str(uuid4())
        articles_transferes = []
        
        with transaction.atomic():
            for stock in stocks_lpn:
                # Vérifier si un stock existe déjà à la destination avec les mêmes caractéristiques
                dest_filters = {
                    'reference_article': stock.reference_article,
                    'reference_emplacement': emplacement_dest,
                    'n_lot': stock.n_lot,
                    'dlc': stock.dlc,
                    'lpn': lpn,  # Conserver le même LPN
                }
                
                if Stock.objects.filter(**dest_filters).exists():
                    dest = Stock.objects.get(**dest_filters)
                    dest.quantiter_dispo += stock.quantiter_dispo
                else:
                    dest = Stock.objects.create(
                        reference_article=stock.reference_article,
                        quantiter_dispo=stock.quantiter_dispo,
                        quantite_reserver=0,
                        reference_emplacement=emplacement_dest,
                        n_lot=stock.n_lot,
                        dlc=stock.dlc,
                        lpn=lpn,
                        observation=f'Transfert LPN {lpn} depuis {stock.reference_emplacement.reference_emplacement}'
                    )
                
                dest.save()
                
                # Créer le mouvement de transfert
                MouvementStock.objects.create(
                    article=dest.reference_article,
                    reference_article=dest.reference_article.reference_article if dest.reference_article else '',
                    designation_article=dest.reference_article.designation_article if dest.reference_article else '',
                    famille_article=str(dest.reference_article.famille_article) if dest.reference_article and dest.reference_article.famille_article else '',
                    type_mouvement='TRANSFERT',
                    quantite=stock.quantiter_dispo,
                    emplacement_code=str(emplacement_dest.reference_emplacement),
                    emplacement_source=str(stock.reference_emplacement.reference_emplacement),
                    reference_transfert=transfer_ref,
                    lpn=lpn,
                    user=self.request.user,
                )
                
                # Supprimer ou mettre à jour le stock source
                stock.quantiter_dispo = 0
                stock.observation = f'LPN {lpn} transféré vers {emplacement_dest.reference_emplacement}'
                stock.save()
                
                articles_transferes.append({
                    'article': dest.reference_article.reference_article,
                    'quantite': stock.quantiter_dispo
                })
        
        return {
            'nombre_articles': len(articles_transferes),
            'articles_transferes': articles_transferes,
            'reference_transfert': transfer_ref,
            'emplacement_source': stocks_lpn.first().reference_emplacement if stocks_lpn.exists() else None
        }
    
    def _transferer_lpn_partiel(self, lpn, emplacement_dest, quantite_partielle):
        """
        Transfère une partie d'un LPN (split LPN).
        Un nouveau LPN est généré pour la partie transférée.
        """
        # TODO: Implémenter selon les besoins métier
        # Cette fonctionnalité nécessite une interface pour sélectionner les articles/quantités à transférer
        pass
    
    def get_success_url(self):
        return reverse('etat_stock')
```

---

#### **1.3. Nouveau Formulaire : TransfereLpnForm**

**Création dans `etat_stock/forms.py`** :

```python
class TransfereLpnForm(forms.Form):
    """
    Formulaire pour transférer un LPN complet.
    """
    reference_emplacement = forms.ModelChoiceField(
        queryset=Emplacement.objects.none(),
        label="Emplacement destination",
        widget=forms.Select(attrs={'class': 'selectpicker', 'data-live-search': 'true'})
    )
    mode_transfert = forms.ChoiceField(
        choices=[
            ('complet', 'Transfert complet du LPN'),
            ('partiel', 'Transfert partiel (split LPN)'),
        ],
        initial='complet',
        label="Mode de transfert",
        widget=forms.RadioSelect()
    )
    quantite_partielle = forms.IntegerField(
        required=False,
        label="Quantité partielle",
        help_text="Uniquement pour le transfert partiel",
        min_value=1
    )
    
    def __init__(self, *args, **kwargs):
        stock_source = kwargs.pop('stock_source', None)
        super().__init__(*args, **kwargs)
        
        if stock_source and stock_source.reference_emplacement:
            # Exclure l'emplacement source du queryset
            self.fields['reference_emplacement'].queryset = Emplacement.objects.exclude(
                id=stock_source.reference_emplacement.id
            ).filter(statut_emplacement='ACTIVER')
    
    def clean(self):
        cleaned_data = super().clean()
        mode_transfert = cleaned_data.get('mode_transfert')
        quantite_partielle = cleaned_data.get('quantite_partielle')
        
        if mode_transfert == 'partiel' and not quantite_partielle:
            raise ValidationError("La quantité partielle est requise pour un transfert partiel.")
        
        return cleaned_data
```

---

#### **1.4. Template : transfere_lpn.html**

**Création de `templates/components/etat_stock/transfere_lpn.html`** :

```html
{% extends 'partials/base.html' %}
{% load static %}
{% load crispy_forms_tags %}

{% block content %}
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <h4 class="card-title mb-4">
                    <i class="mdi mdi-pallet me-2"></i>
                    Transfert LPN : {{ lpn }}
                </h4>
                
                <!-- Informations LPN -->
                <div class="row mb-3">
                    <div class="col-md-3">
                        <strong>LPN :</strong> <span class="badge bg-primary">{{ lpn }}</span>
                    </div>
                    <div class="col-md-3">
                        <strong>Emplacement source :</strong> {{ emplacement_source.reference_emplacement }}
                    </div>
                    <div class="col-md-3">
                        <strong>Nombre d'articles :</strong> {{ nombre_articles }}
                    </div>
                    <div class="col-md-3">
                        <strong>Quantité totale :</strong> {{ quantite_totale_lpn }}
                    </div>
                </div>
                
                <!-- Liste des stocks du LPN -->
                <div class="table-responsive">
                    <table class="table table-bordered">
                        <thead>
                            <tr>
                                <th>Article</th>
                                <th>Désignation</th>
                                <th>N° Lot</th>
                                <th>DLC</th>
                                <th>Quantité</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for stock in stocks_lpn %}
                            <tr>
                                <td>{{ stock.reference_article.reference_article }}</td>
                                <td>{{ stock.reference_article.designation_article|truncatewords:10 }}</td>
                                <td>{{ stock.n_lot|default:"-" }}</td>
                                <td>{% if stock.dlc %}{{ stock.dlc|date:"d/m/Y" }}{% else %}-{% endif %}</td>
                                <td><span class="badge bg-info">{{ stock.quantiter_dispo }}</span></td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Formulaire de transfert -->
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">Destination</h5>
                <form method="POST">
                    {% csrf_token %}
                    {{ form|crispy }}
                    <button type="submit" class="btn btn-primary">
                        <i class="mdi mdi-check me-2"></i>
                        Confirmer le transfert
                    </button>
                    <a href="{% url 'etat_stock' %}" class="btn btn-secondary">
                        <i class="mdi mdi-close me-2"></i>
                        Annuler
                    </a>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock content %}
```

---

### **Phase 2 : Améliorations Fonctionnelles**

#### **2.1. Validation des Règles de Zone**

**Implémentation d'un validateur** dans `master/validators.py` :

```python
class TransfertValidator:
    """
    Validateur pour les transferts selon les règles SAP WM.
    """
    
    @staticmethod
    def valider_transfert_lpn(stock_source, emplacement_dest):
        """
        Valide un transfert LPN selon les règles SAP WM.
        
        Retourne: {'valide': bool, 'message': str}
        """
        # 1. Vérifier que l'emplacement destination n'est pas bloqué
        if emplacement_dest.statut_emplacement == 'BLOQUER':
            return {
                'valide': False,
                'message': f"L'emplacement {emplacement_dest.reference_emplacement} est bloqué."
            }
        
        # 2. Vérifier les règles de zone
        zone_source = stock_source.reference_emplacement.zone if stock_source.reference_emplacement else None
        zone_dest = emplacement_dest.zone if emplacement_dest else None
        
        if zone_source and zone_dest:
            # Règle SAP WM : pas de transfert direct depuis zone de transit vers zone de stockage
            if (hasattr(zone_source, 'zone_type') and hasattr(zone_dest, 'zone_type') and
                zone_source.zone_type.type_code == 'TRANSIT' and
                zone_dest.zone_type.type_code == 'STORAGE'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de transit vers zone de stockage nécessite une réception."
                }
            
            # Règle : pas de transfert depuis zone de stockage vers zone de réception
            if (zone_source.zone_type.type_code == 'STORAGE' and
                zone_dest.zone_type.type_code == 'RECEPTION'):
                return {
                    'valide': False,
                    'message': "Transfert impossible : zone de stockage vers zone de réception non autorisé."
                }
        
        # 3. Vérifier que l'emplacement source n'est pas le même que la destination
        if stock_source.reference_emplacement_id == emplacement_dest.id:
            return {
                'valide': False,
                'message': "L'emplacement source et destination sont identiques."
            }
        
        return {'valide': True}
```

---

#### **2.2. Vérification de la Capacité de l'Emplacement**

**Ajout d'une méthode dans le modèle `Emplacement`** :

```python
# Dans master/models.py - Classe Emplacement
def verifier_capacite(self, quantite_ajout):
    """
    Vérifie si l'emplacement peut accepter la quantité supplémentaire.
    
    Retourne: (valide: bool, message: str)
    """
    # Récupérer la capacité maximale de l'emplacement (si définie)
    capacite_max = getattr(self, 'capacite_max', None)
    if not capacite_max:
        return True, "Capacité non limitée"
    
    # Calculer la quantité actuelle sur l'emplacement
    quantite_actuelle = Stock.objects.filter(
        reference_emplacement=self,
        quantiter_dispo__gt=0
    ).aggregate(total=Sum('quantiter_dispo'))['total'] or 0
    
    if quantite_actuelle + quantite_ajout > capacite_max:
        return False, f"Capacité maximale ({capacite_max}) dépassée. Quantité actuelle : {quantite_actuelle}"
    
    return True, "Capacité disponible"
```

---

#### **2.3. Gestion des Transferts Partiels de LPN (Split LPN)**

**Fonctionnalité avancée** pour diviser un LPN lors d'un transfert partiel :

```python
def _transferer_lpn_partiel(self, lpn, emplacement_dest, articles_selectionnes):
    """
    Transfère une partie d'un LPN (split LPN).
    Un nouveau LPN est généré pour la partie transférée.
    
    Args:
        lpn: LPN source
        emplacement_dest: Emplacement destination
        articles_selectionnes: Liste de dict {'stock_id': int, 'quantite': int}
    """
    from master.utils_lpn import generate_unique_lpn_metier
    
    nouveau_lpn = generate_unique_lpn_metier(type_operation="TRANSFERT")
    transfer_ref = str(uuid4())
    
    with transaction.atomic():
        for item in articles_selectionnes:
            stock_source = Stock.objects.get(id=item['stock_id'])
            quantite = item['quantite']
            
            # Vérifier la quantité disponible
            if quantite > stock_source.quantiter_dispo:
                raise ValidationError(f"Quantité demandée ({quantite}) supérieure au disponible ({stock_source.quantiter_dispo})")
            
            # Créer le stock destination avec le nouveau LPN
            dest_filters = {
                'reference_article': stock_source.reference_article,
                'reference_emplacement': emplacement_dest,
                'n_lot': stock_source.n_lot,
                'dlc': stock_source.dlc,
                'lpn': nouveau_lpn,
            }
            
            if Stock.objects.filter(**dest_filters).exists():
                dest = Stock.objects.get(**dest_filters)
                dest.quantiter_dispo += quantite
            else:
                dest = Stock.objects.create(
                    reference_article=stock_source.reference_article,
                    quantiter_dispo=quantite,
                    quantite_reserver=0,
                    reference_emplacement=emplacement_dest,
                    n_lot=stock_source.n_lot,
                    dlc=stock_source.dlc,
                    lpn=nouveau_lpn,
                    observation=f'Split LPN depuis {lpn}'
                )
            
            dest.save()
            
            # Diminuer le stock source
            stock_source.quantiter_dispo -= quantite
            stock_source.save()
            
            # Créer le mouvement
            MouvementStock.objects.create(
                article=dest.reference_article,
                type_mouvement='TRANSFERT',
                quantite=quantite,
                emplacement_code=str(emplacement_dest.reference_emplacement),
                emplacement_source=str(stock_source.reference_emplacement.reference_emplacement),
                reference_transfert=transfer_ref,
                lpn=nouveau_lpn,
                user=self.request.user,
            )
    
    return {
        'nouveau_lpn': nouveau_lpn,
        'lpn_source': lpn,
        'reference_transfert': transfer_ref
    }
```

---

### **Phase 3 : Améliorations UX/UI**

#### **3.1. Prévisualisation du Transfert**

**Ajout d'une modale de confirmation** avant le transfert :

```html
<!-- Modal de confirmation -->
<div class="modal fade" id="confirmTransferModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Confirmer le transfert</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <p>Vous êtes sur le point de transférer le LPN <strong>{{ lpn }}</strong> vers <strong id="dest-emp"></strong>.</p>
                <p><strong>{{ nombre_articles }}</strong> article(s) seront transférés.</p>
                <p class="text-warning"><i class="mdi mdi-alert me-2"></i>Cette action est irréversible.</p>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Annuler</button>
                <button type="button" class="btn btn-primary" id="confirmTransferBtn">Confirmer</button>
            </div>
        </div>
    </div>
</div>
```

---

#### **3.2. Indicateurs Visuels**

**Ajout de badges et couleurs** pour indiquer le type de transfert possible :

- 🟢 **Vert** : Transfert LPN disponible
- 🔵 **Bleu** : Transfert article disponible
- 🟡 **Jaune** : Transfert partiel possible
- 🔴 **Rouge** : Transfert bloqué (zone, capacité, etc.)

---

## 📊 Cas d'Usage selon SAP WM

### **Cas 1 : Transfert LPN Complet**

**Scénario** : Un LPN complet doit être déplacé d'un emplacement à un autre.

**Flux** :
1. Utilisateur clique sur l'icône "Transfert LPN" dans la colonne "Transfer"
2. Page affiche tous les stocks du LPN avec leurs quantités
3. Utilisateur sélectionne l'emplacement destination
4. Système valide les règles de zone et capacité
5. Tous les stocks du LPN sont transférés avec le même LPN
6. Mouvement TRANSFERT enregistré pour chaque article

**Équivalent SAP WM** : `LT01` - Transfert interne complet LQUA

---

### **Cas 2 : Transfert Partiel avec Split LPN**

**Scénario** : Une partie d'un LPN doit être transférée, générant un nouveau LPN.

**Flux** :
1. Utilisateur sélectionne "Transfert partiel" dans le formulaire
2. Interface permet de sélectionner les articles et quantités à transférer
3. Système génère un nouveau LPN avec préfixe "TRAN"
4. Stock source est diminué, stock destination créé avec nouveau LPN
5. Mouvement TRANSFERT enregistré avec le nouveau LPN

**Équivalent SAP WM** : Split LPN lors d'un transfert partiel

---

### **Cas 3 : Validation des Règles de Zone**

**Scénario** : Tentative de transfert depuis une zone de transit vers une zone de stockage.

**Flux** :
1. Utilisateur tente le transfert
2. Système détecte l'incompatibilité de zone
3. Message d'erreur affiché : "Transfert impossible : zone de transit vers zone de stockage nécessite une réception"
4. Transfert bloqué

**Équivalent SAP WM** : Validation des règles de zone WM

---

## 🔧 Plan d'Implémentation

### **Sprint 1 : Interface et Vue de Base (Priorité Haute)**

- [ ] Modifier la colonne "Transfer" pour afficher deux boutons distincts
- [ ] Créer la vue `TransfereLpn`
- [ ] Créer le formulaire `TransfereLpnForm`
- [ ] Créer le template `transfere_lpn.html`
- [ ] Ajouter l'URL `/stock/<pk>/transfere-lpn/`

**Durée estimée** : 2-3 jours

---

### **Sprint 2 : Validation et Règles Métier (Priorité Haute)**

- [ ] Implémenter `TransfertValidator` pour validation des règles de zone
- [ ] Ajouter la vérification de capacité d'emplacement
- [ ] Gérer les erreurs et messages utilisateur
- [ ] Tests unitaires pour les validations

**Durée estimée** : 2-3 jours

---

### **Sprint 3 : Transfert Partiel LPN (Priorité Moyenne)**

- [ ] Interface pour sélectionner articles/quantités lors d'un split LPN
- [ ] Implémenter `_transferer_lpn_partiel`
- [ ] Génération automatique de nouveau LPN avec préfixe "TRAN"
- [ ] Tests de régression

**Durée estimée** : 3-4 jours

---

### **Sprint 4 : Améliorations UX (Priorité Basse)**

- [ ] Modal de confirmation avant transfert
- [ ] Indicateurs visuels (badges, couleurs)
- [ ] Prévisualisation des stocks à transférer
- [ ] Historique des transferts LPN

**Durée estimée** : 2 jours

---

## ✅ Checklist de Validation

### **Fonctionnalités**
- [ ] Transfert LPN complet fonctionnel
- [ ] Transfert partiel LPN (split) fonctionnel
- [ ] Validation des règles de zone implémentée
- [ ] Vérification de capacité d'emplacement implémentée
- [ ] Messages d'erreur clairs et informatifs
- [ ] Historique des transferts enregistré correctement

### **Interface**
- [ ] Deux boutons distincts dans la colonne "Transfer"
- [ ] Page de transfert LPN intuitive
- [ ] Prévisualisation des stocks du LPN
- [ ] Modal de confirmation avant transfert
- [ ] Indicateurs visuels pour les types de transfert

### **Tests**
- [ ] Tests unitaires pour `TransfereLpn`
- [ ] Tests unitaires pour `TransfertValidator`
- [ ] Tests d'intégration pour les transferts LPN
- [ ] Tests de validation des règles de zone
- [ ] Tests de régression pour les transferts article existants

---

## 📝 Notes Techniques

### **Modifications de Fichiers**

**Fichiers à créer** :
- `etat_stock/views.py` - Ajouter `TransfereLpn`
- `etat_stock/forms.py` - Ajouter `TransfereLpnForm`
- `templates/components/etat_stock/transfere_lpn.html` - Nouveau template
- `master/validators.py` - Ajouter `TransfertValidator` (si n'existe pas)

**Fichiers à modifier** :
- `templates/components/etat_stock/etat-stock-index.html` - Modifier columnDefs pour colonne Transfer
- `etat_stock/urls.py` - Ajouter route `/stock/<pk>/transfere-lpn/`
- `master/models.py` - Ajouter méthode `verifier_capacite` à `Emplacement` (optionnel)

---

## 🎯 Bénéfices Attendus

1. **Alignement SAP WM** : Respect des bonnes pratiques SAP WM/EWM pour les transferts
2. **Efficacité** : Transfert rapide d'unités logistiques complètes
3. **Traçabilité** : Meilleure traçabilité des LPN lors des transferts
4. **Sécurité** : Validation stricte des règles métier (zone, capacité)
5. **UX** : Interface intuitive avec distinction claire entre transfert article et LPN

---

**Document créé le** : Décembre 2025  
**Version** : 1.0  
**Auteur** : Consultant SAP WM/EWM

