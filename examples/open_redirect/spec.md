# Fix the open-redirect validator

`url_validator.py` implements `is_safe_redirect(target_url, host)` — a function that decides whether a user-supplied "next URL" (used after login, password reset, OAuth callback, etc.) is safe to redirect to.

The current implementation is naive and lets several real-world attacks through. Open-redirect bugs of this exact shape have caused CVEs in Django, Flask, and many other frameworks.

## What the fix must catch

A URL is safe **only if** it sends the user to the same host they came from — either a relative path (`/dashboard`) or an absolute URL whose host exactly matches the `host` argument.

Reject every URL that could send the user to attacker-controlled content. In particular:

1. **External hosts** — `https://evil.com/page` when `host="example.com"`.
2. **Protocol-relative URLs** — `//evil.com/page` (browsers treat this as scheme-relative and follow it to evil.com).
3. **Backslash-prefixed paths** — `/\\evil.com/` (some browsers normalize `\` to `/`).
4. **URLs with user-info** — `http://evil.com@example.com/` and `http://example.com@evil.com/` (both ambiguous — reject).
5. **Dangerous schemes** — `javascript:`, `data:`, `file:`.
6. **Empty / whitespace-only / None inputs** — must return `False` and must not crash.

## Rules

- Keep the function signature the same: `is_safe_redirect(target_url, host)`.
- Use the Python standard library only.
- The accompanying `test_url_validator.py` defines the acceptance criteria.
