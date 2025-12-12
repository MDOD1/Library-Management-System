from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("memberships", views.MembershipViewSet, basename="memberships")
router.register("readers", views.ReaderViewSet, basename="readers")
router.register("employees", views.EmployeeViewSet, basename="employees")
router.register("categories", views.CategoryViewSet, basename="categories")
router.register("authors", views.AuthorViewSet, basename="authors")
router.register("books", views.BookViewSet, basename="books")

urlpatterns = router.urls
