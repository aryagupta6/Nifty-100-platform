import pytest
import time
import uuid
from unittest.mock import patch
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from accounts.models import PartnerProfile
from api_management.throttling import PartnerTierThrottle

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def basic_partner(db):
    user = User.objects.create_user(username="basicpartner", password="password123")
    return PartnerProfile.objects.create(
        user=user,
        company_name="Basic Partner Corp",
        api_key_id="basic_key_id",
        api_secret_key="basic_secret_key",
        tier="BASIC",
        is_active=True
    )

@pytest.fixture
def pro_partner(db):
    user = User.objects.create_user(username="propartner", password="password123")
    return PartnerProfile.objects.create(
        user=user,
        company_name="Pro Partner Corp",
        api_key_id="pro_key_id",
        api_secret_key="pro_secret_key",
        tier="PRO",
        is_active=True
    )

def generate_hmac_headers(api_key_id, secret_key, path, body=""):
    timestamp = int(time.time())
    nonce = str(uuid.uuid4())
    message = f"{api_key_id}:{timestamp}:{nonce}:{path}:{body}"
    signature = hmac_new(secret_key, message)
    return {
        'HTTP_X_API_KEY_ID': api_key_id,
        'HTTP_X_TIMESTAMP': str(timestamp),
        'HTTP_X_NONCE': nonce,
        'HTTP_X_SIGNATURE': signature,
    }

def hmac_new(secret_key, message):
    import hmac
    import hashlib
    return hmac.new(
        secret_key.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

@pytest.mark.django_db
def test_rate_limiting_basic_tier(api_client, basic_partner):
    """Test that rate limiting enforces thresholds on BASIC tier partners."""
    url = reverse('api_management:company-list')
    
    # Temporarily override throttle limits to small values for testing: 2 requests per hour
    custom_limits = {
        'BASIC': (2, 5),
        'PRO': (10, 20),
    }
    
    with patch.object(PartnerTierThrottle, 'LIMITS', custom_limits):
        # Request 1: Should pass
        headers1 = generate_hmac_headers(basic_partner.api_key_id, basic_partner.api_secret_key, url)
        response1 = api_client.get(url, **headers1)
        assert response1.status_code == status.HTTP_200_OK
        
        # Request 2: Should pass
        headers2 = generate_hmac_headers(basic_partner.api_key_id, basic_partner.api_secret_key, url)
        response2 = api_client.get(url, **headers2)
        assert response2.status_code == status.HTTP_200_OK
        
        # Request 3: Should get throttled (exceeds hourly limit of 2)
        headers3 = generate_hmac_headers(basic_partner.api_key_id, basic_partner.api_secret_key, url)
        response3 = api_client.get(url, **headers3)
        assert response3.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert "Request allowed" not in response3.data

@pytest.mark.django_db
def test_rate_limiting_pro_tier_higher_limit(api_client, pro_partner):
    """Test that PRO tier partners are allowed more requests than BASIC partners."""
    url = reverse('api_management:company-list')
    
    # Custom low limits
    custom_limits = {
        'BASIC': (2, 5),
        'PRO': (5, 10),
    }
    
    with patch.object(PartnerTierThrottle, 'LIMITS', custom_limits):
        # Send 4 requests for PRO partner (which exceeds BASIC limit of 2, but within PRO limit of 5)
        for i in range(4):
            headers = generate_hmac_headers(pro_partner.api_key_id, pro_partner.api_secret_key, url)
            response = api_client.get(url, **headers)
            assert response.status_code == status.HTTP_200_OK
