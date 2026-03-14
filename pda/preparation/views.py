from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def liste(request):
    # TODO: déléguer vers les endpoints mobile de préparation (à créer)
    return Response({"message": "Préparation - liste (à implémenter)"})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def valider(request):
    # TODO: déléguer vers endpoints mobile de validation de préparation
    return Response({"message": "Préparation - valider (à implémenter)"})


