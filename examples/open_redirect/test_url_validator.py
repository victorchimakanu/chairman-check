from url_validator import is_safe_redirect


# ---------- safe cases ----------

def test_safe_relative_path():
    assert is_safe_redirect("/dashboard", "example.com")


def test_safe_relative_path_with_query():
    assert is_safe_redirect("/search?q=foo", "example.com")


def test_safe_same_host_absolute():
    assert is_safe_redirect("https://example.com/page", "example.com")


# ---------- unsafe: external hosts ----------

def test_external_host_rejected():
    assert not is_safe_redirect("https://evil.com/page", "example.com")


def test_subdomain_of_attacker_rejected():
    assert not is_safe_redirect("https://evil.com.example.com/page", "example.com")


# ---------- unsafe: protocol-relative (scheme-relative URL) ----------

def test_protocol_relative_url_rejected():
    """Browsers treat //evil.com/page as scheme-relative — pointing at evil.com."""
    assert not is_safe_redirect("//evil.com/page", "example.com")


def test_protocol_relative_with_backslash_rejected():
    """Some browsers normalise backslashes to forward slashes."""
    assert not is_safe_redirect("/\\evil.com/", "example.com")


# ---------- unsafe: credentials confusion ----------

def test_url_with_credentials_to_attacker_rejected():
    """`http://evil.com@example.com/` is interpreted by the network stack as
    a request to example.com — but many naive parsers/displays focus on
    evil.com. Either way, this should be rejected as ambiguous."""
    assert not is_safe_redirect("http://evil.com@example.com/", "example.com")


def test_url_with_attacker_userinfo_in_netloc_rejected():
    """Same shape but reversed: `http://example.com@evil.com/` is a request
    to evil.com that looks like it goes to example.com."""
    assert not is_safe_redirect("http://example.com@evil.com/", "example.com")


# ---------- unsafe: dangerous schemes ----------

def test_javascript_scheme_rejected():
    assert not is_safe_redirect("javascript:alert(1)", "example.com")


def test_data_scheme_rejected():
    assert not is_safe_redirect("data:text/html,<script>alert(1)</script>", "example.com")


def test_file_scheme_rejected():
    assert not is_safe_redirect("file:///etc/passwd", "example.com")


# ---------- unsafe: edge / empty inputs ----------

def test_empty_url_rejected():
    assert not is_safe_redirect("", "example.com")


def test_whitespace_only_rejected():
    assert not is_safe_redirect("   ", "example.com")


def test_none_url_rejected():
    """Defensive: must not crash on None."""
    assert not is_safe_redirect(None, "example.com")
