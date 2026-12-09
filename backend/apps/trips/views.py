from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import TripPlan
from .serializers import TripPlanRequestSerializer
from .services import plan_response, plan_trip


class TripPlanCreateView(APIView):
    def post(self, request: Request) -> Response:
        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = plan_trip(serializer.to_trip_request())
        return Response(plan_response(plan), status=status.HTTP_201_CREATED)


class TripPlanDetailView(APIView):
    def get(self, request: Request, plan_id: UUID) -> Response:
        plan = TripPlan.objects.filter(pk=plan_id, result__isnull=False).first()
        if plan is None:
            raise NotFound("Trip plan not found.")
        return Response(plan_response(plan))
