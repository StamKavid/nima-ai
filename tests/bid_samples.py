"""An invented tender, notice and company for the bid tests; no real buyer or bidder is named."""

import json
from collections.abc import Mapping
from typing import Any

REFERENCE = "26PROC000000001"
TITLE = "Προμήθεια λογισμικού <δοκιμή>"

TERMS = (
    """2.2.2 Εγγύηση συμμετοχής
2.2.2.1. Κατατίθεται εγγυητική επιστολή συμμετοχής, ποσού χιλίων ευρώ (1.000,00 €).
2.2.4 Καταλληλότητα άσκησης επαγγελματικής δραστηριότητας
Οι οικονομικοί φορείς απαιτείται να είναι εγγεγραμμένοι στο Επιμελητήριο.
2.2.5 Οικονομική και χρηματοοικονομική επάρκεια
Δεν απαιτείται.
2.2.6 Τεχνική και επαγγελματική ικανότητα
Οι οικονομικοί φορείς απαιτείται:
α) να έχουν εκτελέσει επιτυχώς τρεις (3) συμβάσεις
συναφείς με το αντικείμενο.
β) να διαθέτουν ομάδα έργου.
2.2.7 Πρότυπα διασφάλισης ποιότητας
• EN ISO 9001:2015 ή ισοδύναμο.
• ISO/IEC 27001:2022 ή ισοδύναμο.
• ISO 14001:2015 ή ισοδύναμο.""",
    """2.2.9.2 Αποδεικτικά μέσα
Προσκομίζεται απόσπασμα ποινικού μητρώου και φορολογική ενημερότητα.
2.4.3.1 Δικαιολογητικά Συμμετοχής
Περιλαμβάνουν με ποινή αποκλεισμού:
α) το ΕΕΕΣ και τη συνοδευτική υπεύθυνη δήλωση,
β) την εγγύηση συμμετοχής.
2.4.3.2 Τεχνική προσφορά
Υποβάλλονται επί ποινή απόρριψης τα Φύλλα Συμμόρφωσης του Παραρτήματος ΙΙ.
2.4.4 Περιεχόμενα Φακέλου «Οικονομική Προσφορά» / Τρόπος σύνταξης
Η τιμή δίνεται σε ευρώ.
2.4.5 Χρόνος ισχύος των προσφορών
Οι προσφορές ισχύουν για έξι (6) μήνες από την επομένη της προθεσμίας.""",
)


def notice(**changes: object) -> dict[str, Any]:
    return {
        "referenceNumber": REFERENCE,
        "title": TITLE,
        "noticeType": {"key": "2", "value": "Διακήρυξη"},
        "typeOfProcedure": {"key": "1", "value": "Ανοικτή"},
        "organization": {"key": "1", "value": "Δήμος Παραδείγματος"},
        "finalSubmissionDate": "2027-01-15T14:00:00",
        "totalCostWithoutVAT": 50000.5,
        "cancelled": False,
        "nutsCodes": [{"nutsCode": {"key": "EL52", "value": "Κεντρική Μακεδονία"}}],
        "objectDetails": [
            {
                "shortDescription": "Άδειες χρήσης",
                "quantity": 2.5,
                "type": {"key": "1", "value": "Τεμάχια"},
                "costWithoutVAT": 50000.5,
                "cpvs": [{"key": "48000000-8", "value": "Πακέτα λογισμικού"}],
            }
        ],
    } | changes


def page(*notices: object, last: bool = True, total: int | None = None) -> bytes:
    count = len(notices) if total is None else total
    return json.dumps({"content": list(notices), "last": last, "totalElements": count}).encode()


def company(**changes: object) -> bytes:
    profile: dict[str, object] = {
        "version": "nima-company-profile-v1",
        "name": "ΕΠΙΝΟΗΜΕΝΗ & ΣΙΑ ΙΚΕ",
        "email": "info@example.com",
        "documents": [
            {"type": "chamber", "title": "Βεβαίωση επιμελητηρίου"},
            {"type": "iso_9001", "title": "Παλιό ISO 9001", "valid_until": "2026-12-31"},
            {"type": "iso_9001", "title": "Νέο ISO 9001", "valid_until": "2028-01-31"},
            {"type": "iso_27001", "title": "ISO 27001", "valid_until": "2027-01-14"},
        ],
        "contracts": [
            {"title": "Παλιό έργο", "client": "Δήμος Α", "year": 2025, "cpv": "90000000-7"},
            {
                "title": "Συναφές έργο",
                "client": "Δήμος Β",
                "year": 2024,
                "amount": "80000",
                "cpv": "48000000-8",
            },
        ],
    }
    return json.dumps(profile | changes).encode()


def pdf(
    texts: tuple[str, ...],
    font: str = "Arial",
    stored: Mapping[str, str] | None = None,
    widths: Mapping[str, int] | None = None,
) -> bytes:
    """A small PDF whose Greek text is readable without embedding a font.

    `stored` gives the letters whose text differs from what is drawn; `widths` are per 1000.
    """
    stored = stored or {}
    ranges = "".join(f"<{ord(a):04x}> <{ord(b):04x}> " for a, b in stored.items())
    wrong = f"{len(stored)} beginbfchar {ranges}endbfchar ".encode() if stored else b""
    drawn = " ".join(f"{ord(letter)}[{width}]" for letter, width in (widths or {}).items())
    cmap = (
        b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap "
        b"/CMapName /U def /CMapType 2 def 1 begincodespacerange <0000> <FFFF> "
        b"endcodespacerange 1 beginbfrange <0000> <FFFF> <0000> endbfrange "
        + wrong
        + b"endcmap end end"
    )
    count = len(texts)
    kids = " ".join(f"{6 + 2 * number} 0 R" for number in range(count))
    objects = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        f"<</Type/Pages/Count {count}/Kids[{kids}]>>".encode(),
        f"<</Type/Font/Subtype/Type0/BaseFont/{font}/Encoding/Identity-H".encode()
        + b"/DescendantFonts[4 0 R]/ToUnicode 5 0 R>>",
        f"<</Type/Font/Subtype/CIDFontType2/BaseFont/{font}/DW 500/W[{drawn}]".encode()
        + b"/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)/Supplement 0>>>>",
        b"<</Length %d>>stream\n%s\nendstream" % (len(cmap), cmap),
    ]
    for number, text in enumerate(texts):
        shown = " ".join(
            f"<{line.encode('utf-16-be').hex()}> Tj 0 -14 Td" for line in text.splitlines()
        )
        content = f"BT /F 9 Tf 40 800 Td {shown} ET".encode()
        objects += [
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 842]/Resources<</Font<</F 3 0 R>>>>"
            b"/Contents %d 0 R>>" % (7 + 2 * number),
            b"<</Length %d>>stream\n%s\nendstream" % (len(content), content),
        ]
    body, offsets = b"%PDF-1.7\n", []
    for number, item in enumerate(objects, 1):
        offsets.append(len(body))
        body += b"%d 0 obj\n%s\nendobj\n" % (number, item)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    size = len(objects) + 1
    return body + (
        b"xref\n0 %d\n0000000000 65535 f \n%strailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF"
        % (size, table, size, len(body))
    )
