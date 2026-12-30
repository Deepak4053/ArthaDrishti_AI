import os
import sys
import unittest
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from inference_api.main import app, requests


class DashboardTests(unittest.TestCase):
    def setUp(self):
        requests.clear()
        self.client = TestClient(app, headers={"X-Demo-Token": "testing"})
        env = patch.dict(os.environ, {"DEMO_TOKEN": "testing", "GOOGLE_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)

    def test_demo(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        for url in ["/", "/style.css", "/app.js"]:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_access(self):
        self.assertEqual(TestClient(app).get("/api/market-news").status_code, 401)
        os.environ.pop("DEMO_TOKEN")
        self.assertEqual(self.client.get("/api/market-news").status_code, 401)

    def test_validation(self):
        r = self.client.post("/api/market-intelligence", json={"ticker": "TCS.NS", "period":"max"})
        self.assertEqual(r.status_code, 422)

    def test_no_news(self):
        feed = Mock()
        feed.Ticker.return_value.news = []
        with patch.dict(sys.modules, yfinance=feed):
            self.assertEqual(self.client.get("/api/market-news").status_code, 503)

    def test_news(self):
        feed = Mock()
        feed.Ticker.return_value.news = [{"content":{"title":"Example", "canonicalUrl":{"url":"https://example.org"}}}]
        with patch.dict(sys.modules, yfinance=feed):
            self.assertEqual(self.client.get("/api/market-news").json()["articles"], {"Example":"https://example.org"})

    def test_market(self):
        import datetime
        feed = Mock()
        series = Mock()
        series.dropna.return_value.items.return_value = [(datetime.datetime(2025,1,d), d*10) for d in (1,2)]
        feed.Ticker.return_value.history.return_value = {"Close":series}
        with patch.dict(sys.modules, yfinance=feed):
            r = self.client.post("/api/market-intelligence", json={"ticker":"TCS.NS"})
            self.assertEqual(r.json()["chart_data"][-1]["price"], 20)
