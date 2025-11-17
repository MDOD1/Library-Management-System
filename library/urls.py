from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("memberships", views.MembershipViewSet, basename="memberships")
router.register("readers", views.ReaderViewSet, basename="readers")
router.register("employees", views.EmployeeViewSet, basename="employees")

urlpatterns = router.urls
