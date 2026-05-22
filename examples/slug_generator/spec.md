# Fix the slug generator

`slugify(text, max_length=50)` converts a string into a URL-safe slug. The current implementation has multiple bugs.

The corrected function must:

1. Lowercase the text.
2. Strip every character that isn't `a-z`, `0-9`, or hyphen — replace runs of disallowed chars with a single hyphen.
3. Collapse runs of multiple hyphens into a single hyphen.
4. Strip leading and trailing hyphens from the result.
5. Normalize Unicode accents (e.g. `café` → `cafe`, `naïve` → `naive`). Use `unicodedata.normalize("NFKD", ...)` then drop combining marks.
6. Truncate to `max_length`, and don't leave a dangling trailing hyphen after truncation.
7. Return `""` for inputs that produce an empty slug.

Keep the function signature the same. Don't add new dependencies — use the standard library only.
