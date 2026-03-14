# 🎯 Recommandations d'Implémentation - Améliorations UI/UX Transfert Mobile

**Expert SAP WM & UI/UX**  
**Date** : 2025-12-12  
**Priorité** : 🔴 Haute

---

## 📋 RÉSUMÉ EXÉCUTIF

Ce document présente les **modifications prioritaires** à apporter aux templates `mouvement.html` et `etat-stock-index.html` pour améliorer la visibilité et la gestion des transferts mobiles, conformément aux standards SAP WM et aux bonnes pratiques UI/UX.

---

## 🔴 PRIORITÉ 1 : MODIFICATIONS BACKEND (OBLIGATOIRE)

### 1.1 Vue MouvementList - Ajout des Champs Transfert Mobile

**Fichier** : `mouvement/views.py`

**Modification** :
```python
class MouvementList(ServerSideDatatableView):
    queryset = MouvementStock.objects.all().order_by('-date')
    columns = [
        'id',
        'reference_article',
        'designation_article',
        'famille_article',
        'article__cod_bar1',
        'article__famille_article__compte__name_compte',
        'quantite',
        'categorie_mouvement',
        'type_mouvement',
        'n_lot',
        'dlc',
        'emplacement_code',
        'emplacement_source',
        'lpn',
        'reference_reception__reference_reception',
        'reference_commande__n_commande',
        'reference_reception__statut_reception',
        'reference_commande__statut_commande',
        'date',
        'user__username',
        # ✅ NOUVEAUX CHAMPS POUR TRANSFERT MOBILE
        'transfert_mobile__id',  # Colonne 20
        'transfert_mobile__statut_transfert',  # Colonne 21
        'transfert_mobile__is_lpn_transfert',  # Colonne 22
        'transfert_mobile__date_debut_transfert',  # Colonne 23
        'transfert_mobile__user__username',  # Colonne 24
    ]
```

### 1.2 Vue Stock_list - Ajout de la Quantité Réservée Transfert

**Fichier** : `etat_stock/views.py`

**Modification** :
```python
class Stock_list(ServerSideDatatableView):
    queryset = Stock.objects.filter(
        ~Q(quantiter_dispo=0) | ~Q(quantite_reserver=0)
    ).annotate(
        total=F('quantiter_dispo') + F('quantite_reserver'),
        transfer=F('id'),
        pool_statut=Subquery(
            LpnPool.objects.filter(code=OuterRef('lpn')).values('statut')[:1]
        ),
        lpn_statut=Case(
            When(lpn__isnull=True, then=Value('SANS_LPN')),
            When(pool_statut__isnull=True, then=Value('GENERE_WEB')),
            default=F('pool_statut'),
            output_field=CharField()
        )
    )
    columns = [
        'reference_article__reference_article',
        'reference_article__designation_article',
        'n_lot',
        'dlc',
        'reference_article__cod_bar1',
        'reference_article__famille_article__nom_famille',
        'reference_article__famille_article__compte__name_compte',
        'quantiter_dispo',
        'quantite_reserver',
        'reference_emplacement__reference_emplacement',
        'reference_emplacement__statut_emplacement',
        'lpn',
        'lpn_statut',
        'total',
        'transfer',
        'transfer',
        # ✅ NOUVEAU CHAMP POUR TRANSFERT MOBILE
        # Calculer la quantité réservée pour transfert mobile
        # Via une annotation ou une sous-requête
    ]
```

**Note** : Il faudra ajouter une annotation pour calculer `quantite_reserver_transfert` :
```python
quantite_reserver_transfert=Coalesce(
    Subquery(
        TransfertMobile.objects.filter(
            ancien_stock_id=OuterRef('id'),
            statut_transfert='En cours'
        ).aggregate(
            total=Sum('quantite_transferer')
        )['total'],
        output_field=IntegerField()
    ),
    Value(0),
    output_field=IntegerField()
)
```

---

## 🟡 PRIORITÉ 2 : MODIFICATIONS FRONTEND - MOUVEMENTS

### 2.1 Ajout de Colonne "Transfert Mobile" dans le Header

**Fichier** : `templates/components/mouvement/mouvement.html`

**Ligne 32** - Ajouter après `<th>ID</th>` :
```html
<th>Transfert Mobile</th>
```

### 2.2 Ajout de la Colonne dans la Configuration DataTable

**Ligne 109** - Ajouter après `{name: "ID", data: 0}` :
```javascript
{name: "Transfert Mobile", data: 20},  // Nouvelle colonne
```

**Ajuster les indices suivants** :
- Référence Article : `data: 1` → `data: 1` (inchangé)
- Désignation : `data: 2` → `data: 2` (inchangé)
- ... (tous les autres indices restent identiques car on ajoute au début)

### 2.3 Ajout du Render pour la Colonne Transfert Mobile

**Dans `columnDefs`** - Ajouter après le render de l'ID (ligne 138) :
```javascript
{
    targets: 1,  // Nouvelle colonne Transfert Mobile
    render: function (data, type, row) {
        if (type !== 'display') return data || '';
        
        // row[20] = transfert_mobile__id
        // row[8] = type_mouvement
        // row[21] = transfert_mobile__statut_transfert
        // row[22] = transfert_mobile__is_lpn_transfert
        
        if (!data || row[8] !== 'TRANSFERT') return '-';
        
        var transfertId = data;
        var statutTransfert = row[21] || 'N/A';
        var isLpn = row[22] || false;
        
        var badgeClass = 'bg-warning';
        var badgeText = 'Mobile';
        var icon = 'mdi-cellphone';
        
        if (statutTransfert === 'Transferer') {
            badgeClass = 'bg-success';
            badgeText = 'Finalisé';
        } else if (statutTransfert === 'Annuler') {
            badgeClass = 'bg-danger';
            badgeText = 'Annulé';
        } else if (statutTransfert === 'En cours') {
            badgeClass = 'bg-warning';
            badgeText = 'En cours';
        }
        
        var typeBadge = isLpn ? 
            '<span class="badge bg-info ms-1">LPN</span>' : 
            '<span class="badge bg-primary ms-1">Article</span>';
        
        return '<span class="badge ' + badgeClass + '" title="Transfert Mobile ID: ' + transfertId + '">' +
               '<i class="mdi ' + icon + '"></i> ' + badgeText + '</span>' + typeBadge;
    }
}
```

### 2.4 Amélioration de la Colonne Type Mouvement

**Ligne 183** - Modifier le render existant :
```javascript
{
    targets: 8,  // Type Mouvement
    render: function (data, type, row) {
        var isMobile = row[20] !== null && row[20] !== undefined; // transfert_mobile__id
        var mobileIcon = isMobile ? '<i class="mdi mdi-cellphone me-1"></i>' : '';
        
        if (data === 'ENTREE') {
            return '<span class="badge bg-success">' + mobileIcon + 'Entrée</span>';
        } else if (data === 'SORTIE') {
            return '<span class="badge bg-danger">' + mobileIcon + 'Sortie</span>';
        } else if (data === 'TRANSFERT') {
            var badgeClass = isMobile ? 'bg-info' : 'bg-secondary';
            var mobileBadge = isMobile ? '<span class="badge bg-warning ms-1">Mobile</span>' : '';
            return '<span class="badge ' + badgeClass + '">' + mobileIcon + 'Transfert</span>' + mobileBadge;
        }
        return data || '-';
    }
}
```

### 2.5 Ajout d'une Colonne Actions (Optionnel mais Recommandé)

**Dans le header (ligne 49)** - Ajouter :
```html
<th>Actions</th>
```

**Dans columns (après Opérateur)** :
```javascript
{name: "Actions", data: null, orderable: false, searchable: false},
```

**Dans columnDefs** :
```javascript
{
    targets: 19,  // Colonne Actions
    render: function (data, type, row) {
        if (type !== 'display') return '';
        
        var transfertMobileId = row[20];
        var statut = row[21];
        
        if (!transfertMobileId || row[8] !== 'TRANSFERT') return '-';
        
        var actions = '<a href="/mobile/transfert/detail/' + transfertMobileId + '/" ' +
                     'class="btn btn-sm btn-info me-1" title="Voir détails">' +
                     '<i class="mdi mdi-eye"></i></a>';
        
        if (statut === 'En cours') {
            actions += '<button class="btn btn-sm btn-danger" ' +
                      'onclick="annulerTransfertMobile(' + transfertMobileId + ')" ' +
                      'title="Annuler le transfert">' +
                      '<i class="mdi mdi-close"></i></button>';
        }
        
        return actions;
    }
}
```

**Ajouter la fonction JavaScript** :
```javascript
function annulerTransfertMobile(transfertId) {
    if (confirm('Êtes-vous sûr de vouloir annuler ce transfert ?')) {
        // Appel AJAX pour annuler
        $.ajax({
            url: '/mobile/transfert/annuler-mobile/' + transfertId + '/',
            method: 'POST',
            headers: {
                'X-CSRFToken': $('[name=csrfmiddlewaretoken]').val()
            },
            success: function(response) {
                alert('Transfert annulé avec succès');
                location.reload();
            },
            error: function() {
                alert('Erreur lors de l\'annulation');
            }
        });
    }
}
```

---

## 🟡 PRIORITÉ 2 : MODIFICATIONS FRONTEND - ÉTAT DE STOCK

### 2.1 Ajout de Colonne "Qte réservée Transfert" dans le Header

**Fichier** : `templates/components/etat_stock/etat-stock-index.html`

**Ligne 35** - Ajouter après `<th>Qte reserver</th>` :
```html
<th>Qte réservée Transfert</th>
```

### 2.2 Ajout de la Colonne dans la Configuration DataTable

**Ligne 109** - Ajouter après `{name: "Qte reserver", data: 8}` :
```javascript
{name: "Qte réservée Transfert", data: 16},  // Nouvelle colonne
```

**Ajuster l'index de Total** :
- Total : `data: 13` → `data: 14` (décalage de +1)

### 2.3 Ajout du Render pour la Colonne Qte Réservée Transfert

**Dans `columnDefs`** - Ajouter après le render de Qte reserver :
```javascript
{
    targets: 8,  // Nouvelle colonne Qte réservée Transfert
    render: function (data, type, row) {
        if (type !== 'display') return data || 0;
        
        var qteReserveeTransfert = data || 0;
        
        if (qteReserveeTransfert > 0) {
            return '<span class="badge bg-warning" title="Quantité réservée pour transfert mobile en cours">' +
                   '<i class="mdi mdi-cellphone"></i> ' + qteReserveeTransfert + '</span>';
        }
        
        return '<span class="text-muted">-</span>';
    }
}
```

### 2.4 Amélioration de la Colonne "Qte dispo"

**Ligne 108** - Modifier le render existant :
```javascript
{
    targets: 7,  // Qte dispo
    render: function (data, type, row) {
        if (type !== 'display') return data;
        
        var qteDispo = data || 0;
        var qteReserveeTransfert = row[16] || 0; // quantite_reserver_transfert
        
        var display = '<span class="badge bg-success">' + qteDispo + '</span>';
        
        if (qteReserveeTransfert > 0) {
            display += '<br><small class="text-warning">' +
                      '<i class="mdi mdi-cellphone"></i> ' + qteReserveeTransfert + ' en transfert</small>';
        }
        
        return display;
    }
}
```

### 2.5 Amélioration de la Colonne "Transfer"

**Ligne 198** - Modifier le render existant :
```javascript
{
    targets: 14,  // Colonne Transfer
    render: function (data, type, row) {
        if (type !== 'display') return data;
        
        var transferId = data;
        var urlTransferArticle = "/stock/" + transferId + "/transfere";
        var urlTransferLpn = "/stock/" + transferId + "/transfere-lpn";
        var lpnValue = row[11];
        var qteReserveeTransfert = row[16] || 0;
        
        var buttons = '';
        
        // Badge d'alerte si transfert en cours
        if (qteReserveeTransfert > 0) {
            buttons += '<span class="badge bg-warning me-1" title="Transfert mobile en cours">' +
                      '<i class="mdi mdi-cellphone"></i></span>';
        }
        
        // Bouton Transfert Article
        buttons += '<a href="' + urlTransferArticle + '" class="me-2 text-primary" ' +
                  'data-toggle="tooltip" title="Transférer par article" data-bs-toggle="tooltip">' +
                  '<i class="mdi mdi-package-variant font-size-18"></i></a>';
        
        // Bouton Transfert LPN
        var hasLpn = lpnValue && String(lpnValue).trim() !== '' && 
                    String(lpnValue).toLowerCase() !== 'null';
        if (hasLpn) {
            buttons += '<a href="' + urlTransferLpn + '" class="me-2 text-success" ' +
                      'data-toggle="tooltip" title="Transférer le LPN complet" data-bs-toggle="tooltip">' +
                      '<i class="mdi mdi-transfer-right font-size-18"></i></a>';
        }
        
        return buttons;
    }
}
```

### 2.6 Amélioration de la Colonne "Action"

**Ligne 225** - Modifier le render existant :
```javascript
{
    targets: 15,  // Colonne Action
    render: function (data, type, row) {
        var transferId = row[14]; // ID du stock
        var emplacementCode = row[9];
        var articleRef = row[0];
        var lpnValue = row[11];
        var qteReserveeTransfert = row[16] || 0;
        
        var buttons = '';
        
        // Afficher les transferts en cours si existants
        if (qteReserveeTransfert > 0) {
            buttons += '<a href="/mobile/transfert/liste/?stock_id=' + transferId + '" ' +
                      'class="btn btn-sm btn-warning me-1" ' +
                      'title="Voir les transferts en cours pour ce stock">' +
                      '<i class="mdi mdi-cellphone"></i> ' + qteReserveeTransfert + '</a>';
        }
        
        // Bouton Générer LPN
        if (!lpnValue) {
            var urlLpn = "/stock/generer_lpn/?emplacement_code=" + encodeURIComponent(emplacementCode) + 
                        "&article_ref=" + encodeURIComponent(articleRef);
            buttons += '<a href="' + urlLpn + '" class="btn btn-sm btn-info me-1" ' +
                      'title="Générer LPN pour cet emplacement">' +
                      '<i class="mdi mdi-qrcode-plus"></i></a>';
        }
        
        return buttons || '-';
    }
}
```

---

## 🟢 PRIORITÉ 3 : AMÉLIORATIONS OPTIONNELLES

### 3.1 Filtre "Transfert Mobile" dans Mouvements

Ajouter dans `initComplete` du DataTable :
```javascript
initComplete: function() {
    var api = this.api();
    
    $('<div class="d-inline-block me-2 mb-2">' +
      '<label class="me-2">Transfert:</label>' +
      '<select class="form-select form-select-sm d-inline-block" style="width: auto;" id="filter-transfert-type">' +
      '<option value="">Tous</option>' +
      '<option value="mobile">Mobile uniquement</option>' +
      '<option value="web">Web uniquement</option>' +
      '</select>' +
      '</div>').appendTo('#datatable-buttons5_wrapper .row:first-child');
    
    $('#filter-transfert-type').on('change', function() {
        var val = $(this).val();
        // Filtrer sur la colonne Transfert Mobile (colonne 1)
        api.column(1).search(val === 'mobile' ? '^\\d+$' : (val === 'web' ? '^$' : ''), true, false).draw();
    });
}
```

### 3.2 Filtre "Avec Transfert en Cours" dans État de Stock

Ajouter dans `initComplete` :
```javascript
initComplete: function() {
    var api = this.api();
    
    $('<div class="d-inline-block me-2 mb-2">' +
      '<label class="form-check-label">' +
      '<input type="checkbox" class="form-check-input" id="filter-with-transfert"> ' +
      'Avec transfert en cours' +
      '</label>' +
      '</div>').appendTo('#datatable-buttons5_wrapper .row:first-child');
    
    $('#filter-with-transfert').on('change', function() {
        var checked = $(this).is(':checked');
        // Filtrer sur la colonne Qte réservée Transfert (colonne 8)
        api.column(8).search(checked ? '^[1-9]\\d*$' : '', true, false).draw();
    });
}
```

---

## 📝 CHECKLIST D'IMPLÉMENTATION

### Backend
- [ ] Modifier `mouvement/views.py` - Ajouter colonnes transfert_mobile
- [ ] Modifier `etat_stock/views.py` - Ajouter annotation quantite_reserver_transfert
- [ ] Tester les requêtes SQL générées
- [ ] Vérifier les performances (index si nécessaire)

### Frontend - Mouvements
- [ ] Ajouter colonne "Transfert Mobile" dans le header
- [ ] Ajouter colonne dans la configuration DataTable
- [ ] Ajouter render pour la colonne Transfert Mobile
- [ ] Modifier render Type Mouvement
- [ ] (Optionnel) Ajouter colonne Actions
- [ ] (Optionnel) Ajouter filtre Mobile/Web

### Frontend - État de Stock
- [ ] Ajouter colonne "Qte réservée Transfert" dans le header
- [ ] Ajouter colonne dans la configuration DataTable
- [ ] Ajouter render pour la colonne Qte réservée Transfert
- [ ] Modifier render Qte dispo
- [ ] Modifier render Transfer
- [ ] Modifier render Action
- [ ] (Optionnel) Ajouter filtre "Avec transfert en cours"

### Tests
- [ ] Tester l'affichage avec transferts mobiles existants
- [ ] Tester l'affichage sans transferts mobiles
- [ ] Tester les filtres
- [ ] Tester la responsivité mobile
- [ ] Vérifier les performances avec beaucoup de données

---

## 🎯 BÉNÉFICES ATTENDUS

1. **Visibilité Immédiate** : Les opérateurs voient instantanément les transferts mobiles en cours
2. **Prévention des Conflits** : Affichage clair des quantités réservées
3. **Traçabilité Complète** : Lien direct entre mouvements et transferts mobiles
4. **Efficacité Opérationnelle** : Actions rapides (annulation, consultation)
5. **Conformité SAP WM** : Respect des standards de traçabilité

---

**Document généré le** : 2025-12-12  
**Version** : 1.0  
**Auteur** : Expert SAP WM & UI/UX

