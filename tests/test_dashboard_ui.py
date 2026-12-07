#!/usr/bin/env python3
"""
Browser-level regression test for the HashCrypt dashboard result panel.

This is an opt-in test because it needs Selenium and a Chrome/Chromium binary:

    pip install -e ".[dev]"
    python3 tests/test_dashboard_ui.py

It starts the Flask app on an ephemeral loopback port and checks the three
behaviours that caused the original stale-result bug:

1. On first load, before any job is submitted, the result panel is hidden and
   does not say "not recovered".
2. After a failed job followed by a successful job, the panel contains only the
   successful plaintext; the old failure message is gone.
3. When a submission is rejected (for example, a missing wordlist), the status
   card returns to idle rather than remaining stuck on "starting".
"""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
import unittest

from werkzeug.serving import make_server

from hashcrypt import storage, webapp

DRAGON = "8621ffdbc5698829397d97767ac13db3"       # md5("dragon")
ADMIN = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918"  # sha256("admin")
PASSWORD = "5f4dcc3b5aa765d61d8327deb882cf99"     # md5("password")


class DashboardUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.tmp.name, "ui-audit.db")
        cls.original_db = storage.AuditDB
        storage.AuditDB = lambda: cls.original_db(cls.db_path)

        with webapp._job_lock:
            webapp._job.clear()
            webapp._job["state"] = "idle"

        cls.server = make_server("127.0.0.1", 0, webapp.app)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
        except ImportError as exc:
            cls.tearDownClass()
            raise unittest.SkipTest(f"Selenium not installed: {exc}") from exc

        options = Options()
        for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                    "--window-size=1440,1100"):
            options.add_argument(arg)
        driver_path = shutil.which("chromedriver") or (
            "/usr/bin/chromedriver" if os.path.exists("/usr/bin/chromedriver") else None
        )
        service = Service(driver_path) if driver_path else None
        try:
            cls.driver = webdriver.Chrome(service=service, options=options)
        except Exception as exc:  # noqa: BLE001 - skip when no browser is available
            cls.tearDownClass()
            raise unittest.SkipTest(f"Chrome/ChromeDriver unavailable: {exc}") from exc
        cls.url = f"http://127.0.0.1:{cls.port}/"

    @classmethod
    def tearDownClass(cls):
        driver = getattr(cls, "driver", None)
        if driver is not None:
            driver.quit()
        server = getattr(cls, "server", None)
        if server is not None:
            server.shutdown()
        thread = getattr(cls, "thread", None)
        if thread is not None:
            thread.join(timeout=5)
        storage.AuditDB = cls.original_db
        with webapp._job_lock:
            webapp._job.clear()
            webapp._job["state"] = "idle"
        cls.tmp.cleanup()

    def setUp(self):
        with webapp._job_lock:
            webapp._job.clear()
            webapp._job["state"] = "idle"
        self.driver.get(self.url)
        self.driver.implicitly_wait(0.2)
        time.sleep(0.6)

    def _submit(self, target: str, expected_class: str) -> str:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait

        field = self.driver.find_element(By.ID, "hash")
        field.clear()
        field.send_keys(target)
        self.driver.find_element(By.ID, "go").click()
        WebDriverWait(self.driver, 15).until(
            lambda d: expected_class in d.find_element(By.ID, "result").get_attribute("class")
        )
        time.sleep(0.2)
        return self.driver.find_element(By.ID, "result").text

    def test_idle_panel_is_empty(self):
        result = self.driver.find_element("id", "result")
        self.assertFalse(result.is_displayed())
        self.assertEqual(result.text.strip(), "")
        self.assertNotIn("not recovered", result.text.lower())

    def test_success_replaces_failed_result(self):
        failed = self._submit(ADMIN, "bad")
        self.assertIn("not recovered", failed.lower())

        recovered = self._submit(PASSWORD, "ok")
        self.assertIn("password", recovered)
        self.assertNotIn("not recovered", recovered.lower())

    def test_invalid_submission_resets_to_idle(self):
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait

        self.driver.find_element(By.ID, "hash").send_keys(PASSWORD)
        wordlist = self.driver.find_element(By.ID, "wordlist")
        wordlist.clear()
        wordlist.send_keys("/no/such/wordlist.txt")
        self.driver.find_element(By.ID, "go").click()
        WebDriverWait(self.driver, 10).until(
            lambda d: "wordlist not found" in d.find_element(By.ID, "toast").text
        )
        self.assertEqual(self.driver.find_element(By.ID, "st-state").text, "idle")
        self.assertTrue(self.driver.find_element(By.ID, "go").is_enabled())
        self.assertEqual(self.driver.find_element(By.ID, "result").text.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
