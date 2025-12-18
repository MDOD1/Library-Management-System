from rest_framework_nested.routers import DefaultRouter, NestedDefaultRouter
from . import views

router = DefaultRouter()
router.register("memberships", views.MembershipViewSet, basename="memberships")
router.register("readers", views.ReaderViewSet, basename="readers")
router.register("employees", views.EmployeeViewSet, basename="employees")
router.register("categories", views.CategoryViewSet, basename="categories")
router.register("authors", views.AuthorViewSet, basename="authors")
router.register("books", views.BookViewSet, basename="books")
router.register("loans", views.LoanViewSet, basename="loans")
router.register("reservations", views.ReservationViewSet, basename="reservations")
router.register("fines", views.FineViewSet, basename="fines")
router.register("carts", views.CartViewSet, basename="carts")
router.register("orders", views.OrderViewSet, basename="orders")
router.register("requests", views.RequestViewSet, basename="requests")

book_router = NestedDefaultRouter(router, "books", lookup="book")
book_router.register("reviews", views.ReviewViewSet, basename="book-reviews")

cart_router = NestedDefaultRouter(router, "carts", lookup="cart")
cart_router.register("items", views.CartItemViewSet, basename="cart-items")

urlpatterns = router.urls + book_router.urls + cart_router.urls
