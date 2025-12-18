from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from core.serializers import (
    UserCreateSerializer,
    UserUpdateSerializer,
    UserSimpleSerializer,
)
from .models import (
    Cart,
    CartItem,
    Favorite,
    Fine,
    Loan,
    Membership,
    Order,
    OrderItem,
    Rate,
    Reader,
    Employee,
    Category,
    Author,
    Book,
    Request,
    Reservation,
    Review,
    Vote,
)

User = get_user_model()


class MembershipSerializer(serializers.ModelSerializer):
    default = serializers.BooleanField(read_only=True)
    total_members = serializers.IntegerField(read_only=True)

    class Meta:
        model = Membership
        fields = [
            "id",
            "name",
            "max_loans",
            "max_loan_duration",
            "fine_rate",
            "cancel_expiration_limit",
            "total_members",
            "default",
        ]


class MembershipSimpleSerializer(MembershipSerializer):
    class Meta(MembershipSerializer.Meta):
        fields = [
            "id",
            "name",
        ]


class ReaderSimpleSerializer(serializers.ModelSerializer):
    user = UserSimpleSerializer()
    membership = MembershipSimpleSerializer(read_only=True)

    class Meta:
        model = Reader
        fields = ["id", "user", "membership"]


class ReaderSerializer(serializers.ModelSerializer):
    user = UserCreateSerializer()
    membership = MembershipSimpleSerializer(read_only=True)

    class Meta:
        model = Reader
        fields = ["id", "user", "membership", "wallet"]
        read_only_fields = ["wallet"]

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        user = User.objects.create_user(**user_data)

        default_membership = Membership.objects.filter(default=True).first()

        if not default_membership:
            raise serializers.ValidationError("No default membership is configured.")

        return Reader.objects.create(
            user=user, membership=default_membership, **validated_data
        )


class ReaderUpdateSerializer(serializers.ModelSerializer):
    user = UserUpdateSerializer()

    class Meta:
        model = Reader
        fields = ["id", "user", "wallet", "membership"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")

        if request and not request.user.is_staff:
            fields["wallet"].read_only = True
            fields["membership"].read_only = True

        return fields

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})

        if user_data:
            UserUpdateSerializer().update(instance.user, user_data)

        return super().update(instance, validated_data)


class EmployeeSerializer(serializers.ModelSerializer):
    user = UserCreateSerializer()

    class Meta:
        model = Employee
        fields = ["id", "first_name", "last_name", "user"]

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        user = User.objects.create_user(**user_data)

        return Employee.objects.create(user=user, **validated_data)


class EmployeeUpdateSerializer(serializers.ModelSerializer):
    user = UserUpdateSerializer()

    class Meta:
        model = Employee
        fields = ["id", "first_name", "last_name", "user"]

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})

        if user_data:
            UserUpdateSerializer().update(instance.user, user_data)

        return super().update(instance, validated_data)


class CategorySerializer(serializers.ModelSerializer):
    total_books = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "total_books"]


class AuthorSerializer(serializers.ModelSerializer):
    total_books = serializers.IntegerField(read_only=True)

    class Meta:
        model = Author
        fields = [
            "id",
            "first_name",
            "last_name",
            "bio",
            "image",
            "total_books",
        ]


class ReviewSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ["id", "reader", "description", "date"]

    def create(self, validated_data):
        user_id = self.context["user_id"]
        book_id = self.context["book_id"]

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        if not reader:
            raise serializers.ValidationError({"detail": "Reader does not exist!"})

        review, _ = Review.objects.update_or_create(
            reader_id=reader.id,
            book_id=book_id,
            defaults=validated_data,
        )

        return review


class BookSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ["id", "title", "image", "price"]


class BookListSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True)
    category = CategorySerializer()
    is_favorite = serializers.BooleanField(default=False)
    average_rating = serializers.DecimalField(max_digits=2, decimal_places=1)

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "description",
            "number_of_pages",
            "publisher",
            "publication_date",
            "category",
            "authors",
            "loan_quantity",
            "sell_quantity",
            "language",
            "isbn10",
            "isbn13",
            "edition",
            "image",
            "downloadable",
            "price",
            "average_rating",
            "is_favorite",
        ]


class BookRetrieveSerializer(BookListSerializer):
    reviews = ReviewSerializer(many=True)

    class Meta(BookListSerializer.Meta):
        model = Book
        fields = BookListSerializer.Meta.fields + ["reviews"]


class BookSerializer(serializers.ModelSerializer):
    authors = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Author.objects.all()
    )

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "description",
            "number_of_pages",
            "publisher",
            "publication_date",
            "category",
            "authors",
            "loan_quantity",
            "sell_quantity",
            "language",
            "isbn10",
            "isbn13",
            "edition",
            "image",
            "file",
            "downloadable",
            "price",
        ]

    def validate_authors(self, value):
        if not value:
            raise serializers.ValidationError("This field is required.")

        return value

    def validate(self, data):
        if not self.instance and not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        return data


class FavoriteCreateSerializer(serializers.Serializer):
    def save(self, **kwargs):
        user_id = self.context.get("user_id")
        book_id = self.context.get("book_id")

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        favorite, _ = Favorite.objects.get_or_create(
            reader_id=reader.id, book_id=book_id
        )

        return favorite


class RateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rate
        fields = ["id", "rate_value"]

    def create(self, validated_data):
        user_id = self.context.get("user_id")
        book_id = self.context.get("book_id")

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        rate, _ = Rate.objects.update_or_create(
            reader_id=reader.id,
            book_id=book_id,
            defaults=validated_data,
        )

        return rate


class LoanSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer()
    book = BookSimpleSerializer()

    class Meta:
        model = Loan
        fields = [
            "id",
            "reader",
            "book",
            "register_date",
            "check_out_date",
            "due_date",
            "check_in_date",
            "status",
        ]


class LoanCreateSerializer(serializers.ModelSerializer):
    reader = serializers.PrimaryKeyRelatedField(
        queryset=Reader.objects.select_related("membership").all()
    )

    class Meta:
        model = Loan
        fields = ["id", "reader", "book"]

    def get_fields(self):
        fields = super().get_fields()
        user = self.context.get("user")

        if not user.is_staff:
            fields["reader"].read_only = True

        return fields

    def validate(self, data):
        reader = data.get("reader")
        book = data["book"]

        if not reader:
            reader = Reader.objects.select_related("membership").get(
                user=self.context["user"],
            )

            data["reader"] = reader

        if not book.has_copies_for_loan():
            raise serializers.ValidationError(
                {"detail": "There is no copy to loan."},
            )

        if reader.has_unpaid_fines():
            raise serializers.ValidationError(
                {"detail": "This reader has fines that must be paid first."}
            )

        if reader.has_active_loan_for_book(book):
            raise serializers.ValidationError(
                {"detail": "This reader has already an active loan for this book."}
            )

        if reader.has_active_reservation_for_book(book):
            raise serializers.ValidationError(
                {
                    "detail": "This reader has already an active reservation for this book."
                }
            )

        if reader.exceeds_loans_limit():
            raise serializers.ValidationError(
                {
                    "detail": "This reader has reached the max number of active loans and reservations."
                },
            )

        return data

    @transaction.atomic
    def create(self, validated_data):
        book: Book = validated_data["book"]

        book.decrement_loan_quantity()

        return super().create(validated_data)


class LoanUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = ["due_date"]

    def validate_due_date(self, due_date):
        if not due_date:
            raise serializers.ValidationError("This field is required.")

        if self.instance.due_date and due_date < self.instance.due_date:
            raise serializers.ValidationError(
                "The new due date should be greater than the current due date."
            )

        return due_date

    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.CHECKED_OUT:
            raise serializers.ValidationError(
                {"detail": "The loan should be checked out."}
            )

        return data


class LoanCancelSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending loans can be canceled."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.cancel()

        reservation = (
            Reservation.objects.filter(
                book_id=loan.book.id,
                status=Reservation.ReservationStatus.PENDING,
            )
            .order_by("reserve_date")
            .first()
        )

        if reservation:
            reservation.ready()
        else:
            loan.book.increment_loan_quantity()

        return loan


class LoanCheckOutSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending loans can be checked out."}
            )

        return data

    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.check_out()

        return loan


class LoanCheckInSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.CHECKED_OUT:
            raise serializers.ValidationError(
                {"detail": "Only checked out loans can be checked in."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.check_in()

        if loan.is_overdue():
            fine_amount = (
                loan.check_in_date - loan.due_date
            ).days * loan.reader.membership.fine_rate

            Fine.objects.create(loan=loan, amount=fine_amount)

        reservation = (
            Reservation.objects.filter(
                book_id=loan.book.id,
                status=Reservation.ReservationStatus.PENDING,
            )
            .order_by("reserve_date")
            .first()
        )

        if reservation:
            reservation.ready()
        else:
            loan.book.increment_loan_quantity()

        return loan


class ReservationSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer()
    book = BookSimpleSerializer()

    class Meta:
        model = Reservation
        fields = ["id", "reader", "book", "reserve_date", "ready_date", "status"]


class ReservationCreateSerializer(serializers.ModelSerializer):
    reader = serializers.PrimaryKeyRelatedField(
        queryset=Reader.objects.select_related("membership").all()
    )

    class Meta:
        model = Reservation
        fields = ["id", "reader", "book"]

    def get_fields(self):
        fields = super().get_fields()
        user = self.context.get("user")

        if not user.is_staff:
            fields["reader"].read_only = True

        return fields

    def validate(self, data):
        reader = data.get("reader")
        book = data["book"]

        if not reader:
            reader = Reader.objects.select_related("membership").get(
                user=self.context["user"],
            )

            data["reader"] = reader

        if book.has_copies_for_loan():
            raise serializers.ValidationError(
                {"detail": "There are available copies to loan."},
            )

        if reader.has_unpaid_fines():
            raise serializers.ValidationError(
                {"detail": "This reader has fines that must be paid first."}
            )

        if reader.has_active_loan_for_book(book):
            raise serializers.ValidationError(
                {"detail": "This reader has already an active loan for this book."}
            )

        if reader.has_active_reservation_for_book(book):
            raise serializers.ValidationError(
                {
                    "detail": "This reader has already an active reservation for this book."
                }
            )

        if reader.exceeds_loans_limit():
            raise serializers.ValidationError(
                {
                    "detail": "This reader has reached the max number of active loans and reservations."
                },
            )

        return data


class ReservationCancelSerializer(serializers.Serializer):
    def validate(self, data):
        if not self.instance.is_active():
            raise serializers.ValidationError(
                {"detail": "Only pending or ready reservations can be canceled."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        reservation: Reservation = self.instance
        old_status = reservation.status

        reservation.cancel()

        if old_status == Reservation.ReservationStatus.READY:
            oldest_pending_reservation = (
                Reservation.objects.filter(
                    book_id=reservation.book.id,
                    status=Reservation.ReservationStatus.PENDING,
                )
                .order_by("reserve_date")
                .first()
            )

            if oldest_pending_reservation:
                oldest_pending_reservation.ready()
            else:
                reservation.book.increment_loan_quantity()

        return reservation


class ReservationAcceptSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Reservation.ReservationStatus.READY:
            raise serializers.ValidationError(
                {"detail": "Only ready reservations can be accepted."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        reservation: Reservation = self.instance

        reservation.accept()

        Loan.objects.create(reader=reservation.reader, book=reservation.book)

        return reservation


class FineSerializer(serializers.ModelSerializer):
    loan = LoanSerializer()

    class Meta:
        model = Fine
        fields = ["id", "amount", "payment_date", "loan"]


class FinePaySerializer(serializers.Serializer):
    def validate(self, data):
        fine: Fine = self.instance

        if fine.payment_date:
            raise serializers.ValidationError(
                {"detail": "This fine has already been paid."}
            )

        reader = fine.loan.reader

        if reader.wallet < fine.amount:
            raise serializers.ValidationError(
                {"detail": "This reader does not have enough credit."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        fine: Fine = self.instance
        reader = fine.loan.reader

        reader.wallet -= fine.amount
        reader.save(update_fields=["wallet"])

        fine.payment_date = timezone.now()
        fine.save(update_fields=["payment_date"])

        return fine


class CartItemSerializer(serializers.ModelSerializer):
    book = BookSimpleSerializer()
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ["id", "book", "quantity", "total_cost"]

    def get_total_cost(self, cart_item: CartItem):
        return cart_item.quantity * cart_item.book.price


class CartItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = ["id", "book", "quantity"]

    def validate(self, data):
        sell_quantity = data["book"].sell_quantity

        if sell_quantity < data["quantity"]:
            raise serializers.ValidationError(
                {"quantity": f"There are only {sell_quantity} copies to buy."}
            )

        return data

    def create(self, validated_data):
        cart_id = self.context["cart_id"]
        book = validated_data.pop("book")

        cart_item, _ = CartItem.objects.update_or_create(
            cart_id=cart_id,
            book=book,
            defaults=validated_data,
        )

        return cart_item


class CartItemUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = ["id", "quantity"]

    def validate(self, data):
        sell_quantity = self.instance.book.sell_quantity

        if sell_quantity < data["quantity"]:
            raise serializers.ValidationError(
                {"quantity": f"There are only {sell_quantity} copies to buy."}
            )

        return data


class CartSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    items = CartItemSerializer(many=True, read_only=True)
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "items", "total_cost"]

    def get_total_cost(self, cart: Cart):
        return sum(
            cart_item.quantity * cart_item.book.price for cart_item in cart.items.all()
        )


class OrderItemSerializer(serializers.ModelSerializer):
    book = BookSimpleSerializer()
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["id", "book", "quantity", "unit_price", "total_cost"]

    def get_total_cost(self, order_item: OrderItem):
        return order_item.quantity * order_item.unit_price


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    reader = ReaderSimpleSerializer()
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["id", "placed_at", "status", "reader", "items", "total_cost"]

    def get_total_cost(self, order: Order):
        return sum(
            order_item.unit_price * order_item.quantity
            for order_item in order.items.all()
        )


class OrderCreateSerializer(serializers.ModelSerializer):
    cart_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Order
        fields = ["id", "reader", "cart_id"]

    def get_fields(self):
        fields = super().get_fields()
        user = self.context.get("user")

        if not user.is_staff:
            fields["reader"].read_only = True

        return fields

    def validate_cart_id(self, cart_id):
        if not Cart.objects.filter(pk=cart_id).exists():
            raise serializers.ValidationError("No cart with the given ID was found.")

        if CartItem.objects.filter(cart_id=cart_id).count() == 0:
            raise serializers.ValidationError("This cart is empty.")

        return cart_id

    def validate(self, data):
        user = self.context["user"]
        reader = data.get("reader") or Reader.objects.get(user=user)

        cart_items = (
            CartItem.objects.select_related("book")
            .filter(cart_id=data["cart_id"])
            .all()
        )
        total_cost = sum(item.book.price * item.quantity for item in cart_items)

        if reader.wallet < total_cost:
            raise serializers.ValidationError(
                {"detail": "There is no enough credit to place this order."}
            )

        data["reader"] = reader
        data["total_cost"] = total_cost
        data["cart_items"] = cart_items

        return data

    @transaction.atomic
    def create(self, validated_data):
        reader: Reader = validated_data["reader"]
        cart_id = validated_data["cart_id"]
        cart_items: list[CartItem] = validated_data["cart_items"]
        total_cost = validated_data["total_cost"]

        order = Order.objects.create(reader=reader)

        order_items = []
        books = []

        for cart_item in cart_items:
            order_item = OrderItem(
                order=order,
                book=cart_item.book,
                unit_price=cart_item.book.price,
                quantity=cart_item.quantity,
            )

            book = order_item.book
            book.sell_quantity -= cart_item.quantity

            order_items.append(order_item)
            books.append(book)

        OrderItem.objects.bulk_create(order_items)
        Book.objects.bulk_update(books, ["sell_quantity"])

        Cart.objects.filter(pk=cart_id).delete()

        ### update related cart items
        CartItem.objects.filter(book__in=books, book__sell_quantity=0).delete()

        book_quantity_subquery = Subquery(
            Book.objects.filter(pk=OuterRef("book_id")).values("sell_quantity")[:1]
        )

        CartItem.objects.filter(
            book__in=books,
            quantity__gt=book_quantity_subquery,
        ).update(quantity=book_quantity_subquery)

        reader.wallet -= total_cost
        reader.save()

        return order


class OrderCompleteSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Order.OrderStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending orders can be completed."}
            )

        return data

    def save(self, **kwargs):
        order: Order = self.instance

        order.complete()

        return order


class OrderCancelSerializer(serializers.Serializer):
    def validate(self, data):
        order: Order = self.instance
        reader = order.reader

        if order.status != Order.OrderStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending orders can be canceled."}
            )

        elapsed_days = (timezone.now().date() - order.placed_at.date()).days

        if elapsed_days >= reader.membership.cancel_expiration_limit:
            raise serializers.ValidationError(
                {"detail": "This action is expired for this order."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        order: Order = self.instance
        reader = order.reader

        order.cancel()

        order_items: list[OrderItem] = order.items.all()

        reader.wallet += sum(
            order_item.unit_price * order_item.quantity for order_item in order_items
        )
        reader.save()

        books = []

        for order_item in order_items:
            library_item = order_item.book
            library_item.sell_quantity += order_item.quantity

            books.append(library_item)

        Book.objects.bulk_update(books, ["sell_quantity"])

        return order


class RequestSerializer(serializers.ModelSerializer):
    total_votes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Request
        fields = [
            "id",
            "title",
            "reader",
            "isbn10",
            "isbn13",
            "description",
            "status",
            "total_votes",
        ]
        read_only_fields = ["reader", "status"]

    def validate(self, data):
        if not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        return data

    def create(self, validated_data):
        user = self.context["user"]

        reader = Reader.objects.filter(user=user).first()

        return Request.objects.create(reader=reader, **validated_data)


class RequestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ["id", "title", "isbn10", "isbn13", "description"]

    def validate(self, data):
        if not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be updated"},
            )

        return data


class RequestUpdateStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ["id", "status"]

    def validate(self, data):
        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be changed"},
            )

        return data


class RequestVoteSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Request.RequestStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending requests can be voted for"},
            )

        return data

    def save(self, **kwargs):
        request = self.instance
        user = self.context["user"]

        reader = Reader.objects.filter(user=user).first()

        Vote.objects.get_or_create(request=request, reader=reader)
