from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied


class MobileUserPermission(permissions.BasePermission):
    """
    Permission personnalisée pour vérifier que l'utilisateur est authentifié
    et a le type d'utilisateur MOBILE.
    """
    
    def has_permission(self, request, view):
        # Vérifier que l'utilisateur est authentifié
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Vérifier que l'utilisateur a un profil avec le type MOBILE
        try:
            if hasattr(request.user, 'profile') and request.user.profile.user_type == 'MOBILE':
                return True
            else:
                raise PermissionDenied("Accès interdit pour ce type d'utilisateur")
        except AttributeError:
            raise PermissionDenied("Profil utilisateur non configuré")

