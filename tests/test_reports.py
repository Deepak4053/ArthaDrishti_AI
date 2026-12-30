import io
import unittest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from inference_api.main import app


def document():
    writer = PdfWriter()
    page = writer.add_blank_page(400,400)
    font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),
                             NameObject('/Subtype'):NameObject('/Type1'),
                             NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({
        NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 20 300 Td (Revenue grew 12 percent.) Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


class Reports(unittest.TestCase):
    def upload(self, data):
        return TestClient(app).post('/api/report',content=data,headers={'content-type':'application/pdf'})

    def test_pdf(self):
        r = self.upload(document())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['cache-control'],'no-store')
        self.assertIn('Revenue grew',r.json()['pages'][0])

    def test_invalid(self):
        self.assertEqual(self.upload(b'other').status_code,422)
        self.assertEqual(self.upload(b'%PDF-xxx').status_code,422)

    def test_size(self):
        self.assertEqual(self.upload(b'x'*5242881).status_code,413)
