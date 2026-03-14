from simple_history.admin import SimpleHistoryAdmin
from django.core.exceptions import PermissionDenied

class CustomSimpleHistoryAdmin(SimpleHistoryAdmin):
    """
    Classe générique pour remplacer la vérification des permissions
    dans la vue history_view pour tous les modèles de l'application.
    """
    print("test")
    def history_view(self, request, object_id, extra_context=None):
        # Générer automatiquement le nom de la permission 'view_historical<ModelName>'
        opts = self.model._meta
        perm = f"{opts.app_label}.view_historical{opts.model_name}"
        
        # Vérifier si l'utilisateur possède la permission
        if not request.user.has_perm(perm):
            raise PermissionDenied
        
        return super().history_view(request, object_id, extra_context)