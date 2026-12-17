# QRakshak — Your QR Bodyguard

HackRush 2026 cybersecurity track project by Aryaverse. This local prototype decodes real PNG/JPG QR images, extracts UPI fields, runs transparent rules, and displays a green, yellow, or red result.

## What the proposal says

The 10-page deck describes:

- The problem: blind QR scanning on campuses, payment risk beyond campuses, and counterfeit QR stickers replacing genuine codes.
- Four innovations: one-click upload, smart QR decoding, risk checks against trusted and suspicious records, and a three-level alert system.
- The proposed stack: HTML/CSS, Python, Jupyter Notebook for experiments, and Canva as a design reference.
- Audience rollout: IGDTUW students, then other DU colleges, then UPI users across India.
- Future scope: advanced fraud detection, vendor collaboration, and community reporting.

The supplied project brief separately asks to show OTP auto-detection as a future idea. It is marked in the site as an addition from that brief, not as a feature from the deck.

## Run locally

Use Python 3.10 or newer.

```bash
cd outputs/QRakshak
python -m venv .venv
```

Activate the environment:

```powershell
.venv\Scripts\Activate.ps1
```

Install the listed packages and start the local app:

```bash
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in a browser. The server binds only to localhost and uploads are decoded in memory; image files are not written to disk. Stop the server with Ctrl+C.

To run the automated tests:

```bash
python -m unittest discover -s tests -v
```

## Demo samples

The scanner includes generated examples for a fictional trusted record, missing payee data, a fictional suspicious record, non-UPI website content, and an ordinary image without a QR. These are produced on demand by `/api/demo/` and are not real recipients. The trusted and suspicious example IDs use the reserved `.test` namespace.

## How the checks work

- `qr_decoder.py` validates PNG/JPEG image bytes and uses OpenCV's QR detector to decode the image.
- `upi_extractor.py` recognizes only `upi://pay` URIs and extracts payee ID/name, amount, currency, and selected additional fields. Other content stays identified as other content.
- `verification.py` checks whether a payee ID has a UPI-ID-like shape, whether optional fields are present and well formed, and whether the exact ID appears in the fictional in-memory demo records.
- `app.py` connects the browser interface to those modules and provides the temporary local community-report demonstration.
- `static/` contains the responsive HTML companion styling and browser interactions. No QR content is automatically opened, and the site cannot initiate a payment.

## Reading a result

- **Green:** no warning was found in the listed checks, including a match to a fictional trusted sample. This is not proof a real recipient is safe.
- **Yellow:** content needs manual review, is not UPI payment data, or has no match in the demo records.
- **Red:** the payee field is missing/malformed, the amount or currency is malformed, or the ID matches a fictional suspicious sample.

There is no live bank, UPI network, merchant, identity, sticker-history, or external community-report check. A successful QR decode never means “safe.” The demo report queue is held in memory only and disappears when the process stops.

## Dependencies

- Flask: local web server and JSON routes.
- OpenCV (headless): QR image decoding without a desktop GUI.
- NumPy: image byte array passed to OpenCV.
- Pillow: verify image type and dimensions, and generate an ordinary-image demo.
- qrcode: generate fictional QR samples for the live walkthrough and tests.

`notebooks/qrakshak_experiments.ipynb` provides a small in-memory decode/verification experiment for Jupyter.
