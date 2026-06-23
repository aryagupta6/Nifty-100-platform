import logging
from rest_framework.throttling import BaseThrottle
from rest_framework.exceptions import Throttled
from django_redis import get_redis_connection
from accounts.models import PartnerProfile

logger = logging.getLogger(__name__)

class PartnerTierThrottle(BaseThrottle):
    # Tier limits: (hour_limit, day_limit)
    LIMITS = {
        'BASIC': (100, 1000),
        'PRO': (3600, 50000),
        'ENTERPRISE': (60000, 100000000),  # Practically unlimited daily
    }

    def allow_request(self, request, view):
        # Retrieve the partner profile from request.auth (set by HMACAuthentication)
        partner = request.auth
        if not partner or not isinstance(partner, PartnerProfile):
            return True  # Bypass throttle for non-partner requests (e.g. Django admin or SessionAuth UI users)
            
        tier = partner.tier
        api_key_id = partner.api_key_id
        
        hour_limit, day_limit = self.LIMITS.get(tier, self.LIMITS['BASIC'])
        
        try:
            # Connect directly to Redis using django_redis connection pool
            conn = get_redis_connection("default")
            
            hour_key = f"throttle:{api_key_id}:hour"
            day_key = f"throttle:{api_key_id}:day"
            
            # Atomic increment for hourly bucket
            hour_count = conn.incr(hour_key)
            if hour_count == 1:
                conn.expire(hour_key, 3600)  # TTL of 1 hour
                
            if hour_count > hour_limit:
                logger.warning(f"Partner {api_key_id} exceeded hourly limit ({hour_count}/{hour_limit})")
                return False
                
            # Atomic increment for daily bucket
            day_count = conn.incr(day_key)
            if day_count == 1:
                conn.expire(day_key, 86400)  # TTL of 24 hours
                
            if day_count > day_limit:
                # Rollback hour count increment since the request is denied
                conn.decr(hour_key)
                logger.warning(f"Partner {api_key_id} exceeded daily limit ({day_count}/{day_limit})")
                return False
                
            return True
            
        except Exception as e:
            # Gracefully log Redis connection issues and allow the request to proceed in fallback
            logger.error(f"Redis throttling connection error: {e}. Throttling bypassed.")
            return True

    def wait(self):
        # Simple wait feedback (returning None for generic DRF rate exceeded response or a base estimate)
        return 60
