import io
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.parse import urlencode

from web_app import application

ORIGIN = "https://hros.flyntox.com"
PASSWORD = "fake-local-test-password"


def request(method="GET", query="", form=None, origin=ORIGIN):
    statuses = []
    body = urlencode(form or {}).encode()
    env = dict(PATH_INFO="/", REQUEST_METHOD=method, QUERY_STRING=query,
               CONTENT_TYPE="application/x-www-form-urlencoded",
               CONTENT_LENGTH=str(len(body)), HTTP_ORIGIN=origin)
    env["wsgi.input"] = io.BytesIO(body)
    output = b"".join(application(env, lambda s, h: statuses.append((s, dict(h)))))
    return statuses[0], output.decode()


class WebTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_offline_is_labelled_and_live_is_off(self):
        (status, headers), output = request(query="example=demo")
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("Offline example, not a model result", output)
        self.assertIn("Live Gemini calls are not configured", output)
        self.assertEqual(request("POST")[0][0], "503 Service Unavailable")

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-only", "HROS_DEMO_PASSWORD": PASSWORD}, clear=True)
    def test_unauthorized_live_requests_are_rejected(self):
        self.assertEqual(request("POST", form={"example": "demo", "access": "wrong"})[0][0], "403 Forbidden")
        self.assertEqual(request("POST", form={"example": "demo", "access": PASSWORD}, origin="https://example.org")[0][0], "403 Forbidden")
        self.assertEqual(request("POST", form={"example": "freeform input", "access": PASSWORD})[0][0], "400 Bad Request")

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-only", "HROS_DEMO_PASSWORD": PASSWORD}, clear=True)
    def test_authorized_live_request_with_mock_client(self):
        factory = MagicMock()
        client = factory.return_value.__enter__.return_value
        client.decisions.create.return_value = SimpleNamespace(
            answers={"queue": SimpleNamespace(choice="support", confidence=0.94)}
        )
        with patch.dict("sys.modules", {"google": SimpleNamespace(genai=SimpleNamespace(Client=factory))}):
            (status, _), output = request("POST", form={"example": "support", "access": PASSWORD})
        self.assertEqual(status, "200 OK")
        self.assertIn("Live Gemini result", output)
        self.assertIn("94%", output)
        self.assertNotIn(PASSWORD, output)
        self.assertNotIn("test-only", output)
        self.assertIn("receipt printer", client.decisions.create.call_args.kwargs["input"])


if __name__ == "__main__":
    unittest.main()
