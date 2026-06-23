from django.db import models
from django.contrib.auth.models import User

class PartnerProfile(models.Model):
    TIER_CHOICES = [
        ('BASIC', 'Basic Tier'),
        ('PRO', 'Pro Tier'),
        ('ENTERPRISE', 'Enterprise Tier'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='partner_profile')
    company_name = models.CharField(max_length=255)
    api_key_id = models.CharField(max_length=64, unique=True)
    api_secret_key = models.CharField(max_length=128)  # Used for symmetric HMAC verification
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='BASIC')
    is_active = models.BooleanField(default=True)
    
    # Webhook fields
    webhook_url = models.URLField(blank=True, null=True)
    webhook_secret = models.CharField(max_length=128, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company_name} ({self.tier})"
