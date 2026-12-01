from rest_framework.routers import SimpleRouter

from .views import NotificationViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", NotificationViewSet, basename="notification")

urlpatterns = router.urls
