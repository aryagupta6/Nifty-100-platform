import hmac
import hashlib
import secrets
import time
from django.core.cache import cache
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from accounts.models import PartnerProfile

class HMACAuthentication(BaseAuthentication):
    def authenticate(self, request):
        api_key_id = request.META.get('HTTP_X_API_KEY_ID')
        timestamp_str = request.META.get('HTTP_X_TIMESTAMP')
        nonce = request.META.get('HTTP_X_NONCE')
        signature = request.META.get('HTTP_X_SIGNATURE')
        
        # If none of the HMAC headers are present, let other auth backends handle it (e.g. SessionAuth)
        if not any([api_key_id, timestamp_str, nonce, signature]):
            return None
            
        # If some but not all headers are present, raise error
        if not all([api_key_id, timestamp_str, nonce, signature]):
            raise AuthenticationFailed("Missing required HMAC authentication headers: X-API-Key-ID, X-Timestamp, X-Nonce, X-Signature.")
            
        # 1. Fetch Partner
        try:
            partner = PartnerProfile.objects.select_related('user').get(api_key_id=api_key_id, is_active=True)
        except PartnerProfile.DoesNotExist:
            raise AuthenticationFailed("Invalid or inactive API Key ID.")
            
        # 2. Check Timestamp (5 minutes window)
        try:
            request_time = int(timestamp_str)
        except ValueError:
            raise AuthenticationFailed("Invalid timestamp format. Must be Unix epoch integer.")
            
        current_time = int(time.time())
        if abs(current_time - request_time) > 300:
            raise AuthenticationFailed("Request timestamp expired or server clock skew too large (must be within 5 minutes).")
            
        # 3. Check Nonce in Redis to prevent replay attacks
        nonce_key = f"nonce:{api_key_id}:{nonce}"
        try:
            is_new_nonce = cache.add(nonce_key, "1", timeout=300)
            if not is_new_nonce:
                raise AuthenticationFailed("Replay attack detected: Nonce has already been used.")
        except AuthenticationFailed:
            raise
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Redis cache connection failed during nonce check: {e}. Replay protection bypassed.")

            
        # 4. Verify Signature
        # Read body. Note: request.body is safe to read multiple times in Django/DRF
        try:
            body_bytes = request.body
            body_str = body_bytes.decode('utf-8')
        except Exception:
            body_str = ""
            
        message = f"{api_key_id}:{timestamp_str}:{nonce}:{request.path}:{body_str}"
        
        expected_sig = hmac.new(
            partner.api_secret_key.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        if not secrets.compare_digest(expected_sig, signature):
            raise AuthenticationFailed("Invalid signature.")
            
        # Return authenticated user and partner profile as auth object
        return (partner.user, partner)
