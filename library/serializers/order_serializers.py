from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework import serializers
from library.models import Order, OrderItem, Book, Cart, CartItem, Reader
from .book_serializers import BookSimpleSerializer
from .reader_serializers import ReaderSimpleSerializer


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
