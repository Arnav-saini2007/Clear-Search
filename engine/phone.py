import re
import phonenumbers
from phonenumbers import geocoder, carrier, number_type, PhoneNumberType

PHONE_RE = re.compile(r"\+?\d[\d\s().-]{8,16}\d")

def analyze_phone(raw: str, default_region: str | None = None) -> dict | None:
    try:
        p = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(p):
        return None
    return {
        "e164": phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164),
        "region": geocoder.description_for_number(p, "en"),
        "carrier": carrier.name_for_number(p, "en") or None,
        "type": PhoneNumberType.to_string(number_type(p)) if hasattr(PhoneNumberType, "to_string") else str(number_type(p)),
    }

def phones_in_text(text: str | None, region: str | None = None) -> list[str]:
    """Only used on text the person published themselves (bio, profile page)."""
    found = []
    for m in PHONE_RE.findall(text or ""):
        if (info := analyze_phone(m, region)):
            found.append(info["e164"])
    return list(dict.fromkeys(found))