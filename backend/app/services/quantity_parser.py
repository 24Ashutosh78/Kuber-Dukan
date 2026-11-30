
import re
from dataclasses import dataclass, asdict

WORDS = {
    "ek": 1.0, "एक": 1.0,
    "do": 2.0, "दो": 2.0,
    "teen": 3.0, "तीन": 3.0,
    "char": 4.0, "chaar": 4.0, "चार": 4.0,
    "paanch": 5.0, "पांच": 5.0, "पाँच": 5.0,
    "chhe": 6.0, "छह": 6.0,
    "saat": 7.0, "सात": 7.0,
    "aath": 8.0, "आठ": 8.0,
    "nau": 9.0, "नौ": 9.0,
    "das": 10.0, "दस": 10.0,
    "dedh": 1.5, "डेढ़": 1.5,
    "dhai": 2.5, "ढाई": 2.5,
    "aadha": 0.5, "आधा": 0.5,
    "paav": 0.25, "pav": 0.25, "पाव": 0.25,
}

UNITS = {
    "kg": ["kg", "kgs", "kilo", "kilos", "kilogram",
           "kilograms", "किलो", "किलोग्राम"],
    "g": ["g", "gm", "gram", "grams", "ग्राम"],
    "l": ["l", "litre", "liter", "litres",
          "liters", "लीटर"],
    "ml": ["ml", "millilitre", "milliliter", "मिलीलीटर"],
    "unit": ["piece", "pieces", "pc", "pcs", "unit",
             "units", "item", "items", "packet", "packets",
             "sabun", "पैकेट", "पीस"],
}

UNIT_LOOKUP = {
    alias: unit
    for unit, aliases in UNITS.items()
    for alias in aliases
}


@dataclass
class Quantity:
    value: float
    unit: str
    normalized_value: float
    normalized_unit: str
    source_text: str

    def to_dict(self):
        return asdict(self)


def parse_quantity(text: str, default_unit: str = "unit"):
    if not text:
        return None

    number_pattern = (
        r"(?<![A-Za-z0-9_])("
        + "|".join(
            re.escape(w)
            for w in sorted(WORDS, key=len, reverse=True)
        )
        + r"|\d+(?:[.,]\d+)?)(?![A-Za-z0-9_])"
    )

    match = re.search(number_pattern, text, re.IGNORECASE)

    if not match:
        return None

    token = match.group(1).lower()

    if token in WORDS:
        value = WORDS[token]
    else:
        value = float(token.replace(",", "."))

    remaining = text[match.end():].strip().lower()

    unit = default_unit
    for alias in sorted(UNIT_LOOKUP, key=len, reverse=True):
        if re.match(
            r"^" + re.escape(alias) + r"(?![a-z])",
            remaining
        ):
            unit = UNIT_LOOKUP[alias]
            break

    normalized_value = value
    normalized_unit = unit

    if unit == "g":
        normalized_value = value / 1000
        normalized_unit = "kg"

    elif unit == "ml":
        normalized_value = value / 1000
        normalized_unit = "l"

    return Quantity(
        value=value,
        unit=unit,
        normalized_value=round(normalized_value, 4),
        normalized_unit=normalized_unit,
        source_text=text[match.start():match.end()]
        + (
            " " + next(
                (
                    a for a in sorted(
                        UNIT_LOOKUP, key=len, reverse=True
                    )
                    if re.match(
                        r"^" + re.escape(a) + r"(?![a-z])",
                        remaining
                    )
                ),
                ""
            )
            if unit != default_unit else ""
        )
    )


def extract_latest_quantity(
    text: str,
    default_unit: str = "unit"
):
    if not text or not text.strip():
        return {
            "quantity": None,
            "corrected": False,
            "previous_quantity": None
        }

    marker_pattern = (
        r"\bnahi\b|\bnahin\b|\bmatlab\b|"
        r"\bactually\b|\bno\b|नहीं|नहि"
    )

    markers = list(
        re.finditer(marker_pattern, text, re.IGNORECASE)
    )

    if markers:
        marker = markers[-1]

        previous_text = text[:marker.start()]
        corrected_text = text[marker.end():]

        previous = parse_quantity(
            previous_text, default_unit
        )
        latest = parse_quantity(
            corrected_text, default_unit
        )

        if latest:
            return {
                "quantity": latest.to_dict(),
                "corrected": True,
                "previous_quantity": (
                    previous.to_dict() if previous else None
                )
            }

    current = parse_quantity(text, default_unit)

    return {
        "quantity": current.to_dict() if current else None,
        "corrected": False,
        "previous_quantity": None
    }
