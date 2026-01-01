from django.db import models
from django.core.validators import MinValueValidator


class Order(models.Model):
    class OrderStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CANCELLED = "cancelled", "Cancelled"
        DONE = "done", "Done"

    reader = models.ForeignKey(
        "Reader",
        on_delete=models.PROTECT,
        related_name="orders",
    )
    placed_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=50,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
    )

    def complete(self):
        self.status = self.OrderStatus.DONE
        self.save(update_fields=["status"])

    def cancel(self):
        self.status = self.OrderStatus.CANCELLED
        self.save(update_fields=["status"])


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    book = models.ForeignKey(
        "Book",
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    quantity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    unit_price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
