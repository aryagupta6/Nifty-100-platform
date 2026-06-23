import pytest
import time
import uuid
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from accounts.models import PartnerProfile
from companies.models import DimCompany, DimYear, FactProfitLoss, FactBalanceSheet, FactCashFlow, FactMlScores

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def partner(db):
    user = User.objects.create_user(username="endpointpartner", password="password123")
    return PartnerProfile.objects.create(
        user=user,
        company_name="Endpoint Partner Corp",
        api_key_id="endpoint_key",
        api_secret_key="endpoint_secret",
        tier="BASIC",
        is_active=True
    )

@pytest.fixture
def populated_db(db):
    # 1. Create company
    tcs = DimCompany.objects.create(
        symbol="TCS",
        company_name="Tata Consultancy Services",
        sector="IT",
        face_value=1.00,
        book_value=300.00
    )
    
    # 2. Create year
    year_40 = DimYear.objects.create(
        year_id=40,
        year_label="Mar 2024",
        fiscal_year=2024,
        quarter="Q4",
        is_ttm=False,
        is_half_year=False,
        sort_order=202403
    )
    
    # 3. Create Profit & Loss
    FactProfitLoss.objects.create(
        symbol=tcs,
        year=year_40,
        sales=240893.00,
        expenses=180000.00,
        operating_profit=60893.00,
        opm_pct=0.2528,
        net_profit=45000.00
    )
    
    # 4. Create Balance Sheet
    FactBalanceSheet.objects.create(
        symbol=tcs,
        year=year_40,
        total_assets=150000.00,
        debt_to_equity=0.05
    )
    
    # 5. Create ML Score
    import datetime
    FactMlScores.objects.create(
        symbol=tcs,
        computed_at=datetime.datetime.now(),
        overall_score=88.50,
        profitability_score=90.00,
        growth_score=85.00,
        leverage_score=95.00,
        cashflow_score=80.00,
        dividend_score=75.00,
        trend_score=80.00,
        health_label="EXCELLENT"
    )
    
    return tcs

def generate_hmac_headers(api_key_id, secret_key, path, body=""):
    import hmac
    import hashlib
    timestamp = int(time.time())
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
def test_company_list_endpoint(api_client, partner, populated_db):
    """Test retrieving the company list returns our seeded company."""
    url = reverse('api_management:company-list')
    headers = generate_hmac_headers(partner.api_key_id, partner.api_secret_key, url)
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]['symbol'] == "TCS"
    assert response.data[0]['company_name'] == "Tata Consultancy Services"

@pytest.mark.django_db
def test_company_full_financials_endpoint(api_client, partner, populated_db):
    """Test retrieving full financials returns combined dimensions and facts."""
    url = reverse('api_management:company-full-financials', kwargs={'symbol': 'TCS'})
    headers = generate_hmac_headers(partner.api_key_id, partner.api_secret_key, url)
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.data['company']['symbol'] == "TCS"
    assert len(response.data['profit_loss']) == 1
    assert float(response.data['profit_loss'][0]['sales']) == 240893.00
    assert float(response.data['balance_sheet'][0]['debt_to_equity']) == 0.05
    assert len(response.data['ml_scores']) == 1
    assert float(response.data['ml_scores'][0]['overall_score']) == 88.50

@pytest.mark.django_db
def test_screener_endpoint(api_client, partner, populated_db):
    """Test screening filters correctly find matching companies."""
    url = reverse('api_management:screener')
    
    # Test match
    headers = generate_hmac_headers(partner.api_key_id, partner.api_secret_key, url)
    response = api_client.get(url + "?sector=IT&min_sales=200000", **headers)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    
    # Test no match
    headers_no_match = generate_hmac_headers(partner.api_key_id, partner.api_secret_key, url)
    response_no_match = api_client.get(url + "?sector=Banking", **headers_no_match)
    assert response_no_match.status_code == status.HTTP_200_OK
    assert len(response_no_match.data) == 0

@pytest.mark.django_db
def test_scores_endpoint(api_client, partner, populated_db):
    """Test retrieving ML scores returns latest scored record."""
    url = reverse('api_management:latest-scores')
    headers = generate_hmac_headers(partner.api_key_id, partner.api_secret_key, url)
    response = api_client.get(url, **headers)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]['symbol'] == "TCS"
    assert float(response.data[0]['overall_score']) == 88.50
    assert response.data[0]['company_name'] == "Tata Consultancy Services"
