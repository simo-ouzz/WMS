from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from mobile.views import TransfertListAPIView, TransfertView, AnnulerTransfertAPIView


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_transferts(request):
    return TransfertListAPIView.as_view()(request)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cloturer(request):
    # TransfertView.post clôture si transfert en cours est trouvé
    return TransfertView.as_view()(request)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def annuler(request):
    # Attendu: request.data["codebarre"]; on fabrique une route dynamique si besoin
    codebarre = request.data.get('codebarre')
    if not codebarre:
        return Response({"error": "codebarre requis"}, status=400)
    return AnnulerTransfertAPIView.as_view()(request, codebarre=codebarre)


