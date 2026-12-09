
import re


def normalize_year(value) -> int:
    """
    Normalize a financial year to its ending calendar year.

    Examples:
        2024       -> 2024
        "FY 2024"  -> 2024
        "2023-24"  -> 2024
        "2024-25"  -> 2025
    """
    if value is None:
        raise ValueError("Year cannot be empty")

    if isinstance(value, float) and value.is_integer():
        value = int(value)

    text = str(value).strip().upper()
    text = re.sub(r"^FY\s*", "", text)

    if re.fullmatch(r"\d{4}", text):
        year = int(text)
        if 1900 <= year <= 2100:
            return year
        raise ValueError(f"Invalid year: {value}")

    match = re.fullmatch(r"(\d{4})-(\d{2}|\d{4})", text)

    if match:
        start = int(match.group(1))
        ending = int(match.group(2))

        expected_end = start + 1

        if ending < 100:
            ending = (start // 100) * 100 + ending
            if ending < start:
                ending += 100

        if ending == expected_end:
            return ending

    raise ValueError(f"Unsupported financial year: {value}")


def normalize_ticker(value) -> str:
    """
    Standardize ticker symbols.

    Removes whitespace, converts to uppercase,
    and strips common Indian exchange suffixes.
    """
    if value is None:
        raise ValueError("Ticker cannot be empty")

    ticker = re.sub(r"\s+", "", str(value)).upper()

    if not ticker:
        raise ValueError("Ticker cannot be empty")

    ticker = re.sub(r"\.(NS|BO)$", "", ticker)

    return ticker
