"""A toy URL slug generator with bugs to fix."""


def slugify(text, max_length=50):
    """Convert text to a URL slug."""
    s = text.lower()
    s = s.replace(" ", "-")
    return s[:max_length]
