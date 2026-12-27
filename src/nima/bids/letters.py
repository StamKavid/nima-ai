"""Greek letters that Word 2007 stored as their neighbours when it saved Calibri as PDF.

The page looks right, but the text says "τθσ" for "της". Some letters even share one code: both
"κ" and "θ" are stored as "κ". They are still drawn at their own width, which tells them apart.
"""

import ctypes
import re
from collections.abc import Iterator
from typing import Any

# The library ships no type information.
import pypdfium2.raw as raw  # type: ignore[import-untyped]

# Letters seen before a mapping is trusted, and the share of them that are a final sigma inside
# a word. Sound Greek text has none.
MIN_LETTERS = 20
MIN_INNER_SIGMA_SHARE = 0.01
_FONT = "Calibri"
_NAME_SIZE = 128

_ALWAYS = {
    "ς": "σ",
    "σ": "ς",
    "ζ": "έ",
    "η": "ζ",
    "θ": "η",
    "ϋ": "΄",
}
# stored letter: (width in ems that divides them, the narrower letter, the wider letter)
_BY_WIDTH = {
    "ι": (0.40, "ι", "ή"),
    "κ": (0.50, "κ", "θ"),
    "φ": (0.60, "ύ", "φ"),
    "ϊ": (0.50, "ϊ", "ώ"),
    "Ζ": (0.55, "Ζ", "Έ"),
    "Η": (0.57, "Ζ", "Η"),
    "Θ": (0.64, "Η", "Θ"),
    "Ι": (0.50, "Ι", "Ή"),
    "Κ": (0.60, "Κ", "Θ"),
    "Λ": (0.40, "Ι", "Λ"),
    "Μ": (0.60, "Ί", "Μ"),
    "Π": (0.70, "Π", "Ό"),
    "Ρ": (0.57, "Ρ", "Π"),
    "\u03a2": (0.505, "Σ", "Ρ"),
    "Σ": (0.52, "Σ", "Τ"),
    "Τ": (0.52, "Τ", "Υ"),
    "Φ": (0.72, "Ύ", "Φ"),
}
# "ϋ" is stored as "χ" and is as wide in italics, but no Greek word has "οχπ": "προϋπολογισμός".
_DIAERESIS = re.compile(r"(?<=ο)χ(?=π)")


def right_letter(stored: str, width: float) -> str:
    """The letter that was drawn, from the one that was stored and its width in ems."""
    if stored in _BY_WIDTH:
        limit, narrow, wide = _BY_WIDTH[stored]
        return narrow if width < limit else wide
    return _ALWAYS.get(stored, stored)


Letter = tuple[str, str, float]  # as stored, its font, its width in ems


def _font(text_object: Any) -> str:
    name = ctypes.create_string_buffer(_NAME_SIZE)
    raw.FPDFFont_GetBaseFontName(raw.FPDFTextObj_GetFont(text_object), name, _NAME_SIZE)
    return name.value.decode("utf-8", "replace")


def _letters(page: Any) -> Iterator[Letter]:
    text = page.get_textpage()
    size, box, matrix = ctypes.c_float(), raw.FS_RECTF(), raw.FS_MATRIX()
    for index in range(text.count_chars()):
        letter = chr(raw.FPDFText_GetUnicode(text, index))
        text_object = raw.FPDFText_GetTextObject(text, index)
        # Spaces and line ends that PDFium adds belong to no object.
        if not text_object or not "\u0370" <= letter <= "\u03ff":
            yield letter, "", 0.0
            continue
        raw.FPDFTextObj_GetFontSize(text_object, size)
        raw.FPDFText_GetLooseCharBox(text, index, box)
        raw.FPDFText_GetMatrix(text, index, matrix)
        scale = size.value * matrix.a
        yield letter, _font(text_object), (box.right - box.left) / scale if scale > 0 else 0.0


def _wrong_fonts(pages: list[list[Letter]]) -> set[str]:
    letters: dict[str, int] = {}
    inner: dict[str, int] = {}
    for page in pages:
        for (letter, font, _), (after, _, _) in zip(page, [*page[1:], ("", "", 0.0)], strict=True):
            if _FONT in font:
                letters[font] = letters.get(font, 0) + 1
                inner[font] = inner.get(font, 0) + (letter == "ς" and after.isalpha())
    return {
        font
        for font, count in letters.items()
        if count >= MIN_LETTERS and inner[font] > count * MIN_INNER_SIGMA_SHARE
    }


def reread(document: Any) -> list[str]:
    """The text of each page, with the letters of the wrongly stored fonts put right."""
    pages = [list(_letters(page)) for page in document]
    wrong = _wrong_fonts(pages)
    texts = (
        "".join(
            right_letter(letter, width) if font in wrong and width else letter
            for letter, font, width in page
        )
        for page in pages
    )
    return [_DIAERESIS.sub("ϋ", text) for text in texts]
