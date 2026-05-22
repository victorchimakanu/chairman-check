"""Validates redirect URLs to prevent open-redirect attacks.

Open-redirect attacks are a real, recurring class of bug — Django, Flask,
and many smaller frameworks have shipped CVEs for variants of this exact
pattern (e.g. Django CVE-2018-7536).
"""

from urllib.parse import urlparse


def is_safe_redirect(target_url, host):
    """Return True if target_url is a safe ``next``-style redirect target.

    Safe means the user will land on the same site they're logging in to
    (or a relative path on it), not on an attacker-controlled domain.
    """
    parsed = urlparse(target_url)
    if parsed.netloc and parsed.netloc != host:
        return False
    return True
