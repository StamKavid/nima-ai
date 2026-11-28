"""Readable fields are display-only; source numeric tokens and downloads stay exact."""

import hashlib

import pytest

from nima.views.readable import readable_templates, record_id


def test_selected_record_preserves_numeric_tokens_greek_nested_fields_and_source_order() -> None:
    raw = (
        '{"content":[{"id":900719925474099312345,"amount":123.4500,'
        '"scientific":1e+40,"negative":-0,"name":"Ελλάδα",'
        '"parties":[{"tax":"001234567"}],"missing":null,"flag":false,'
        '"empty":"","items":[],"object":{}},{"id":"OTHER_RECORD"}]}'
    ).encode()
    digest = hashlib.sha256(raw).hexdigest()
    html = readable_templates(((digest, raw),), {(digest, "/content/0")})
    assert f'id="{record_id(digest, "/content/0")}"' in html
    for value in ("900719925474099312345", "123.4500", "1e+40", "-0", "Ελλάδα", "001234567"):
        assert value in html
    assert "OTHER_RECORD" not in html and "false" in html and "null" in html
    assert html.index("id</dt>") < html.index("amount</dt>") < html.index("name</dt>")
    assert "1 item" in html and "Empty array" in html and "Empty object" in html
    assert "Empty string" in html
    other = readable_templates(((digest, raw),), {(digest, "/content/1")})
    assert "OTHER_RECORD" in other and "900719925474099312345" not in other


def test_hostile_fields_and_rfc6901_pointer_are_only_escaped_text() -> None:
    raw = b'{"a/b":{"~key":{"</script><img src=x>":"<svg onload=alert(1)>"}}}'
    html = readable_templates((("a" * 64, raw),), {("a" * 64, "/a~1b/~0key")})
    assert "&lt;/script&gt;&lt;img src=x&gt;" in html
    assert "&lt;svg onload=alert(1)&gt;" in html
    assert "<img" not in html and "<svg" not in html


@pytest.mark.parametrize(
    ("raw", "pointer"),
    [
        (b"not JSON", "/content/0"),
        (b'{"x":NaN}', "/x"),
        (b'{"x":1,"x":2}', "/x"),
        (b'{"x":1}', "/missing"),
        (b'{"x":1}', "/x/y"),
        (b'{"x":[]}', "/x/1"),
        (b'{"x":[]}', "/x/-1"),
        (b'{"x":[]}', "/x/00"),
        (b'{"x":1}', "x"),
        (b'{"x":1}', "/~2"),
        (b'{"x":"\xff"}', "/x"),
        (b'{"x":' + b"[" * 40 + b"1" + b"]" * 40 + b"}", "/x"),
        (b"[" * 1500 + b"1" + b"]" * 1500, "/0"),
    ],
)
def test_unsupported_display_is_visible_and_does_not_hide_exact_source(
    raw: bytes, pointer: str
) -> None:
    html = readable_templates((("b" * 64, raw),), {("b" * 64, pointer)})
    assert "Readable fields unavailable" in html and "exact source response" in html


def test_surrogate_is_displayed_safely_and_unused_originals_are_not_parsed() -> None:
    originals = (("a" * 64, b'{"x":"\\ud800"}'), ("b" * 64, b"not JSON"))
    html = readable_templates(originals, {("a" * 64, "/x")})
    assert "\\ud800" in html and "unavailable" not in html
    html.encode()
