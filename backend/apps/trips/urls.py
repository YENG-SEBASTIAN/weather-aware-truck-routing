from django.urls import path

from .views import TripPlanCreateView, TripPlanDetailView, TripPlanHeatmapView

urlpatterns = [
    path("plans/", TripPlanCreateView.as_view(), name="trip-plan-create"),
    path("plans/<uuid:plan_id>/", TripPlanDetailView.as_view(), name="trip-plan-detail"),
    path("plans/<uuid:plan_id>/heatmap/", TripPlanHeatmapView.as_view(), name="trip-plan-heatmap"),
]
