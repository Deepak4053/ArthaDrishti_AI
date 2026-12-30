# ArthaDrishti AI

A financial research dashboard for five NSE equities. FastAPI serves the responsive HTML, CSS and JavaScript dashboard and API together. No Node build or separate frontend deployment is required.

The initial chart and comparison use deterministic, synthetic prices. Live mode uses adjusted daily closes from Yahoo Finance via yfinance. The comparison shows first-to-last percentage changes, not annualized returns. Check data licensing before public commercial use.

## Deploy on Render

Use a Render Blueprint from this repository and select the branch containing render.yaml. The free service starts in sample mode. The health check at /health tests application availability only.

For live access, set these environment variables in Render, then redeploy. Never commit secrets.

- DEMO_TOKEN — long random access token shared only with trusted viewers. Enter this in Connect live. Leave unset to disable live requests.
- GOOGLE_API_KEY — enables Gemini commentary and Copilot. The default GEMINI_MODEL is gemini-3.5-flash.
- TAVILY_API_KEY — optional for news questions in Copilot.
- PINECONE_API_KEY and PUBLIC_REPORT_INDEX — optional for report questions. Use a dedicated index containing only public documents. Every token holder can access those excerpts. Use 768-dimensional gemini-embedding-001 vectors with source and zero-based page metadata.

No provider key is needed for sample mode. Live charts can work with just DEMO_TOKEN. Each refresh requests five symbols and may trigger five Gemini calls. The in-memory limit is 20 authorized API requests per minute per process. Set provider budgets separately. This is a shared demo, without individual accounts or private uploads. Questions may be sent to external providers.

## Local setup

Use Python 3.12 from the repository root.

    python -m venv .venv
    # Activate .venv in your shell
    python -m pip install -r requirements.txt
    python -m uvicorn inference_api.main:app --reload

Open http://127.0.0.1:8000/ or /docs. Set environment variables in the shell before starting. Optional offline ingestion uses the separate requirements-ingest.txt and reads public PDFs under docs/. Run python rag_pipeline/document_processor.py once per fresh index. Repeated imports can duplicate chunks.

## Verification

    python -m pip install httpx playwright
    python -m unittest discover -s tests
    python -m playwright install chromium
    python -m uvicorn inference_api.main:app --port 8040

In another terminal with the same environment, run python tests/browser.py for desktop and mobile smoke tests. The tests use sample data or simulated providers. Verify live quotes, headlines and report citations independently before sharing.

The prior frontend was a gitlink without an accessible remote. Its commit ID is preserved in frontend-reference.txt. The dashboard is an independent implementation.
