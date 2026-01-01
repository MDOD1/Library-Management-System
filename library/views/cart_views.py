from rest_framework.mixins import (
    CreateModelMixin,
    RetrieveModelMixin,
    DestroyModelMixin,
)
from rest_framework.viewsets import ModelViewSet, GenericViewSet
from rest_framework.exceptions import NotFound
from library.serializers import (
    CartSerializer,
    CartItemSerializer,
    CartItemCreateSerializer,
    CartItemUpdateSerializer,
)
from library.models import Cart, CartItem


class CartViewSet(
    CreateModelMixin,
    RetrieveModelMixin,
    DestroyModelMixin,
    GenericViewSet,
):
    queryset = Cart.objects.prefetch_related("items__book").all()
    serializer_class = CartSerializer


class CartItemViewSet(ModelViewSet):
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        if not self.kwargs.get("pk"):
            self.check_parent_object()

        queryset = CartItem.objects.filter(
            cart_id=self.kwargs["cart_pk"]
        ).select_related("book")

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return CartItemCreateSerializer
        if self.action == "partial_update":
            return CartItemUpdateSerializer

        return CartItemSerializer

    def get_serializer_context(self):
        return {"cart_id": self.kwargs["cart_pk"]}

    def check_parent_object(self):
        if hasattr(self, "_parent_checked"):
            return

        if not Cart.objects.filter(pk=self.kwargs["cart_pk"]).exists():
            raise NotFound("No Cart matches the given query.")

        self._parent_checked = True

    def create(self, request, *args, **kwargs):
        self.check_parent_object()
        return super().create(request, *args, **kwargs)
