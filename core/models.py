from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone
from safedelete.models import SafeDeleteModel
from safedelete.config import SOFT_DELETE_CASCADE
from .managers import UserManager


# Create your models here.
class User(AbstractBaseUser, PermissionsMixin, SafeDeleteModel):
    _safedelete_policy = SOFT_DELETE_CASCADE

    class UserGender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30)
    address = models.TextField()
    birth_date = models.DateField()
    gender = models.CharField(max_length=30, choices=UserGender.choices)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    objects = UserManager()

    def delete(self, force_policy=None, **kwargs):
        self.is_active = False
        self.save(update_fields=["is_active"])

        return super().delete(force_policy, **kwargs)

    def undelete(self, force_policy=None, **kwargs):
        self.is_active = True
        self.save(update_fields=["is_active"])

        return super().undelete(force_policy=force_policy, **kwargs)
