from django.urls import path

from .views import TripPlanCreateView

urlpatterns = [
    path("plans/", TripPlanCreateView.as_view(), name="trip-plan-create"),
]
