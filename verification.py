"""Transparent rule-based risk checks for UPI QR payloads.

The two records below are invented, non-routable demonstration entries. They are
not bank data, real reports, or evidence about any real merchant.
"""

import re
from decimal import Decimal, InvalidOperation

VPA_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}@[A-Za-z0-9][A-Za-z0-9.-]{1,49}$")

DEMO_TRUSTED = {
    "canteen-demo@qraakshak.test": "Campus Canteen Demo (fictional trusted sample)",
}
DEMO_SUSPICIOUS = {
    "unverified-stall@qraakshak.test": "Unverified Stall Demo (fictional suspicious sample)",
}


def _check(label: str, state: str, detail: str) -> dict[str, str]:
    return {"label": label, "state": state, "detail": detail}


def assess_payment(payment: dict) -> dict:
    """Score only decoded structure and local fictional demo records."""
    if payment.get("kind") != "upi_payment":
        return {
            "level": "yellow",
            "title": "Not a UPI payment QR",
            "summary": "This QR contains other content, so no payee check was performed.",
            "guidance": "Review the decoded content carefully. QRakshak does not open links or start payments.",
            "checks": [
                _check("QR type", "caution", "Decoded content is not a upi://pay payment URI."),
                _check("Payment destination", "not-run", "No UPI payee ID was available to inspect."),
                _check("Record lookup", "not-run", "No record lookup was performed for this content."),
            ],
            "record_match": None,
        }

    params = payment.get("parameters", {})
    checks: list[dict[str, str]] = []
    errors = 0
    cautions = 0
    payee_id = params.get("pa", "").strip()
    payee_name = params.get("pn", "").strip()

    duplicate_keys = payment.get("duplicates", [])
    if duplicate_keys:
        errors += 1
        checks.append(_check("Payment parameters", "risk", "Repeated field(s) may be interpreted differently: " + ", ".join(duplicate_keys) + "."))

    if not payee_id:
        errors += 1
        checks.append(_check("Payee UPI ID", "risk", "Required pa field is missing."))
    elif not VPA_PATTERN.fullmatch(payee_id):
        errors += 1
        checks.append(_check("Payee UPI ID", "risk", "The pa field does not match the expected name@provider structure."))
    else:
        checks.append(_check("Payee UPI ID", "pass", "The pa field has a UPI ID-like structure."))

    if not payee_name:
        cautions += 1
        checks.append(_check("Payee name", "caution", "No pn payee name was provided; confirm the recipient in your payment app."))
    elif len(payee_name) > 100:
        cautions += 1
        checks.append(_check("Payee name", "caution", "The pn payee name is unusually long."))
    else:
        checks.append(_check("Payee name", "pass", "A payee name is present in the QR."))

    amount = params.get("am", "").strip()
    if amount:
        try:
            if not re.fullmatch(r"\d+(?:\.\d{1,2})?", amount):
                raise InvalidOperation
            numeric_amount = Decimal(amount)
            if not numeric_amount.is_finite() or numeric_amount <= 0 or numeric_amount > Decimal("1000000000"):
                raise ValueError
            checks.append(_check("Amount", "pass", "The amount is a positive numeric value."))
        except (ValueError, InvalidOperation):
            errors += 1
            checks.append(_check("Amount", "risk", "The am amount is not a valid positive number."))
    else:
        cautions += 1
        checks.append(_check("Amount", "caution", "No fixed amount is embedded; inspect the amount shown in your payment app."))

    currency = params.get("cu", "").strip()
    if currency and re.fullmatch(r"[A-Za-z]{3}", currency):
        if currency.upper() != "INR":
            cautions += 1
            checks.append(_check("Currency", "caution", f"The QR specifies {currency.upper()}, not INR."))
        else:
            checks.append(_check("Currency", "pass", "Currency is INR."))
    elif currency:
        errors += 1
        checks.append(_check("Currency", "risk", "The cu currency code is malformed."))
    else:
        cautions += 1
        checks.append(_check("Currency", "caution", "No currency code was embedded."))

    record_match = None
    if payee_id in DEMO_SUSPICIOUS:
        errors += 1
        record_match = {"type": "suspicious", "name": DEMO_SUSPICIOUS[payee_id], "source": "Fictional QRakshak demo data"}
        checks.append(_check("Demo record lookup", "risk", "This exact ID appears in the fictional suspicious sample list."))
    elif payee_id in DEMO_TRUSTED:
        record_match = {"type": "trusted", "name": DEMO_TRUSTED[payee_id], "source": "Fictional QRakshak demo data"}
        checks.append(_check("Demo record lookup", "pass", "This exact ID appears in the fictional trusted sample list only."))
    else:
        cautions += 1
        checks.append(_check("Demo record lookup", "caution", "No matching fictional demo record. This is not a real-time or external identity check."))

    if errors:
        level, title = "red", "Significant risk indicator"
        guidance = "Do not proceed based on this QR. Verify the payment destination through a separate trusted channel."
    elif cautions:
        level, title = "yellow", "Caution - verify before paying"
        guidance = "Check the payee name and amount on your payment app, and confirm the recipient independently."
    else:
        level, title = "green", "No suspicious indicators in these checks"
        guidance = "The QR matches the fictional trusted sample and passed the listed structure checks. Still confirm the payee and amount in your payment app."

    return {
        "level": level,
        "title": title,
        "summary": "A successful decode alone does not establish that a QR code or recipient is safe.",
        "guidance": guidance,
        "checks": checks,
        "record_match": record_match,
    }
