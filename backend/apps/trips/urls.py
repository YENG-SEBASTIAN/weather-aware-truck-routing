from django.urls import path

from .views import TripPlanCreateView, TripPlanDetailView

urlpatterns = [
    path("plans/", TripPlanCreateView.as_view(), name="trip-plan-create"),
    path("plans/<uuid:plan_id>/", TripPlanDetailView.as_view(), name="trip-plan-detail"),
]
