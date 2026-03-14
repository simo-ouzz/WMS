from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

# Ces vues servent d'orchestrateurs côté PDA et délèguent aux endpoints mobiles existants

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def tasks(request, reception_mobile_id: int):
    # Proxy vers /mobile/rangement/tasks/<id>
    from mobile.views import RangementTasksAPIView
    view = RangementTasksAPIView.as_view()
    return view(request, id=reception_mobile_id)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def affecter(request):
    from mobile.views import RangementAffecterAPIView
    view = RangementAffecterAPIView.as_view()
    return view(request)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def suggestions(request):
    from mobile.views import RangementSuggestionsAPIView
    view = RangementSuggestionsAPIView.as_view()
    return view(request)


