import hmac
import hashlib
import time
import uuid
import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from accounts.models import PartnerProfile

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def active_partner(db):
    user = User.objects.create_user(username="testpartner", password="password123")
    partner = PartnerProfile.objects.create(
        user=user,
        company_name="Test Partner Corp",
        api_key_id="test_key_id_12345",
        api_secret_key="test_secret_key_54321",
        tier="BASIC",
        is_active=True
    )
    return partner

def generate_hmac_headers(api_key_id, secret_key, path, body="", timestamp=None, nonce=None):
    if timestamp is None:
        timestamp = int(time.time())
    if nonce is None:
        nonce = str(uuid.uuid4())
        
    message = f"{api_key_id}:{timestamp}:{nonce}:{path}:{body}"
    signature = hmac.new(
        secret_key.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return {
        'HTTP_X_API_KEY_ID': api_key_id,
        'HTTP_X_TIMESTAMP': str(timestamp),
        'HTTP_X_NONCE': nonce,
        'HTTP_X_SIGNATURE': signature,
    }

@pytest.mark.django_db
def test_hmac_authentication_success(api_client, active_partner):
    """Test that a valid HMAC signature successfully authenticates the request."""
    url = reverse('api_management:company-list')
    headers = generate_hmac_headers(
        active_partner.api_key_id,
        active_partner.api_secret_key,
        url
    )
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_200_OK

@pytest.mark.django_db
def test_hmac_authentication_missing_headers(api_client):
    """Test that requests lacking the required headers are blocked (if DRF defaults require auth)."""
    url = reverse('api_management:company-list')
    
    # Missing all HMAC headers
    response = api_client.get(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    
    # Partially missing headers
    headers = {'HTTP_X_API_KEY_ID': 'some_key'}
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "Missing required HMAC authentication headers" in response.data['detail']

@pytest.mark.django_db
def test_hmac_authentication_expired_timestamp(api_client, active_partner):
    """Test that requests older than 5 minutes are rejected."""
    url = reverse('api_management:company-list')
    expired_time = int(time.time()) - 360  # 6 minutes ago
    headers = generate_hmac_headers(
        active_partner.api_key_id,
        active_partner.api_secret_key,
        url,
        timestamp=expired_time
    )
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "Request timestamp expired" in response.data['detail']

@pytest.mark.django_db
def test_hmac_authentication_invalid_signature(api_client, active_partner):
    """Test that requests with an incorrect signature are rejected."""
    url = reverse('api_management:company-list')
    headers = generate_hmac_headers(
        active_partner.api_key_id,
        active_partner.api_secret_key,
        url
    )
    # Corrupt the signature header
    headers['HTTP_X_SIGNATURE'] = 'corrupted_signature_hash_value'
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "Invalid signature" in response.data['detail']

@pytest.mark.django_db
def test_hmac_authentication_replay_attack(api_client, active_partner):
    """Test that re-using the same nonce in the valid window is detected and blocked."""
    url = reverse('api_management:company-list')
    nonce = str(uuid.uuid4())
    timestamp = int(time.time())
    
    headers = generate_hmac_headers(
        active_partner.api_key_id,
        active_partner.api_secret_key,
        url,
        timestamp=timestamp,
        nonce=nonce
    )
    
    # First request should succeed
    response1 = api_client.get(url, **headers)
    assert response1.status_code == status.HTTP_200_OK
    
    # Second request with identical nonce should fail
    response2 = api_client.get(url, **headers)
    assert response2.status_code == status.HTTP_403_FORBIDDEN
    assert "Replay attack detected" in response2.data['detail']
