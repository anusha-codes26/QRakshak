"""QRakshak local prototype: Flask API and static demo site."""

from __future__ import annotations

from io import BytesIO
import re
from typing import Any

from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, ImageDraw
import qrcode

from qr_decoder import ImageValidationError, NoQRCodeError, decode_qr
from upi_extractor import extract_payment_data
from verification import assess_payment

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024  # Allow multipart form overhead.
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
REPORTS: list[dict[str, str]] = []  # In-memory demo queue; cleared when the server stops.

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
app.config["MAX_QR_TEXT_LENGTH"] = 4096


@app.get("/")
def home():
    return render_template("index.html")


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


@app.post("/api/check")
def check_qr():
    upload = request.files.get("file")
    if not upload or not upload.filename:
        return jsonify(error="Choose a QR image to check."), 400
    if _extension(upload.filename) not in ALLOWED_EXTENSIONS:
        return jsonify(error="Use a PNG, JPG, or JPEG image."), 415

    raw = upload.stream.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        return jsonify(error="That image is larger than the 5 MB limit."), 413
    try:
        decoded = decode_qr(raw)
    except ImageValidationError as exc:
        return jsonify(error=str(exc)), 400
    except NoQRCodeError as exc:
        return jsonify(error=str(exc)), 422

    if len(decoded.encode("utf-8")) > app.config["MAX_QR_TEXT_LENGTH"]:
        return jsonify(error="The decoded QR content is too long to inspect safely."), 422

    payment = extract_payment_data(decoded)
    assessment = assess_payment(payment)
    return jsonify({"decoded": decoded, "payment": payment, "assessment": assessment})


@app.get("/api/demo/<scenario>.png")
def demo_qr(scenario: str):
    """Generate fictional QR images on demand; no sample images or payment details are stored."""
    payloads = {
        "trusted": "upi://pay?pa=canteen-demo%40qraakshak.test&pn=Campus%20Canteen%20Demo&am=120.00&cu=INR&tn=Fictional%20sample",
        "incomplete": "upi://pay?pn=Unlisted%20Merchant%20Demo&am=50.00&cu=INR",
        "suspicious": "upi://pay?pa=unverified-stall%40qraakshak.test&pn=Unverified%20Stall%20Demo&am=250.00&cu=INR&tn=Fictional%20sample",
        "non-upi": "https://example.com/campus-menu",
    }
    if scenario == "ordinary":
        image = Image.new("RGB", (420, 260), "#e8eef5")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((30, 30, 390, 230), radius=22, fill="#ffffff", outline="#a8b9cc", width=3)
        draw.text((70, 105), "Ordinary image - no QR", fill="#25374c")
    elif scenario in payloads:
        image = qrcode.make(payloads[scenario])
    else:
        return jsonify(error="Unknown demo sample."), 404

    stream = BytesIO()
    image.save(stream, format="PNG")
    stream.seek(0)
    return send_file(stream, mimetype="image/png", download_name=f"qraakshak-{scenario}.png")


@app.post("/api/reports")
def community_report():
    body: dict[str, Any] = request.get_json(silent=True) or {}
    address = str(body.get("upi_id", "")).strip()
    reason = str(body.get("reason", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}@[A-Za-z0-9][A-Za-z0-9.-]{1,49}", address):
        return jsonify(error="Enter a UPI ID in the form name@provider."), 400
    if len(reason) < 8 or len(reason) > 240:
        return jsonify(error="Add a short reason between 8 and 240 characters."), 400

    report = {"upi_id": address[:160], "reason": reason[:240]}
    REPORTS.append(report)
    if len(REPORTS) > 50:
        del REPORTS[:-50]
    return jsonify({"message": "Added to the local demonstration review queue.", "reference": f"QR-{len(REPORTS):04d}"}), 201


@app.errorhandler(413)
def too_large(_error):
    return jsonify(error="That image is larger than the 5 MB limit."), 413


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'"
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
