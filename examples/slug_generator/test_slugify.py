from slugify import slugify


def test_basic_lowercase():
    assert slugify("Hello World") == "hello-world"


def test_strips_punctuation():
    assert slugify("Hello, World!") == "hello-world"


def test_collapses_multiple_spaces():
    assert slugify("Hello   World") == "hello-world"


def test_collapses_multiple_hyphens():
    assert slugify("Hello-- World") == "hello-world"


def test_strips_leading_trailing_hyphens():
    assert slugify("-- hello --") == "hello"


def test_unicode_accents():
    assert slugify("café") == "cafe"


def test_unicode_compound():
    assert slugify("naïve résumé") == "naive-resume"


def test_truncation_respects_max_length():
    result = slugify("a" * 100, max_length=50)
    assert len(result) <= 50


def test_truncation_does_not_end_in_hyphen():
    result = slugify("hello world foo bar baz", max_length=11)
    assert not result.endswith("-")


def test_empty_string():
    assert slugify("") == ""


def test_only_special_chars():
    assert slugify("!!!@@@") == ""
