from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("memberships", views.MembershipViewSet, basename="memberships")

urlpatterns = router.urls
