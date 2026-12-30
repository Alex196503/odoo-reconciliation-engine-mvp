from datetime import date, datetime
from decimal import Decimal


# Use these helpers to normalize Odoo values before passing records to the upserts.
def clean_str(value: object) -> str | None:
    """Trim an Odoo text value, mapping false, null, or blank text to None."""
    if value is False or value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"Expected a string, got {type(value).__name__}.")
    return value.strip() or None


def clean_date(value: object) -> date | None:
    """Convert an Odoo date or datetime value to a date; map false/null to None."""
    if value is False or value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value.strip()[:10])
    raise TypeError(f"Expected an ISO date string or date, got {type(value).__name__}.")


def clean_decimal(value: object) -> Decimal | None:
    """Convert an Odoo numeric value to Decimal; map false/null to None."""
    if value is False or value is None:
        return None
    if isinstance(value, bool):
        raise TypeError("Expected a numeric value, not a boolean.")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float, str)):
        return Decimal(str(value))
    raise TypeError(f"Expected a numeric value, got {type(value).__name__}.")


def extract_partner_id(value: object) -> int | None:
    """Extract a partner ID from an Odoo scalar or many-to-one value."""
    if value is False or value is None:
        return None
    if isinstance(value, list | tuple):
        return to_id(value[0]) if value else None
    if isinstance(value, dict):
        raw_id = value.get("id")
        return to_id(raw_id)
    return to_id(value)


def to_id(value: object) -> int | None:
    """Convert a scalar ID to int, preserving false/null as None."""
    if value is False or value is None:
        return None
    if isinstance(value, bool):
        raise TypeError("Expected an integer ID, not a boolean.")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value)
    raise TypeError(f"Expected an integer ID, got {type(value).__name__}.")
