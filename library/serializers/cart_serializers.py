from rest_framework import serializers
from library.models import CartItem, Cart
from .book_serializers import BookSimpleSerializer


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
