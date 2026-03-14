from django import template
from django.urls import reverse, NoReverseMatch

register = template.Library()

@register.inclusion_tag('components/ui/breadcrumbs.html', takes_context=True)
def breadcrumbs(context, module=None, current_page=None):
    """
    Génère des breadcrumbs cliquables selon le module
    
    Usage:
    {% load breadcrumbs %}
    {% breadcrumbs module="commande" current_page=object.n_commande %}
    """
    breadcrumb_items = []
    
    # Toujours commencer par Accueil
    try:
        breadcrumb_items.append({
            'name': 'Accueil',
            'url': reverse('dashboard'),
            'active': False
        })
    except NoReverseMatch:
        breadcrumb_items.append({
            'name': 'Accueil',
            'url': '/',
            'active': False
        })
    
    # Ajouter le module selon le contexte
    if module:
        module_config = {
            'commande': {
                'name': 'Commandes',
                'url_name': 'commande'
            },
            'reception': {
                'name': 'Réceptions',
                'url_name': 'reception'
            },
            'rangement': {
                'name': 'Rangements',
                'url_name': 'rangement'
            },
            'etat_stock': {
                'name': 'État de Stock',
                'url_name': 'etat_stock'
            },
            'mouvement': {
                'name': 'Mouvements',
                'url_name': 'mouvement'
            }
        }
        
        if module in module_config:
            config = module_config[module]
            try:
                url = reverse(config['url_name'])
            except NoReverseMatch:
                url = f'/{module}/'
            
            breadcrumb_items.append({
                'name': config['name'],
                'url': url,
                'active': False
            })
    elif context.get('pageview'):
        # Fallback sur pageview si module n'est pas fourni
        pageview = context.get('pageview')
        if pageview and pageview != 'WMS':
            try:
                url = reverse(pageview.lower())
            except NoReverseMatch:
                url = None
            
            breadcrumb_items.append({
                'name': pageview,
                'url': url,
                'active': False
            })
    
    # Ajouter la page courante
    if current_page:
        breadcrumb_items.append({
            'name': current_page,
            'url': None,
            'active': True
        })
    elif context.get('title'):
        breadcrumb_items.append({
            'name': context.get('title'),
            'url': None,
            'active': True
        })
    
    return {
        'breadcrumb_items': breadcrumb_items
    }

