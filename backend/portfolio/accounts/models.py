from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def get_by_natural_key(self, email):
        # Used by authenticate() (and so SimpleJWT's TokenObtainPairView):
        # makes email login case-insensitive.
        return self.get(email__iexact=email.strip())


class User(AbstractUser):
    """Custom user: logs in with email, and stores a gender."""

    class Gender(models.TextChoices):
        FEMALE = 'female', 'Female'
        MALE = 'male', 'Male'
        OTHER = 'other', 'Other'
        PREFER_NOT_TO_SAY = 'prefer_not_to_say', 'Prefer not to say'

    email = models.EmailField('email address', unique=True)
    # blank=True so `createsuperuser` still works; the register API requires it.
    gender = models.CharField(max_length=20, choices=Gender.choices, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    objects = UserManager()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email
