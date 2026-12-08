from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import TripPlanRequestSerializer
from .services import plan_trip


class TripPlanCreateView(APIView):
    """POST trip details, receive ranked route options. HTTP handling only."""

    def post(self, request: Request) -> Response:
        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = plan_trip(serializer.to_trip_request())
        return Response(result, status=status.HTTP_201_CREATED)
