import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from research.local import create_app
from research.providers import NSE, provider

BASE = 'http://127.0.0.1:8765'


async def fake(url, tool, args):
    if tool == 'cm_get_stock_quote':
        assert url == NSE.cm and args == {'symbol':'TCS'}
        return {'updatedAt':'test','stock':{'series':'EQ','symbol':'TCS',
                'lastTradedPrice':110,'preClosePrice':100}}
    assert url == NSE.bhav and tool == 'get_stock_history'
    assert args == {'symbol':'TCS','months':3,'endDate':'today'}
    return {'symbol':'TCS','data':[{'symbol':'TCS','series':'EQ','date':day,'close':p}
                                  for day,p in [('2026-01-02',100),('2026-01-01',90)]]}


class Desk(unittest.TestCase):
    def setUp(self):
        self.feed = NSE(fake)
        self.app = create_app(self.feed)
        self.client = TestClient(self.app,base_url=BASE,client=('127.0.0.1',5050),
                                 headers={'X-Research':'local','Origin':BASE})
        self.payload = {'symbol':'TCS','months':3}

    def test_desk(self):
        for path in ['/','/desk.js','/assets/research.js','/assets/style.css']:
            self.assertEqual(self.client.get(path).status_code,200)
        r = self.client.post('/snapshot',json=self.payload)
        self.assertEqual(r.headers['cache-control'],'no-store')
        self.assertEqual(r.json()['quote']['price'],110)
        self.assertEqual(r.json()['history'][0]['price'],90)

    def test_partial_and_outage(self):
        self.feed.quote = AsyncMock(side_effect=TimeoutError)
        r = self.client.post('/snapshot',json=self.payload)
        self.assertIsNone(r.json()['quote'])
        self.assertEqual(len(r.json()['history']),2)
        self.feed.history = AsyncMock(side_effect=ValueError)
        self.assertEqual(self.client.post('/snapshot',json=self.payload).status_code,503)

    def test_boundaries(self):
        for headers in [{'Origin':'https://example.org'}, {'Host':'example.org'}, {'X-Research':''}]:
            self.assertEqual(self.client.post('/snapshot',json=self.payload,headers=headers).status_code,403)
        self.assertEqual(self.client.post('/snapshot',json={'symbol':'TCS','months':12}).status_code,422)
        with patch.dict('os.environ',RENDER='true'), self.assertRaises(RuntimeError):
            create_app(self.feed)
        with self.assertRaises(ValueError):
            provider('licensed')
        from inference_api.main import app
        self.assertNotIn('/snapshot',app.openapi()['paths'])
