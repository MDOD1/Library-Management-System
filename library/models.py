from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from uuid import uuid4
from .validators import validate_isbn10, validate_isbn13, validate_rate_value_step

# Create your models here.


class Membership(models.Model):
    name = models.CharField(max_length=30, unique=True)
    max_loans = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    max_loan_duration = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )
    fine_rate = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    cancel_expiration_limit = models.PositiveSmallIntegerField()
    default = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Reader(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    membership = models.ForeignKey(
        Membership,
        on_delete=models.PROTECT,
        related_name="readers",
    )
    wallet = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0),
        ],
    )

    def exceeds_loans_limit(self):
        total = (
            self.loans.filter(
                status__in=[
                    Loan.LoanStatus.PENDING,
                    Loan.LoanStatus.CHECKED_OUT,
                ]
            ).count()
            + self.reservations.filter(
                status__in=[
                    Reservation.ReservationStatus.PENDING,
                    Reservation.ReservationStatus.READY,
                ]
            ).count()
        )

        return total > self.membership.max_loans

    def has_active_loan_for_book(self, book):
        return self.loans.filter(
            book=book,
            status__in=[
                Loan.LoanStatus.PENDING,
                Loan.LoanStatus.CHECKED_OUT,
            ],
        ).exists()

    def has_active_reservation_for_book(self, book):
        return self.reservations.filter(
            book=book,
            status__in=[
                Reservation.ReservationStatus.PENDING,
                Reservation.ReservationStatus.READY,
            ],
        ).exists()

    def has_unpaid_fines(self):
        return Fine.objects.filter(
            loan__reader=self,
            payment_date__isnull=True,
        ).exists()


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)


class Author(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    bio = models.TextField()
    image = models.ImageField(
        upload_to="library/authors/images",
        null=True,
        blank=True,
    )


class Book(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    number_of_pages = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    publication_date = models.DateField()
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="books",
    )
    authors = models.ManyToManyField(
        Author,
        through="BookAuthor",
        related_name="books",
    )
    publisher = models.CharField(max_length=50)
    loan_quantity = models.PositiveSmallIntegerField()
    sell_quantity = models.PositiveSmallIntegerField()
    language = models.CharField(max_length=50)
    isbn10 = models.CharField(
        max_length=10,
        validators=[validate_isbn10],
        blank=True,
        null=True,
    )
    isbn13 = models.CharField(
        max_length=13,
        validators=[validate_isbn13],
        blank=True,
        null=True,
    )
    edition = models.CharField(max_length=50)
    image = models.ImageField(upload_to="library/books/images")
    file = models.FileField(upload_to="library/books/files")
    downloadable = models.BooleanField()
    price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )

    def has_copies_for_loan(self):
        return self.loan_quantity > 0

    def has_copies_for_sell(self):
        return self.sell_quantity > 0

    def decrement_loan_quantity(self):
        if self.loan_quantity <= 0:
            raise ValidationError("No copies available to loan.")

        self.loan_quantity -= 1
        self.save(update_fields=["loan_quantity"])

    def increment_loan_quantity(self):
        self.loan_quantity += 1
        self.save(update_fields=["loan_quantity"])


class BookAuthor(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    author = models.ForeignKey(Author, on_delete=models.CASCADE)

    class Meta:
        unique_together = [["author", "book"]]


class Review(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    description = models.TextField()
    date = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]


class Rate(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="rates",
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="rates",
    )
    rate_value = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(5.0),
            validate_rate_value_step,
        ],
    )

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]


class Favorite(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="favorites",
    )

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]


class Reservation(models.Model):
    class ReservationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        READY = "ready", "Ready"
        EXPIRED = "expired", "Expired"
        DONE = "done", "Done"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="reservations",
    )

    reserve_date = models.DateTimeField(auto_now_add=True)
    ready_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=ReservationStatus.choices,
        default=ReservationStatus.PENDING,
    )

    def ready(self):
        self.status = self.ReservationStatus.READY
        self.ready_date = timezone.now()

        self.save(update_fields=["status", "ready_date"])

    def cancel(self):
        self.status = self.ReservationStatus.CANCELLED
        self.save(update_fields=["status"])

    def accept(self):
        self.status = self.ReservationStatus.DONE
        self.save(update_fields=["status"])

    def is_active(self):
        return self.status in [
            self.ReservationStatus.PENDING,
            self.ReservationStatus.READY,
        ]


class Loan(models.Model):
    class LoanStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CHECKED_OUT = "checked out", "Checked out"
        CHECKED_IN = "checked in", "Checked in"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="loans",
    )
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="loans",
    )

    register_date = models.DateField(auto_now_add=True)
    check_out_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    check_in_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=LoanStatus.choices,
        default=LoanStatus.PENDING,
    )

    def cancel(self):
        self.status = self.LoanStatus.CANCELLED
        self.save(update_fields=["status"])

    def check_out(self):
        self.status = self.LoanStatus.CHECKED_OUT
        self.check_out_date = timezone.now().date()

        self.due_date = self.check_out_date + timedelta(
            days=self.reader.membership.max_loan_duration
        )

        self.save(update_fields=["status", "check_out_date", "due_date"])

    def check_in(self):
        self.status = self.LoanStatus.CHECKED_IN
        self.check_in_date = timezone.now().date()

        self.save(update_fields=["status", "check_in_date"])

    def is_overdue(self):
        return self.check_in_date and self.check_in_date > self.due_date

    def is_active(self):
        return self.status in [self.LoanStatus.CHECKED_OUT, self.LoanStatus.PENDING]


class Fine(models.Model):
    loan = models.OneToOneField(
        Loan,
        on_delete=models.CASCADE,
    )
    amount = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    payment_date = models.DateTimeField(null=True, blank=True)


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    created_at = models.DateTimeField(auto_now_add=True)


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    quantity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )

    class Meta:
        unique_together = [
            ["cart", "book"],
        ]


class Order(models.Model):
    class OrderStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CANCELLED = "cancelled", "Cancelled"
        DONE = "done", "Done"

    reader = models.ForeignKey(
        Reader,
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
        Book,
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


class Request(models.Model):
    class RequestStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        REJECTED = "rejected", "Rejected"
        ACCEPTED = "accepted", "Accepted"

    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="requests",
    )
    title = models.CharField(max_length=255)
    isbn10 = models.CharField(
        max_length=10,
        validators=[validate_isbn10],
        blank=True,
        null=True,
    )
    isbn13 = models.CharField(
        max_length=13,
        validators=[validate_isbn13],
        blank=True,
        null=True,
    )
    description = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
    )


class Vote(models.Model):
    reader = models.ForeignKey(
        Reader,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    request = models.ForeignKey(
        Request,
        on_delete=models.CASCADE,
        related_name="votes",
    )

    class Meta:
        unique_together = [
            ["reader", "request"],
        ]
