from django.contrib.auth.models import User
from django.db import models

# Create your models here.

class UserProfile(models.Model):
    USER_TYPE_CHOICES = [
        ('WEB', 'Web'),
        ('MOBILE', 'Mobile/PDA'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='WEB')

    def __str__(self):
        return f"{self.user.username} - {self.user_type}"
