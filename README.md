# 💹 ArthaDrishti AI — Multi-Agent Financial Intelligence Platform

> A full-stack AI-powered financial assistant built with **FastAPI**, **LangChain**, **Google Gemini**, **Pinecone**, and **Next.js**.

---

## 🧠 What It Does

ArthaDrishti AI is a multi-agent system where each agent handles a specific financial intelligence task:

| Agent | Endpoint | Description |
|---|---|---|
| 📈 Market Intelligence | `POST /api/market-intelligence` | Fetches 6-month stock price history via yFinance and generates an AI executive summary using Gemini |
| 💬 ArthaGuru Copilot | `POST /api/document-chat` | Answers questions from your uploaded financial documents using RAG (Pinecone vector search + Gemini) |
| 📰 Market News | `GET /api/market-news` | Pulls live headlines from NSE/BSE tickers and synthesises a Dalal Street bulletin using Gemini |

---

## 🏗️ Tech Stack

**Backend**
- [FastAPI](https://fastapi.tiangolo.com/) — REST API framework
- [LangChain](https://www.langchain.com/) — LLM orchestration and RAG chain
- [Google Gemini 2.5 Flash](https://deepmind.google/technologies/gemini/) — LLM for analysis and summarisation
- [Pinecone](https://www.pinecone.io/) — Vector database for document retrieval
- [yFinance](https://pypi.org/project/yfinance/) — Real-time stock and news data
- [Google Generative AI Embeddings](https://ai.google.dev/) — Text embeddings for RAG

**Frontend**
- [Next.js](https://nextjs.org/) — React framework
- [Recharts](https://recharts.org/) — Price history area chart
- [Lucide React](https://lucide.dev/) — Icons
- [React Markdown](https://github.com/remarkjs/react-markdown) — Renders Gemini markdown responses
- [Axios](https://axios-http.com/) — HTTP client

---

## 📁 Project Structure

```
Financial_ai/
│
├── inference_api/
│   └── main.py               # FastAPI backend — all 3 agents
│
├── agents/
│   └── financial_rag_agent.py  # RAG logic: Pinecone retrieval + Gemini answer
│
├── frontend/                 # Next.js app
│   ├── app/
│   │   └── page.tsx          # Main UI — sidebar, tabs, chart, markdown output
│   └── package.json
│
├── .env                      # API keys (never commit this)
├── .gitignore
└── README.md
```

---

## ⚙️ Setup & Run

### 1. Clone the repo
```bash
git clone https://github.com/Deepak4053/ArthaDrishti-AI
cd arthaDrishti-ai
```

### 2. Create a `.env` file
```env
GOOGLE_API_KEY=your_google_gemini_api_key
PINECONE_API_KEY=your_pinecone_api_key
```

### 3. Install backend dependencies
```bash
cd inference_api
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

### 4. Run the backend
```bash
python main.py
# Server starts at http://localhost:8000
```

### 5. Install and run the frontend
```bash
cd frontend
npm install
npm run dev
# App starts at http://localhost:3000
```

---

## 🔑 Environment Variables

| Variable | Where to get it |
|---|---|
| `GOOGLE_API_KEY` | [Google AI Studio](https://aistudio.google.com/app/apikey) |
| `PINECONE_API_KEY` | [Pinecone Console](https://app.pinecone.io/) |

---

## 🚀 How RAG Works (ArthaGuru Copilot)

1. Financial documents are embedded using `gemini-embedding-001` and stored in Pinecone
2. When a user asks a question, the top 5 most relevant chunks are retrieved from Pinecone
3. Those chunks are passed as context to Gemini, which answers grounded in your documents
4. If the answer isn't in the documents, the model says so — no hallucination

---

## 📊 How Market Intelligence Works

1. User enters a ticker (e.g. `RELIANCE`, `NVDA`, `TCS`)
2. Backend fetches 6 months of price history using yFinance
3. NaN rows are dropped (yFinance returns NaN for weekends/holidays)
4. Clean price data is passed to Gemini with a structured analyst prompt
5. Gemini returns a markdown executive summary + chart data is sent to frontend

---

## 🛠️ Known Limitations

- yFinance news API is unreliable — if no headlines are fetched, Gemini falls back to a general market summary
- Gemini free tier has rate limits (~15 RPM) — avoid rapid repeated requests
- The Pinecone index must be pre-populated with embedded documents for the Copilot to work

---

## 👨‍💻 Author

**Deepak**  
B.Tech — Electronics and Communication Engineering, MNNIT Allahabad  
Built as a portfolio project for SDE / AI-ML placements