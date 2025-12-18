from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    RetrieveModelMixin,
    ListModelMixin,
)
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet, GenericViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.db.models import Count, Avg, OuterRef, Exists, Prefetch
from django.contrib.auth.hashers import check_password
from .serializers import (
    BookRetrieveSerializer,
    CartItemCreateSerializer,
    CartItemSerializer,
    CartItemUpdateSerializer,
    CartSerializer,
    FavoriteCreateSerializer,
    FinePaySerializer,
    FineSerializer,
    LoanCreateSerializer,
    LoanSerializer,
    LoanUpdateSerializer,
    MembershipSerializer,
    OrderCancelSerializer,
    OrderCompleteSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ReaderSerializer,
    ReaderUpdateSerializer,
    EmployeeSerializer,
    EmployeeUpdateSerializer,
    CategorySerializer,
    AuthorSerializer,
    BookSerializer,
    BookListSerializer,
    RequestSerializer,
    RequestUpdateSerializer,
    RequestUpdateStatusSerializer,
    RequestVoteSerializer,
    ReservationAcceptSerializer,
    ReservationCreateSerializer,
    ReservationCancelSerializer,
    ReservationSerializer,
    ReviewSerializer,
    RateSerializer,
    LoanCancelSerializer,
    LoanCheckOutSerializer,
    LoanCheckInSerializer,
)
from .permissions import IsOwner
from .models import (
    Cart,
    CartItem,
    Fine,
    Loan,
    Membership,
    Order,
    Reader,
    Employee,
    Category,
    Author,
    Book,
    Request,
    Reservation,
    Review,
    Favorite,
    Vote,
)

# Create your views here.


class MembershipViewSet(ModelViewSet):
    queryset = Membership.objects.annotate(
        total_members=Count("readers"),
    ).all()
    serializer_class = MembershipSerializer
    permission_classes = [IsAdminUser]

    def destroy(self, request, *args, **kwargs):
        membership = self.get_object()

        if membership.default:
            return Response(
                {
                    "detail": "The default membership cannot be deleted. Only updates are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Reader.objects.filter(membership=membership).count() > 0:
            return Response(
                {
                    "detail": "Membership cannot be deleted because it is associated with some readers."
                },
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )

        self.perform_destroy(membership)

        return Response(status=status.HTTP_204_NO_CONTENT)


class ReaderViewSet(ModelViewSet):
    queryset = Reader.objects.all()

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        elif self.action == "me":
            return [IsAuthenticated()]

        return [IsAdminUser()]

    def get_serializer_class(self):
        if self.action in ["update", "partial_update"]:
            return ReaderUpdateSerializer

        return ReaderSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        reader = self.get_object()

        serializer = ReaderUpdateSerializer(
            reader,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        reader = serializer.save()

        serializer = ReaderSerializer(reader)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        reader = self.get_object()
        reader.user.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["GET", "PATCH", "PUT", "DELETE"])
    def me(self, request):
        reader = Reader.objects.get(user_id=request.user.id)

        if request.method == "GET":
            serialize = ReaderSerializer(reader)

            return Response(serialize.data)
        elif request.method in ["PATCH", "PUT"]:
            partial = request.method == "PATCH"

            serializer = ReaderUpdateSerializer(
                reader,
                data=request.data,
                partial=partial,
                context={"request": self.request},
            )
            serializer.is_valid(raise_exception=True)
            reader = serializer.save()

            serializer = ReaderSerializer(reader)

            return Response(serializer.data, status=status.HTTP_200_OK)
        elif request.method == "DELETE":
            password = request.data.get("current_password")

            if not password:
                return Response(
                    {"current_password": "This field is required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not check_password(password, request.user.password):
                return Response(
                    {"current_password": "Incorrect password"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            request.user.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )


class EmployeeViewSet(ModelViewSet):
    queryset = Employee.objects.all()
    permission_classes = [IsAdminUser]

    def get_serializer_class(self):
        if self.action in ["update", "partial_update"]:
            return EmployeeUpdateSerializer

        return EmployeeSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        employee = self.get_object()

        serializer = EmployeeUpdateSerializer(
            employee,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        employee = serializer.save()

        serializer = EmployeeSerializer(employee)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        employee = self.get_object()
        employee.user.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        queryset = Category.objects

        if self.action in ["list", "retrieve"]:
            return (
                queryset.prefetch_related("books")
                .annotate(
                    total_books=Count("books"),
                )
                .all()
            )

        return queryset.all()

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAdminUser()]


class AuthorViewSet(ModelViewSet):
    queryset = Author.objects.annotate(total_books=Count("books")).all()
    serializer_class = AuthorSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAdminUser()]


class BookViewSet(ModelViewSet):
    permission_classes = [IsAdminUser]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return super().get_permissions()

    def get_queryset(self):
        queryset = Book.objects.all()

        if self.action in ["favorite", "rate"]:
            return queryset

        queryset = (
            Book.objects.select_related("category")
            .prefetch_related("authors")
            .annotate(average_rating=Avg("rates__rate_value"))
        )

        if self.action == "retrieve":
            queryset = queryset.prefetch_related(
                Prefetch(
                    "reviews",
                    queryset=Review.objects.select_related(
                        "reader__user", "reader__membership"
                    ),
                )
            )

        user = self.request.user

        if user and user.is_authenticated:
            favorites = Favorite.objects.filter(reader__user=user, book=OuterRef("pk"))
            queryset = queryset.annotate(is_favorite=Exists(favorites))

        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return BookListSerializer
        if self.action == "retrieve":
            return BookRetrieveSerializer

        return BookSerializer

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        self.get_object()

        serializer = FavoriteCreateSerializer(
            context={"user_id": self.request.user.id, "book_id": pk}
        )
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @favorite.mapping.delete
    def unfavorite(self, request, pk=None):
        Favorite.objects.filter(reader__user=request.user, book_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def rate(self, request, pk=None):
        self.get_object()

        serializer = RateSerializer(
            data=request.data,
            context={"user_id": self.request.user.id, "book_id": pk},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class ReviewViewSet(ModelViewSet):
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        if self.action == "create":
            return [IsAuthenticated()]

        return [IsOwner()]

    def check_parent_object(self):
        if hasattr(self, "_parent_checked"):
            return

        if not Book.objects.filter(pk=self.kwargs["book_pk"]).exists():
            raise NotFound("No Book matches the given query.")

        self._parent_checked = True

    def get_serializer_context(self):
        return {
            "book_id": self.kwargs["book_pk"],
            "user_id": self.request.user.id,
        }

    def get_queryset(self):
        if not self.kwargs.get("pk"):
            self.check_parent_object()

        return (
            Review.objects.select_related("reader__user", "reader__membership")
            .filter(book_id=self.kwargs["book_pk"])
            .all()
        )

    def perform_create(self, serializer):
        self.check_parent_object()
        return super().perform_create(serializer)


class LoanViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "put", "delete"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Loan.objects.select_related("book").all()
        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        if self.action == "cancel":
            return queryset

        queryset = queryset.select_related(
            "reader__membership",
        )

        if self.action in ["check_out", "check_in"]:
            return queryset

        queryset = queryset.select_related("reader__user")

        return queryset

    def get_permissions(self):
        if self.action in ["update", "destroy"]:
            return [IsAdminUser()]

        return super().get_permissions()

    def get_serializer_context(self):
        return {"user": self.request.user}

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return LoanSerializer
        if self.action in ["update"]:
            return LoanUpdateSerializer

        return LoanCreateSerializer

    def destroy(self, request, *args, **kwargs):
        loan = self.get_object()

        if loan.is_active():
            return Response(
                {"detail": "This loan is active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCancelSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAdminUser])
    def check_out(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCheckOutSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAdminUser])
    def check_in(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCheckInSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)


class ReservationViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "delete"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = (
            Reservation.objects.select_related("book")
            .select_related("reader__membership", "reader__user")
            .all()
        )

        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return ReservationCreateSerializer

        return ReservationSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    def destroy(self, request, *args, **kwargs):
        reservation = self.get_object()

        if reservation.is_active():
            return Response(
                {"detail": "This reservation is active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(reservation)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        reservation = self.get_object()

        serializer = ReservationCancelSerializer(reservation, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def accept(self, request, pk=None):
        reservation = self.get_object()

        serializer = ReservationAcceptSerializer(reservation, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)


class FineViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "delete"]
    serializer_class = FineSerializer

    def get_queryset(self):
        queryset = Fine.objects.select_related(
            "loan__reader__user", "loan__book", "loan__reader__membership"
        ).all()

        user = self.request.user
        if not user.is_staff:
            queryset = queryset.filter(loan__reader__user=user)

        return queryset

    def get_permissions(self):
        if self.action == "destroy":
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        fine = self.get_object()

        if not fine.payment_date:
            return Response(
                {"detail": "Unpaid fines cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(fine)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["POST"],
    )
    def pay(self, request, pk=None):
        fine = self.get_object()

        serializer = FinePaySerializer(fine, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)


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


class OrderViewSet(
    CreateModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    DestroyModelMixin,
    GenericViewSet,
):
    def get_permissions(self):
        if self.action in ["destroy", "complete"]:
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = (
            Order.objects.prefetch_related("items__book")
            .select_related("reader__membership", "reader__user")
            .all()
        )

        user = self.request.user
        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer

        return OrderSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    def destroy(self, request, *args, **kwargs):
        order = self.get_object()

        if order.status == Order.OrderStatus.PENDING:
            return Response(
                {"detail": "You cannot delete this order."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(order)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"])
    def cancel(self, request, pk=None):
        order = self.get_object()

        serializer = OrderCancelSerializer(instance=order, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )

    @action(detail=True, methods=["POST"])
    def complete(self, request, pk=None):
        order = self.get_object()

        serializer = OrderCompleteSerializer(instance=order, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )


class RequestViewSet(ModelViewSet):
    def get_queryset(self):
        queryset = Request.objects.annotate(total_votes=Count("votes")).all()

        user = self.request.user

        if not user.is_staff and self.action in ["destory", "update", "partial_update"]:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAuthenticated()]

    def get_serializer_class(self):
        user = self.request.user

        if user.is_staff and self.action == "update":
            return RequestUpdateStatusSerializer
        if self.action in ["update", "partial_update"]:
            return RequestUpdateSerializer

        return RequestSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    @action(detail=True, methods=["POST"])
    def vote(self, request, pk=None):
        book_request = self.get_object()

        serializer = RequestVoteSerializer(
            instance=book_request, data={}, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )

    @vote.mapping.delete
    def unvote(self, request, pk=None):
        book_request = self.get_object()

        Vote.objects.filter(
            request=book_request, reader__user=self.request.user
        ).delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )
