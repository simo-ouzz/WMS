from django.http import HttpResponseForbidden
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from django.shortcuts import redirect
from django.contrib import auth

def user_type_required(required_type):
    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            user = getattr(request, 'user', None)
            if not user or not user.is_authenticated:
                if hasattr(request, 'accepted_renderer'):
                    return Response({'detail': 'Authentification requise.'}, status=status.HTTP_401_UNAUTHORIZED)
                return redirect(settings.LOGIN_URL)
            try:
                if user.profile.user_type != required_type:
                    msg = "Accès interdit pour ce type d'utilisateur"
                    if hasattr(request, 'accepted_renderer'):
                        return Response({'detail': msg}, status=status.HTTP_403_FORBIDDEN)
                    return HttpResponseForbidden(msg)
            except Exception:
                # Déconnecter explicitement l'utilisateur (si connecté) et afficher une erreur comme le login raté
                if user.is_authenticated:
                    auth.logout(request)
                request.session['error_message'] = "Votre profil utilisateur n'est pas configuré ou est corrompu. Connexion impossible. Veuillez contacter l'administrateur."
                return redirect(settings.LOGIN_URL)
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
