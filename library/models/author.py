from django.db import models


class Author(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    bio = models.TextField()
    image = models.ImageField(
        upload_to="library/authors/images",
        null=True,
        blank=True,
    )
