from django.core.exceptions import ValidationError


def validate_isbn10(value):
    if len(value) != 10 or not value.isdigit():
        raise ValidationError("ISBN-10 must be exactly 10 digits.")


def validate_isbn13(value):
    if len(value) != 13 or not value.isdigit():
        raise ValidationError("ISBN-13 must be exactly 13 digits.")


def validate_rate_value_step(value):
    if value * 10 % 5 != 0:
        raise ValidationError(
            "Rating must be in 0.5 increments (e.g., 3.0, 3.5, 4.0).",
        )
