"""Extract payment fields from a decoded UPI URI without opening it."""

from urllib.parse import parse_qs, urlsplit

RELEVANT_PARAMETERS = {
    "pa": "Payee UPI ID",
    "pn": "Payee name",
    "am": "Amount",
    "cu": "Currency",
    "tn": "Note",
    "mc": "Merchant category code",
    "tr": "Transaction reference",
    "tid": "Transaction ID",
    "mode": "Mode",
    "orgid": "Organization ID",
    "url": "Additional URL parameter",
}


def extract_payment_data(decoded: str) -> dict:
    """Return UPI fields when scheme and path identify a UPI payment URI."""
    candidate = decoded.strip()
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        parsed = None
    # In upi://pay?... the URI authority is "pay" and the path is empty.
    if not parsed or parsed.scheme.lower() != "upi" or parsed.netloc.lower() != "pay":
        return {"kind": "other", "fields": [], "parameters": {}, "raw": candidate}

    query = parse_qs(parsed.query, keep_blank_values=True)
    params = {key: values[0].strip() for key, values in query.items() if values}
    duplicates = [key for key, values in query.items() if len(values) > 1]
    fields = [
        {"key": key, "label": label, "value": params.get(key, "") or "Not provided"}
        for key, label in RELEVANT_PARAMETERS.items()
        if key in params or key in {"pa", "pn", "am", "cu"}
    ]
    return {"kind": "upi_payment", "fields": fields, "parameters": params, "duplicates": duplicates, "raw": candidate}
