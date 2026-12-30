import asyncio
import json
import sys
import time
from collections import deque
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

busy = asyncio.Lock()
recent = deque()
LIMIT = 5 * 1024 * 1024


async def extract(request: Request):
    if request.headers.get('content-type') != 'application/pdf':
        raise HTTPException(415, 'Choose a PDF.')
    if request.headers.get('sec-fetch-site') == 'cross-site':
        raise HTTPException(403, 'Open the dashboard to upload.')
    now = time.monotonic()
    while recent and recent[0] < now - 60:
        recent.popleft()
    if busy.locked() or len(recent) >= 12:
        raise HTTPException(429, 'Document reader busy. Please try again shortly.')
    async with busy:
        buf = bytearray()
        try:
            async with asyncio.timeout(20):
                async for chunk in request.stream():
                    if len(buf) + len(chunk) > LIMIT:
                        raise HTTPException(413, 'PDF exceeds 5 MB.')
                    buf.extend(chunk)
        except TimeoutError:
            raise HTTPException(408, 'Upload timed out.') from None
        if not buf.startswith(b'%PDF-'):
            raise HTTPException(422, 'Invalid PDF.')
        recent.append(now)
        proc = await asyncio.create_subprocess_exec(
            sys.executable, '-I', str(Path(__file__).with_name('extract.py')),
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, env={'PYTHONUTF8': '1'})
        try:
            out, _ = await asyncio.wait_for(proc.communicate(bytes(buf)), 10)
        except TimeoutError:
            raise HTTPException(422, 'Try a smaller section of the report.') from None
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
        if proc.returncode:
            raise HTTPException(422, 'Cannot read this file. Try a smaller, unlocked PDF.')
        pages = json.loads(out)
        if not any(pages):
            raise HTTPException(422, 'No text found. Scanned pages need OCR first.')
        return JSONResponse({'pages': pages}, headers={'Cache-Control': 'no-store'})
