"""Short-lived, resource-limited text extraction. Never writes documents to disk."""
import io
import json
import resource
import sys

resource.setrlimit(resource.RLIMIT_CPU, (5, 6))
resource.setrlimit(resource.RLIMIT_AS, (230 * 1024**2, 230 * 1024**2))
from pypdf import PdfReader

reader = PdfReader(io.BytesIO(sys.stdin.buffer.read()))
if reader.is_encrypted or len(reader.pages) > 350:
    sys.exit(2)
total = 0
pages = []
for page in reader.pages:
    text = ' '.join((page.extract_text() or '').split())
    total += len(text)
    if total > 1500000:
        sys.exit(2)
    pages.append(text)
print(json.dumps(pages, ensure_ascii=False))
