import io
import os
import tempfile
import unittest
from pathlib import Path

# Use a temporary database and upload directory for tests.
TEMP_DIR = tempfile.TemporaryDirectory()
os.environ["SECRET_KEY"] = "test-secret"
os.environ["ADMIN_PASSWORD_HASH"] = ""
import app as visitor_app

visitor_app.DB_PATH = Path(TEMP_DIR.name) / "test.db"
visitor_app.UPLOAD_DIR = Path(TEMP_DIR.name) / "uploads"
visitor_app.UPLOAD_DIR.mkdir()
visitor_app.init_db()
visitor_app.app.config["TESTING"] = True
client = visitor_app.app.test_client()


def tiny_png():
    # Valid 1x1 PNG image.
    import base64
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII="
    )


class VisitorMemoriesTests(unittest.TestCase):
    def test_home_page_loads(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Every visit has a story", response.data)

    def test_upload_requires_consent(self):
        response = client.post("/upload", data={
            "name": "Test Visitor", "email": "test@example.com",
            "photos": (io.BytesIO(tiny_png()), "test.png")
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"Please provide consent", response.data)

    def test_valid_upload_appears_in_slides_api(self):
        response = client.post("/upload", data={
            "name": "Test Visitor", "email": "test@example.com", "consent": "yes",
            "photos": (io.BytesIO(tiny_png()), "test.png")
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        slides = client.get("/api/slides").get_json()
        self.assertEqual(len(slides), 1)
        self.assertEqual(slides[0]["name"], "Test Visitor")

    def test_returning_visitor_reuses_profile(self):
        client.post("/upload", data={
            "name": "Test Visitor", "email": "test@example.com", "consent": "yes",
            "photos": (io.BytesIO(tiny_png()), "second.png")
        }, content_type="multipart/form-data", follow_redirects=True)
        with visitor_app.get_db() as db:
            count = db.execute("SELECT COUNT(*) FROM visitors WHERE email = ?",
                                ("test@example.com",)).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
