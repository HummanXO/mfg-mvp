from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CommentViewSet, DashboardViewSet, DailyOutputViewSet, LotViewSet, StageViewSet, TaskViewSet

router = DefaultRouter()
router.register(r"lots", LotViewSet, basename="lot")
router.register(r"stages", StageViewSet, basename="stage")
router.register(r"tasks", TaskViewSet, basename="task")
router.register(r"comments", CommentViewSet, basename="comment")
router.register(r"daily", DailyOutputViewSet, basename="daily")
router.register(r"dashboard", DashboardViewSet, basename="dashboard")

urlpatterns = [path("", include(router.urls))]
