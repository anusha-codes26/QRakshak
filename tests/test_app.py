"""End-to-end checks for the six QRakshak demo cases."""

from io import BytesIO
import unittest

from PIL import Image
import qrcode

from app import app, REPORTS


def qr_png(payload: str) -> bytes:
    stream = BytesIO()
    qrcode.make(payload).save(stream, format="PNG")
    return stream.getvalue()


class QRakshakTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        REPORTS.clear()

    def upload(self, name: str, data: bytes, content_type: str = "image/png"):
        return self.client.post("/api/check", data={"file": (BytesIO(data), name, content_type)}, content_type="multipart/form-data")

    def test_valid_looking_upi_matches_fictional_trusted_record(self):
        payload = "upi://pay?pa=canteen-demo%40qraakshak.test&pn=Campus%20Canteen%20Demo&am=120.00&cu=INR"
        response = self.upload("canteen.png", qr_png(payload))
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["payment"]["kind"], "upi_payment")
        self.assertEqual(data["payment"]["parameters"]["pa"], "canteen-demo@qraakshak.test")
        self.assertEqual(data["assessment"]["level"], "green")
        self.assertIn("fictional", data["assessment"]["record_match"]["name"].lower())

    def test_missing_payee_id_returns_red_with_reason(self):
        response = self.upload("incomplete.png", qr_png("upi://pay?pn=Demo&am=50.00&cu=INR"))
        data = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["assessment"]["level"], "red")
        self.assertTrue(any("pa field is missing" in check["detail"] for check in data["assessment"]["checks"]))

    def test_duplicate_payment_destination_is_flagged(self):
        payload = "upi://pay?pa=first-demo%40qraakshak.test&pa=second-demo%40qraakshak.test&pn=Demo&am=1.00&cu=INR"
        data = self.upload("duplicate.png", qr_png(payload)).get_json()
        self.assertEqual(data["assessment"]["level"], "red")
        self.assertTrue(any(check["label"] == "Payment parameters" for check in data["assessment"]["checks"]))

    def test_fictional_suspicious_record_returns_red(self):
        payload = "upi://pay?pa=unverified-stall%40qraakshak.test&pn=Unverified%20Stall%20Demo&am=250.00&cu=INR"
        data = self.upload("flagged.png", qr_png(payload)).get_json()
        self.assertEqual(data["assessment"]["level"], "red")
        self.assertEqual(data["assessment"]["record_match"]["type"], "suspicious")

    def test_non_upi_qr_is_identified_as_other_content(self):
        data = self.upload("website.png", qr_png("https://example.com/menu")).get_json()
        self.assertEqual(data["payment"]["kind"], "other")
        self.assertEqual(data["assessment"]["level"], "yellow")
        self.assertIn("does not open", data["assessment"]["guidance"])

    def test_ordinary_image_without_qr_is_rejected_as_unreadable(self):
        stream = BytesIO()
        Image.new("RGB", (320, 200), "white").save(stream, format="PNG")
        response = self.upload("ordinary.png", stream.getvalue())
        self.assertEqual(response.status_code, 422)
        self.assertIn("No readable QR code", response.get_json()["error"])

    def test_invalid_file_extension_is_rejected(self):
        response = self.upload("notes.txt", b"not an image", "text/plain")
        self.assertEqual(response.status_code, 415)

    def test_community_report_only_enters_temporary_demo_queue(self):
        response = self.client.post("/api/reports", json={"upi_id": "report-demo@example.test", "reason": "Payee name did not match the printed shop name."})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(REPORTS), 1)
        self.assertIn("local demonstration", response.get_json()["message"])

    def test_jpeg_qr_image_is_supported(self):
        image = qrcode.make("upi://pay?pa=canteen-demo%40qraakshak.test&pn=Demo&am=5.00&cu=INR").convert("RGB")
        stream = BytesIO()
        image.save(stream, format="JPEG", quality=92)
        response = self.upload("canteen.jpg", stream.getvalue(), "image/jpeg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["assessment"]["level"], "green")

    def test_file_over_five_megabytes_is_rejected(self):
        response = self.upload("large.png", b"x" * (5 * 1024 * 1024 + 1))
        self.assertEqual(response.status_code, 413)

    def test_home_page_has_project_sections_and_security_headers(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"QRakshak", response.data)
        self.assertIn(b"WHAT COULD COME NEXT", response.data)
        self.assertIn(b"Vendor collaboration", response.data)
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")


if __name__ == "__main__":
    unittest.main()
