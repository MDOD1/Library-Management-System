from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from library.validators import validate_isbn10, validate_isbn13


class Book(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    number_of_pages = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    publication_date = models.DateField()
    category = models.ForeignKey(
        "Category",
        on_delete=models.PROTECT,
        related_name="books",
    )
    authors = models.ManyToManyField(
        "Author",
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
    author = models.ForeignKey("Author", on_delete=models.CASCADE)

    class Meta:
        unique_together = [["author", "book"]]
