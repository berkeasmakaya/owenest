from rest_framework.routers import SimpleRouter

from .views import RecurringViewSet

router = SimpleRouter(use_regex_path=False)
router.register("nests/<int:nest_pk>/recurring", RecurringViewSet, basename="recurring")

urlpatterns = router.urls
