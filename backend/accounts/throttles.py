from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle


class AddressThrottle(SimpleRateThrottle):
    """Reads the visitor's address from the header our host sets, if it has one."""

    def get_ident(self, request):
        header = settings.CLIENT_IP_HEADER
        if header and request.headers.get(header):
            return request.headers[header].strip()
        return super().get_ident(request)

    def make_key(self, ident):
        # Hex keeps unusual characters out of the cache key.
        return self.cache_format % {"scope": self.scope, "ident": ident[:250].encode().hex()}


class LoginThrottle(AddressThrottle):
    """Limit attempts per username and address.

    Staff can share one internet address, so limiting by address alone would
    let one person's mistakes lock out everyone.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        data = request.data if isinstance(request.data, dict) else {}
        username = str(data.get("username", "")).strip().lower()[:150]
        return self.make_key(f"{self.get_ident(request)}:{username}")


class VisitorThrottle(AddressThrottle):
    """Limit changes made without a staff login. A whole lab may share one address."""

    scope = "visitor"

    def get_cache_key(self, request, view):
        if request.method != "POST" or getattr(request.user, "is_lab_staff", False):
            return None  # Not limited.
        return self.make_key(self.get_ident(request))
