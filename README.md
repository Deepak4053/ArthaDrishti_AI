# ArthaDrishti AI

A financial research dashboard for Indian equities. FastAPI serves the responsive HTML, CSS and JavaScript dashboard and API together. No Node build or separate frontend deployment is required.

Public markets use branded TradingView widgets for BSE end-of-day charts, ticker tape and a stock news timeline. Visitors load TradingView resources directly. Prices remain inside the widgets. The comparison requires imported CSV prices or the private feed. Live mode uses adjusted daily closes from Yahoo Finance via yfinance. The comparison shows first-to-last percentage changes, not annualized returns. Check data licensing before public commercial use.

## Deploy on Render

Use a Render Blueprint from this repository and select the branch containing render.yaml. The free service opens the BSE dashboard. The health check at /health tests application availability only.

For live access, set these environment variables in Render, then redeploy. Never commit secrets.

- DEMO_TOKEN — long random access token shared only with trusted viewers. Enter this in Private access. Leave unset to disable live requests.
- GOOGLE_API_KEY — enables Gemini news summaries and Copilot. The default GEMINI_MODEL is gemini-3.5-flash.
- TAVILY_API_KEY — optional for news questions in Copilot.
- PINECONE_API_KEY and PUBLIC_REPORT_INDEX — optional for report questions. Use a dedicated index containing only public documents. Every token holder can access those excerpts. Use 768-dimensional gemini-embedding-001 vectors with source and zero-based page metadata.

No provider key is needed for public charts. Live charts can work with just DEMO_TOKEN. Each refresh requests five symbols. The in-memory limit is 20 authorized API requests per minute per process. Set provider budgets separately. This is a shared demo, without individual accounts or persistent document storage. Questions may be sent to external providers.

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

In another terminal with the same environment, run python tests/browser.py for desktop and mobile smoke tests. The tests simulate provider outages and exercise CSV imports. Verify live quotes, headlines and report citations independently before sharing.

The prior frontend was a gitlink without an accessible remote. Its commit ID is preserved in frontend-reference.txt. The dashboard is an independent implementation.

## India research desk

The overview compares the newest two observations on demand. It does not send scheduled notifications. For your own price series, import a CSV with header date,ticker,close and ISO trading dates. Include one adjusted INR close per symbol per trading session. The period selector uses the most recent 21, 63, 126 or 252 imported observations. CSV data stays in browser memory. Daily returns assume consecutive trading sessions. The app cannot verify missing sessions or corporate actions in third-party CSVs.

The screener requires at least 20 identical dated observations per company. It ranks by one selected historical statistic. This does not evaluate future performance, company fundamentals or personal suitability. Volatility uses sample standard deviation without annualization. Copilot supports local definitions and watchlist questions. Broader questions need live access with Gemini configured.

Reports accepts a public text PDF as a raw application/pdf request. The Linux server extracts text in a short-lived child process with a 5 MB input limit, a 350-page limit and CPU, memory and wall-clock limits. No application database stores uploads. Extractive keyword matching runs locally on returned pages. It cannot interpret charts, OCR scans or reliably reconstruct financial tables. Use Clear report to discard the loaded text. Run node tests/research.cjs for the calculation checks.

Before wider use, arrange market-data redistribution rights and regulatory review, add per-user access controls, isolate PDF processing in a separate sandbox, and load-test the service. Rate limits are per process.

## Personal NSE research desk

For personal, informational research on your own machine only. Read the NSE terms before use. No redistribution, commercial use, model training or investment advice. Do not expose this process via a reverse proxy, port forwarding or a tunnel.

On Windows with Python 3.12, run start-personal.cmd from the repository root. Alternatively use Python 3.12 in an activated virtual environment on any platform.

    python -m pip install -r requirements-personal.txt
    python -m research.local

Open http://127.0.0.1:8765 (use the numeric address). Enter INFY or TCS.NS and select Research. Stop with Ctrl+C. No ChatGPT connector, provider key or Render configuration is required. Normal startup is local only. Each lookup contacts both servers directly using the official Python MCP SDK over Streamable HTTP.

| Source | Operation | Endpoint |
| --- | --- | --- |
| CM Market | cm_get_stock_quote for an exact EQ symbol | https://mcp.nseindia.in/cmmkt/mcp |
| Bhavcopy | get_stock_history for 1 or 3 months through today | https://mcp.nseindia.in/bhavcopy/cm/mcp |

The quote may be delayed. Check the timestamp and last trading date separately. Closing-price returns exclude dividend reinvestment and can be affected by splits or other corporate actions. Only EQ series are accepted. A failed source is marked unavailable. Retry after a pause if NSE times out. Results are held in memory for display, with no file cache, Gemini, Pinecone or third-party analytics. The Render entrypoint does not mount the personal desk.

### Switching providers

Implement MarketProvider in research/providers.py or a separate module. Return a Quote with a source timestamp and a list of at least two unique ascending Close observations in INR. Register a zero-argument factory in PROVIDERS, then set RESEARCH_PROVIDER to its key before launching. For example, after implementing a licensed adapter named licensed, set $env:RESEARCH_PROVIDER = "licensed" in PowerShell. Only nse ships today. Unknown keys stop startup. Keep provider credentials outside source control and verify licensing before any public deployment. The public Yahoo feed is unchanged.
