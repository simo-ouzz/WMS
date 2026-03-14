from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import FormView, View
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from datetime import datetime, timedelta
from django.db import transaction
from django.db.models import Q, Count
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from master.forms import GenererLpnPreimpressionForm
from master.models import LpnPool, LpnAudit, Parametrage, Stock, MouvementStock, LpnLotImpression
from master.utils_lpn import generate_batch_lpn_pool
from master.services.impression_lpn import ServiceImpressionLPN
from django_serverside_datatable.views import ServerSideDatatableView
import csv
import json

class GenererLpnPreimpressionView(LoginRequiredMixin, FormView):
    """Vue dédiée pour générer des LPN pré-impression avec interface riche"""
    template_name = 'components/master/generer_lpn_preimpression.html'
    form_class = GenererLpnPreimpressionForm
    
    def post(self, request, *args, **kwargs):
        """Override post pour mieux gérer les erreurs"""
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        else:
            # Afficher les erreurs de validation
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Erreur {field}: {error}")
            return self.form_invalid(form)
    
    def form_invalid(self, form):
        """Affiche les erreurs de validation"""
        messages.error(self.request, "Veuillez corriger les erreurs dans le formulaire.")
        return super().form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Génération LPN Pré-impression'
        context['pageview'] = 'LPN Pré-impression'
        
        # KPIs - LPN dans le pool (pré-imprimés)
        total_lpn_pool = LpnPool.objects.count()
        disponible = LpnPool.objects.filter(statut='DISPONIBLE').count()
        affecte = LpnPool.objects.filter(statut='AFFECTE').count()
        consomme = LpnPool.objects.filter(statut='CONSUME').count()
        expire = LpnPool.objects.filter(statut='EXPIRE').count()
        reserve = LpnPool.objects.filter(statut='RESERVE').count()
        
        # KPIs - LPN dans le système (Stock + MouvementStock)
        # LPN uniques dans Stock (non null et non vide)
        lpn_stock = Stock.objects.exclude(lpn__isnull=True).exclude(lpn='').values_list('lpn', flat=True).distinct()
        total_lpn_stock = lpn_stock.count()
        
        # LPN uniques dans MouvementStock (non null et non vide)
        lpn_mouvement = MouvementStock.objects.exclude(lpn__isnull=True).exclude(lpn='').values_list('lpn', flat=True).distinct()
        total_lpn_mouvement = lpn_mouvement.count()
        
        # LPN uniques dans LpnPool
        lpn_pool_codes = LpnPool.objects.values_list('code', flat=True).distinct()
        total_lpn_pool_unique = lpn_pool_codes.count()
        
        # Total LPN uniques dans tout le système (union des 3 sources)
        all_lpn = set()
        all_lpn.update(lpn_stock)
        all_lpn.update(lpn_mouvement)
        all_lpn.update(lpn_pool_codes)
        total_lpn_systeme = len(all_lpn)
        
        # LPN générés à la volée (dans Stock ou MouvementStock mais pas dans le pool)
        lpn_genere_vol = set()
        lpn_genere_vol.update(lpn_stock)
        lpn_genere_vol.update(lpn_mouvement)
        lpn_genere_vol = lpn_genere_vol - set(lpn_pool_codes)
        total_lpn_genere_vol = len(lpn_genere_vol)
        
        # Taux d'utilisation (LPN consommés dans le pool / total pool)
        taux_utilisation_pool = (consomme * 100 / total_lpn_pool) if total_lpn_pool > 0 else 0
        
        # Taux d'utilisation global (LPN utilisés dans Stock / total système)
        taux_utilisation_global = (total_lpn_stock * 100 / total_lpn_systeme) if total_lpn_systeme > 0 else 0
        
        context.update({
            # Pool LPN
            'total_lpn_pool': total_lpn_pool,
            'disponible': disponible,
            'affecte': affecte,
            'consomme': consomme,
            'expire': expire,
            'reserve': reserve,
            'taux_utilisation_pool': round(taux_utilisation_pool, 2),
            # Système global
            'total_lpn_systeme': total_lpn_systeme,
            'total_lpn_stock': total_lpn_stock,
            'total_lpn_mouvement': total_lpn_mouvement,
            'total_lpn_genere_vol': total_lpn_genere_vol,
            'taux_utilisation_global': round(taux_utilisation_global, 2),
        })
        
        # Paramétrage
        try:
            param = Parametrage.get_solo()
            context['use_prefix_metier'] = getattr(param, 'use_prefix_metier', True)
            context['prefix_locked'] = not context['use_prefix_metier']
            context['afficher_type_unite_logistique'] = getattr(param, 'afficher_type_unite_logistique', False)
        except Exception:
            context['use_prefix_metier'] = True
            context['prefix_locked'] = False
            context['afficher_type_unite_logistique'] = False
        
        return context
    
    def form_valid(self, form):
        """Génère les LPN pré-impression"""
        nombre = form.cleaned_data['nombre']
        # Pré-impression : on force le préfixe à LPNP pour éviter toute collision avec les LPN générés à la volée
        prefix = 'LPNP'
        type_ul = form.cleaned_data.get('type_unite_logistique') or None
        duree_validite = form.cleaned_data['duree_validite_jours']
        
        # Déterminer le préfixe selon le paramétrage
        try:
            param = Parametrage.get_solo()
            use_metier = getattr(param, 'use_prefix_metier', True)
        except Exception:
            use_metier = True

        # Pour la pré-impression, on force LPNP par défaut si aucun préfixe n'est fourni
        # et on ne dépend pas du use_prefix_metier (distinct des LPN métier)
        if not prefix:
            prefix = 'LPNP'
        
        try:
            with transaction.atomic():
                # Génération atomique pour le pool (utilise generate_batch_lpn_pool qui vérifie LpnPool)
                codes = generate_batch_lpn_pool(nb=nombre, prefix=prefix)
                
                if not codes or len(codes) == 0:
                    messages.error(self.request, "Aucun LPN n'a pu être généré. Vérifiez les paramètres.")
                    return self.form_invalid(form)
                
                # Calcul de la date d'expiration
                date_expiration = timezone.now() + timedelta(days=duree_validite)
                
                # Créer un lot d'impression automatiquement
                # Format attendu : LOT-YY-000001 (YY : 2 chiffres année, numérotation auto sur 6 chiffres)
                from django.db.models import Max
                
                year_suffix = timezone.now().strftime('%y')
                last_lot = LpnLotImpression.objects.filter(code_lot__startswith=f"LOT-{year_suffix}-").aggregate(Max('code_lot'))
                # Extrait max séquence déjà utilisé pour l'année courante
                last_code_lot = last_lot.get('code_lot__max')
                if last_code_lot:
                    try:
                        last_number = int(last_code_lot.split('-')[-1])
                    except Exception:
                        last_number = 0
                else:
                    last_number = 0
                code_lot = f"LOT-{year_suffix}-{str(last_number+1).zfill(6)}"
                lot_impression = LpnLotImpression.objects.create(
                    code_lot=code_lot,
                    createur=self.request.user,
                    format_etiquette='ZPL',  # Par défaut pour pré-impression
                    nombre_lpn=nombre,
                    statut='EN_ATTENTE'
                )
                
                # Création des LpnPool avec association au lot
                lpn_created = []
                for code in codes:
                    try:
                        lpn = LpnPool.objects.create(
                            code=code,
                            statut='DISPONIBLE',
                            source='PRE_IMPRESSION',
                            type_unite_logistique=type_ul,
                            duree_validite_jours=duree_validite,
                            date_expiration=date_expiration,
                            lot_impression=code_lot  # Associer au lot d'impression
                        )
                        lpn_created.append(lpn)
                    except Exception as e:
                        messages.error(self.request, f"Erreur lors de la création du LPN {code}: {str(e)}")
                        raise
                
                # Mettre à jour le nombre réel de LPN créés dans le lot
                lot_impression.nombre_lpn = len(lpn_created)
                lot_impression.save()
                
                # Création d'un audit
                try:
                    LpnAudit.objects.create(
                        lpn=f"LOT_{code_lot}",
                        operation='GENERATION_LOT',
                        ancien_statut=None,
                        nouveau_statut='DISPONIBLE',
                        user=self.request.user,
                        details=f"Génération de {len(lpn_created)} LPN via interface web. Lot: {code_lot}, Préfixe: {prefix}, Type UL: {type_ul or 'N/A'}"
                    )
                except Exception:
                    pass  # L'audit est optionnel, ne pas bloquer si erreur
                
                # Préparer les détails (LPN de départ et de fin)
                lpn_debut = codes[0] if codes else ''
                lpn_fin = codes[-1] if codes else ''
                nb_crees = len(lpn_created)
                
                # Vérifier si on doit exporter en CSV
                if 'export_csv' in self.request.POST:
                    # Export CSV
                    response = HttpResponse(content_type='text/csv; charset=utf-8')
                    filename = f"lpn_preimpression_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    response['Content-Disposition'] = f'attachment; filename="{filename}"'
                    writer = csv.writer(response)
                    writer.writerow(['Code LPN', 'Lot Impression', 'Statut', 'Type UL', 'Date Génération', 'Date Expiration'])
                    for lpn in lpn_created:
                        writer.writerow([
                            lpn.code,
                            lpn.lot_impression or '',
                            lpn.statut,
                            lpn.type_unite_logistique or '',
                            lpn.date_generation.strftime('%Y-%m-%d %H:%M:%S'),
                            lpn.date_expiration.strftime('%Y-%m-%d %H:%M:%S') if lpn.date_expiration else ''
                        ])
                    message_success = (
                        f"<strong>{nb_crees} LPN générés avec succès et fichier CSV téléchargé !</strong><br>"
                        f"<div class='mt-2'><i class='mdi mdi-file-document-multiple-outline me-1'></i><strong>Lot d'impression :</strong> <span class='badge bg-info'>{code_lot}</span></div>"
                        f"<div class='mt-2'><i class='mdi mdi-play-circle-outline me-1'></i><strong>LPN de départ :</strong> <span class='badge bg-primary'>{lpn_debut}</span></div>"
                        f"<div class='mt-1'><i class='mdi mdi-stop-circle-outline me-1'></i><strong>LPN de fin :</strong> <span class='badge bg-primary'>{lpn_fin}</span></div>"
                    )
                    messages.success(self.request, message_success)
                    return response
                else:
                    # Génération uniquement (sans export CSV)
                    message_success = (
                        f"<strong>{nb_crees} LPN générés avec succès !</strong><br>"
                        f"<div class='mt-2'><i class='mdi mdi-file-document-multiple-outline me-1'></i><strong>Lot d'impression :</strong> <span class='badge bg-info'>{code_lot}</span></div>"
                        f"<div class='mt-2'><i class='mdi mdi-play-circle-outline me-1'></i><strong>LPN de départ :</strong> <span class='badge bg-primary'>{lpn_debut}</span></div>"
                        f"<div class='mt-1'><i class='mdi mdi-stop-circle-outline me-1'></i><strong>LPN de fin :</strong> <span class='badge bg-primary'>{lpn_fin}</span></div>"
                    )
                    messages.success(self.request, message_success)
                    return redirect('generer_lpn_preimpression')
                
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            messages.error(self.request, f"Erreur lors de la génération : {str(e)}")
            # Log l'erreur complète pour le débogage (dans la console du serveur)
            print(f"ERREUR GENERATION LPN: {error_details}")
            return self.form_invalid(form)


class GestionPoolLpnView(LoginRequiredMixin, View):
    """
    Vue principale pour la gestion du pool LPN avec sélection multiple et actions en masse.
    """
    template_name = 'components/master/gestion_pool_lpn.html'
    
    def get(self, request):
        # Paramétrage pour afficher/masquer Type UL
        try:
            param = Parametrage.get_solo()
            afficher_type_unite_logistique = getattr(param, 'afficher_type_unite_logistique', False)
        except Exception:
            afficher_type_unite_logistique = False
        
        # Récupérer la liste des lots d'impression pour le filtre
        from master.models import LpnLotImpression
        lots_impression = LpnLotImpression.objects.all().order_by('-date_creation').values_list('code_lot', flat=True).distinct()
        
        context = {
            'title': 'Gestion Pool LPN',
            'pageview': 'Gestion Pool LPN',
            'afficher_type_unite_logistique': afficher_type_unite_logistique,
            'lots_impression': lots_impression,
        }
        return render(request, self.template_name, context)


class GestionPoolLpnDataView(LoginRequiredMixin, ServerSideDatatableView):
    """
    Vue DataTable pour afficher les LPN du pool avec filtres.
    """
    queryset = LpnPool.objects.all()
    
    def get_columns(self):
        """Retourne les colonnes selon le paramétrage"""
        columns = [
            'id',
            'code',
            'statut',
            'statut_impression',
            'source',
        ]
        
        # Ajouter Type UL seulement si activé dans les paramètres
        try:
            param = Parametrage.get_solo()
            if getattr(param, 'afficher_type_unite_logistique', False):
                columns.append('type_unite_logistique')
        except Exception:
            pass
        
        columns.extend([
            'lot_impression',
            'date_generation',
            'date_expiration',
        ])
        
        return columns
    
    @property
    def columns(self):
        return self.get_columns()
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtres depuis les paramètres GET
        statut = self.request.GET.get('statut')
        if statut:
            queryset = queryset.filter(statut=statut)
        
        statut_impression = self.request.GET.get('statut_impression')
        if statut_impression:
            queryset = queryset.filter(statut_impression=statut_impression)
        
        source = self.request.GET.get('source')
        if source:
            queryset = queryset.filter(source=source)
        
        type_ul = self.request.GET.get('type_unite_logistique')
        if type_ul:
            queryset = queryset.filter(type_unite_logistique=type_ul)
        
        lot_impression = self.request.GET.get('lot_impression')
        if lot_impression:
            queryset = queryset.filter(lot_impression=lot_impression)
        
        return queryset
    
    def get(self, request, *args, **kwargs):
        """
        Override pour ajouter les colonnes checkbox et actions.
        Le format_etiquette est inclus dans les données mais non affiché dans le tableau.
        """
        from django_serverside_datatable import datatable
        
        # Récupérer le queryset filtré
        qs = self.get_queryset()
        
        # Ajouter format_etiquette aux colonnes pour le JavaScript (mais ne pas l'afficher)
        columns_with_format = list(self.columns) + ['format_etiquette']
        
        # Créer le serveur DataTables avec les colonnes de données
        result = datatable.DataTablesServer(request, columns_with_format, qs).output_result()
        
        # Ajouter les colonnes checkbox (index 0) et actions à chaque ligne
        for row in result['aaData']:
            # Insérer checkbox au début (index 0) - valeur vide, sera remplie par mRender
            row.insert(0, '')
            # Ajouter actions à la fin - valeur vide, sera remplie par mRender
            row.append('')
        
        return JsonResponse(result, safe=False)


@method_decorator(require_POST, name='dispatch')
class CreerLotImpressionView(LoginRequiredMixin, View):
    """
    Vue pour créer un lot d'impression à partir de LPN sélectionnés.
    """
    def post(self, request):
        try:
            data = json.loads(request.body)
            lpn_ids = data.get('lpn_ids', [])
            format_etiquette = data.get('format_etiquette', 'ZPL')
            imprimante = data.get('imprimante', None)
            
            if not lpn_ids:
                return JsonResponse({'success': False, 'message': 'Aucun LPN sélectionné'}, status=400)
            
            service = ServiceImpressionLPN()
            lot = service.creer_lot_impression(
                lpn_ids=lpn_ids,
                format_etiquette=format_etiquette,
                imprimante=imprimante,
                user=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Lot d\'impression {lot.code_lot} créé avec {lot.nombre_lpn} LPN',
                'lot_id': lot.id,
                'lot_code': lot.code_lot
            })
        
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)


@method_decorator(require_POST, name='dispatch')
class MarquerImprimeView(LoginRequiredMixin, View):
    """
    Vue pour marquer des LPN comme imprimés.
    """
    def post(self, request):
        try:
            data = json.loads(request.body)
            lpn_ids = data.get('lpn_ids', [])
            imprimante = data.get('imprimante', None)
            
            if not lpn_ids:
                return JsonResponse({'success': False, 'message': 'Aucun LPN sélectionné'}, status=400)
            
            service = ServiceImpressionLPN()
            count = service.marquer_imprime(
                lpn_ids=lpn_ids,
                imprimante=imprimante,
                user=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': f'{count} LPN marqués comme imprimés',
                'count': count
            })
        
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)


class ExporterLotView(LoginRequiredMixin, View):
    """
    Vue pour exporter un lot d'impression (ZPL ou PDF).
    """
    def get(self, request, lot_id):
        try:
            lot = LpnLotImpression.objects.get(id=lot_id)
            format_export = request.GET.get('format', lot.format_etiquette)
            
            service = ServiceImpressionLPN()
            
            if format_export == 'ZPL':
                return service.exporter_lot_zpl(lot)
            elif format_export == 'PDF':
                return service.exporter_lot_pdf(lot)
            else:
                return HttpResponse('Format non supporté', status=400)
        
        except LpnLotImpression.DoesNotExist:
            return HttpResponse('Lot introuvable', status=404)
        except Exception as e:
            return HttpResponse(f'Erreur: {str(e)}', status=500)


@method_decorator(require_POST, name='dispatch')
class ModifierFormatLpnView(LoginRequiredMixin, View):
    """
    Vue pour modifier le format d'étiquette d'un LPN.
    """
    def post(self, request):
        try:
            data = json.loads(request.body)
            lpn_id = data.get('lpn_id')
            format_etiquette = data.get('format_etiquette')
            
            if not lpn_id or not format_etiquette:
                return JsonResponse({'success': False, 'message': 'Paramètres manquants'}, status=400)
            
            if format_etiquette not in ['ZPL', 'EPL', 'PDF', 'HTML']:
                return JsonResponse({'success': False, 'message': 'Format invalide'}, status=400)
            
            lpn = LpnPool.objects.get(id=lpn_id)
            ancien_format = lpn.format_etiquette
            lpn.format_etiquette = format_etiquette
            lpn.save()
            
            # Audit
            try:
                LpnAudit.objects.create(
                    lpn=lpn.code,
                    operation='MODIFICATION_FORMAT',
                    ancien_statut=ancien_format,
                    nouveau_statut=format_etiquette,
                    user=request.user,
                    details=f"Format modifié de {ancien_format} à {format_etiquette}"
                )
            except Exception:
                pass
            
            return JsonResponse({
                'success': True,
                'message': f'Format modifié de {ancien_format} à {format_etiquette}'
            })
        
        except LpnPool.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'LPN introuvable'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)


class ExporterLpnView(LoginRequiredMixin, View):
    """
    Vue pour exporter un LPN individuel (ZPL, EPL, PDF ou HTML).
    """
    def get(self, request, lpn_id):
        try:
            lpn = LpnPool.objects.get(id=lpn_id)
            format_export = request.GET.get('format', lpn.format_etiquette)
            
            service = ServiceImpressionLPN()
            
            if format_export == 'ZPL':
                zpl_content = service.generer_etiquette_zpl(lpn)
                response = HttpResponse(zpl_content, content_type='text/plain; charset=utf-8')
                response['Content-Disposition'] = f'attachment; filename="lpn_{lpn.code}.zpl"'
                return response
            elif format_export == 'PDF':
                pdf_bytes = service.generer_etiquette_pdf(lpn)
                # pdf_bytes est déjà un bytes/bytearray, pas besoin d'encoder
                response = HttpResponse(pdf_bytes, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="lpn_{lpn.code}.pdf"'
                return response
            elif format_export == 'EPL':
                epl_content = service.generer_etiquette_epl(lpn)
                response = HttpResponse(epl_content, content_type='text/plain; charset=utf-8')
                response['Content-Disposition'] = f'attachment; filename="lpn_{lpn.code}.epl"'
                return response
            elif format_export == 'HTML':
                html_content = service.generer_etiquette_html(lpn)
                response = HttpResponse(html_content, content_type='text/html; charset=utf-8')
                response['Content-Disposition'] = f'attachment; filename="lpn_{lpn.code}.html"'
                return response
            else:
                return HttpResponse('Format non supporté', status=400)
        
        except LpnPool.DoesNotExist:
            return HttpResponse('LPN introuvable', status=404)
        except Exception as e:
            return HttpResponse(f'Erreur: {str(e)}', status=500)


@method_decorator(require_POST, name='dispatch')
class ExporterSelectionView(LoginRequiredMixin, View):
    """
    Vue pour exporter une sélection de LPNs dans différents formats.
    """
    def post(self, request):
        try:
            data = json.loads(request.body)
            lpn_ids = data.get('lpn_ids', [])
            format_export = data.get('format', 'ZPL')
            
            if not lpn_ids:
                return JsonResponse({'success': False, 'message': 'Aucun LPN sélectionné'}, status=400)
            
            if format_export not in ['ZPL', 'EPL', 'PDF', 'HTML']:
                return JsonResponse({'success': False, 'message': 'Format invalide'}, status=400)
            
            # Vérifier que les LPNs existent
            lpn_count = LpnPool.objects.filter(id__in=lpn_ids).count()
            if lpn_count != len(lpn_ids):
                return JsonResponse({'success': False, 'message': 'Certains LPNs sont introuvables'}, status=400)
            
            service = ServiceImpressionLPN()
            
            if format_export == 'ZPL':
                return service.exporter_selection_zpl(lpn_ids)
            elif format_export == 'EPL':
                return service.exporter_selection_epl(lpn_ids)
            elif format_export == 'PDF':
                return service.exporter_selection_pdf(lpn_ids)
            elif format_export == 'HTML':
                return service.exporter_selection_html(lpn_ids)
            else:
                return JsonResponse({'success': False, 'message': 'Format non supporté'}, status=400)
        
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
