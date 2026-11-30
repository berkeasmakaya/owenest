from rest_framework.routers import SimpleRouter

from .views import NestViewSet

router = SimpleRouter(use_regex_path=False)
router.register("", NestViewSet, basename="nest")

urlpatterns = router.urls
