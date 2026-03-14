from rest_framework.generics import ListAPIView
from pda.models import ReceptionPdaDetails
from .serializers import ReceptionPdaDetailsSerializer
from reception.models import Reception
from rangement.models import Rangement
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated



def reception_pda(request, id,user_id):
    reception = get_object_or_404(Reception, id=id)
    # Récupérer l'utilisateur sélectionné
    user = get_object_or_404(User, id=user_id)
    details = Rangement.objects.filter(reference_reception=reception)
    for detail in details:
        ReceptionPdaDetails.objects.create(reception=reception,rangement=detail,reference_article=detail.reference_article,reference_emplacement=detail.reference_emplacement,quantite_ranger=detail.quantite_ranger,user_pda =user)
        


class ReceptionPdaDetailsCreerListAPIView(ListAPIView):
    serializer_class = ReceptionPdaDetailsSerializer
    permission_classes = [IsAuthenticated]  # Assurez-vous que l'utilisateur est authentifié

    def get_queryset(self):
        # Récupérer l'utilisateur depuis le token
        user = self.request.user

        # Filtrer par user_pda et statut_reception_pda='Creer'
        return ReceptionPdaDetails.objects.filter(statut_reception_pda='Creer', user_pda=user)