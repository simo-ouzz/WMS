# Analyse ciblée – Transfert Article (Interface Web)

**Objet** : Règles et implémentation proposées pour le transfert d’articles côté web, alignées SAP WM.  
**Portée** : uniquement l’interface web `etat_stock` (FormView `TransfereArticle`, template `transfere_article.html`, formulaire `TrasfereArticleForm`, utilitaire LPN).

---

## 1) Cas fonctionnels à couvrir (5 cas SAP WM)

| Cas | Stock source | Action | LPN destination | Équivalent SAP |
| --- | ------------ | ------ | --------------- | -------------- |
| CAS 1 | Avec LPN | Transférer le LPN complet | Même LPN | Transfert interne complet LQUA |
| CAS 2 | Avec LPN | Transfert partiel | Nouveau LPN généré | Split LPN |
| CAS 3 | Avec LPN | Transfert partiel | Sans LPN (vrac) | Transfert vers stock bulk |
| CAS 4 | Sans LPN | Transfert | Sans LPN (vrac) | Transfert bulk |
| CAS 5 | Sans LPN | Transfert | Nouveau LPN généré | Création LPN lors transfert |

Règle : le LPN source reste attaché au stock source sauf en CAS 1 (transfert complet).

---

## 2) Formulaire web (`etat_stock/forms.py`)

- Ajouter `mode_transfert` (choice) et `generer_nouveau_lpn` (bool).
- Adapter les choix selon présence de `stock.lpn`.
- Validations :
  - `lpn_complet` : vérifier LPN existant + dispo.
  - Partiels : quantité >0 et ≤ disponible.
  - Si mode partiel “avec LPN” ⇒ forcer génération d’un nouveau LPN.
- Exclure l’emplacement source du select.

---

## 3) Vue `TransfereArticle` (`etat_stock/views.py`)

### Contexte
- Exposer `has_lpn`, `lpn`, `stocks_lpn`, `quantite_totale_lpn`, derniers mouvements (TRANSFERT) filtrés par article ou LPN.

### Routage par mode
- `mode_transfert` oriente vers 4 helpers :
  - `_transferer_lpn_complet` (CAS 1)
  - `_transferer_quantite_avec_lpn` (CAS 2)
  - `_transferer_quantite_sans_lpn` (CAS 3)
  - `_transferer_quantite_simple` (CAS 4/5 selon `generer_nouveau_lpn`)

### Points clés par helper
- Création/màj stock destination avec filtres `(article, emplacement, n_lot, dlc, lpn?)`.
- Décrémenter source; observation OUT/IN.
- Mouvement unique `MouvementStock` type `TRANSFERT` :
  - `emplacement_code` = destination
  - `emplacement_source` = source
  - `reference_transfert` = UUID
  - `lpn` = LPN conservé / nouveau / None selon cas
- CAS 2 et CAS 5 : utiliser un générateur LPN.

---

## 4) Utilitaire LPN (`master/utils.py`)

`generate_unique_lpn()`  
Format recommandé : `LPN-YYYYMMDD-NNNNN`, vérifier unicité sur `Stock` et `MouvementStock`.

---

## 5) Template `templates/components/etat_stock/transfere_article.html`

- Afficher bannière LPN si présent + table des lignes du LPN (quantités, lot, DLC).
- Radios “mode de transfert” ajustées au contexte (avec/sans LPN).
- Champs dynamiques :
  - `quantiter_dispo` désactivé en mode LPN complet.
  - `generer_nouveau_lpn` coché/activé uniquement quand pertinent.
- Bouton soumettre “Valider le transfert”.

---

## 6) Règles UX/Contrôles

- Interdire sélection de l’emplacement source.
- Avertir l’utilisateur sur l’impact LPN (conserver / créer / aucun LPN).
- Journaliser les transferts (logger structuré si disponible).

---

## 7) Étapes d’implémentation (ordre)

1) Formulaire : ajouter champs + validations conditionnelles.  
2) Vue : implémenter helpers des 4 modes + routage.  
3) Utilitaire : `generate_unique_lpn`.  
4) Template : radios mode, états des champs, affichage LPN/stocks LPN.  
5) Tests manuels : cas 1 à 5, contrôle mouvements et stocks (LPN, quantités, observations).

---

## 8) Points de contrôle SAP WM

- CAS 1/2/5 : LPN en destination (même ou nouveau) ⇒ traçabilité LQUA-LENUM respectée.
- CAS 3/4 : destination sans LPN ⇒ stock bulk cohérent.
- Split LPN (CAS 2) : nouveau LPN obligatoire pour la partie transférée.

---

