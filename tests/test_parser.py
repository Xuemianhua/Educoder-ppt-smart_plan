"""parser 模块的单元测试：python -m unittest discover -s tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.parser import (  # noqa: E402
    headers_to_credentials,
    parse_classroom_url,
    parse_headers_text,
)

SAMPLE_URL = "https://www.educoder.net/classrooms/student/DEMO1234/smart_plan/demo5678/ppt_info/info?s=1"

SAMPLE_HEADERS = """GET /api/setting.json HTTP/1.1
Accept: application/json
Cookie: autologin_demo=demoauto; _educoder_session=demosession
Origin: https://www.educoder.net
Pc-Authorization: demosession
Referer: https://www.educoder.net/classrooms/student/DEMO1234/smart_plan/demo5678/ppt_info/info?s=1
User-Agent: Mozilla/5.0 demo
X-EDU-Signature: demosignature
X-EDU-Timestamp: 1700000000000
X-EDU-Type: pc
"""


class TestUrl(unittest.TestCase):
    def test_student_url(self):
        self.assertEqual(parse_classroom_url(SAMPLE_URL), ("DEMO1234", "demo5678"))

    def test_teacher_url(self):
        url = "https://www.educoder.net/classrooms/COURSE1/smart_plan/PLAN2/ppt_info/speaker"
        self.assertEqual(parse_classroom_url(url), ("COURSE1", "PLAN2"))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse_classroom_url("https://www.educoder.net/classrooms/student/DEMO1234")


class TestHeaders(unittest.TestCase):
    def test_plain_headers(self):
        h = parse_headers_text(SAMPLE_HEADERS)
        self.assertEqual(h["pc-authorization"], "demosession")
        self.assertEqual(h["x-edu-signature"], "demosignature")
        self.assertEqual(h["x-edu-timestamp"], "1700000000000")
        self.assertIn("_educoder_session=demosession", h["cookie"])

    def test_curl_headers(self):
        curl = (
            "curl 'https://data.educoder.net/api/setting.json' "
            "-H 'Pc-Authorization: demosession' "
            "-H 'X-EDU-Signature: demosig' "
            "-H 'X-EDU-Timestamp: 123' "
            "--compressed"
        )
        h = parse_headers_text(curl)
        self.assertEqual(h["pc-authorization"], "demosession")
        self.assertEqual(h["x-edu-signature"], "demosig")

    def test_credentials_from_headers(self):
        cred = headers_to_credentials(parse_headers_text(SAMPLE_HEADERS))
        self.assertEqual(cred["token"], "demosession")
        self.assertEqual(cred["signature"], "demosignature")
        self.assertEqual(cred["timestamp"], "1700000000000")
        self.assertEqual(cred["cookies"]["autologin_demo"], "demoauto")

    def test_missing_token(self):
        with self.assertRaises(ValueError):
            headers_to_credentials({"x-edu-signature": "a", "x-edu-timestamp": "b"})

    def test_missing_signature(self):
        with self.assertRaises(ValueError):
            headers_to_credentials({"pc-authorization": "a"})


if __name__ == "__main__":
    unittest.main()
