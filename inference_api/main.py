import os
import sys
from datetime import datetime
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_pinecone import PineconeVectorStore
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain

#  Path setup
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT_DIR)
from agents.financial_rag_agent import ask_arthdristi
load_dotenv()

#  App
app = FastAPI(title="FinNexus AI", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
#Gemini LLM
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
# Pinecone
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    output_dimensionality=768,
)
vectorstore = PineconeVectorStore(index_name="financial-copilot", embedding=embeddings)
rag_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert AI Financial Copilot. Use the provided context to answer the user's question. "
     "If the answer is not in the context, say you don't have enough information. Do not hallucinate.\n\nContext: {context}"),
    ("human", "{input}"),
])
rag_chain = create_retrieval_chain(
    vectorstore.as_retriever(search_kwargs={"k": 5}),
    create_stuff_documents_chain(llm, rag_prompt),
)
# Request Models
class MarketQuery(BaseModel):
    ticker: str
    period: str = "6mo"
class DocumentQuery(BaseModel):
    question: str


# Routes
@app.get("/")
def read_root():
    return {"message": "FinNexus AI is running."}


# Market Intelligence
@app.post("/api/market-intelligence")
async def get_market_intelligence(query: MarketQuery):
    try:
        ticker = query.ticker.strip().replace("$", "").upper()
        # Fetch historical price data
        hist = yf.Ticker(ticker).history(period=query.period)
        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No data found for '{ticker}'.")

        hist = hist.dropna(subset=["Close"])
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert financial analyst. Analyze the following historical stock data and provide a professional, "
             "structured executive summary broken into chronological trends, high points, low points, and an overall "
             "conclusion. Format using clean Markdown."),
            ("human", f"Ticker: {ticker}\nHistorical Close Prices:\n{hist['Close'].to_string()}"),
        ])
        response = (prompt | llm).invoke({})
        chart_data = [
            {"date": str(date).split()[0], "price": round(float(price), 2)}
            for date, price in zip(hist.index, hist["Close"])
        ]
        return {"analysis": response.content, "chart_data": chart_data}
    except HTTPException:
        raise
    except Exception as e:
        print(f"MARKET ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


#  Document RAG Copilot
@app.post("/api/document-chat")
async def document_chat(query: DocumentQuery):
    try:
        answer = ask_arthdristi(query.question)
        return {"answer": answer}
    except Exception as e:
        print(f"COPILOT ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Market News
@app.get("/api/market-news")
async def get_market_news():
    try:
        tickers_to_check = ["^NSEI", "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS"]
        raw_news = []
        for t in tickers_to_check:
            news = yf.Ticker(t).news
            print(f"{t} → {len(news) if news else 0} articles")  # debug log
            if news:
                raw_news.extend(news[:2])

        now = datetime.now().strftime("%d %B %Y, %I:%M %p")
        if raw_news:
            news_context = "\n".join(
                f"- {a.get('title')} ({a.get('publisher')})"
                for a in raw_news
            )
        else:
            news_context = "No live headlines available. Summarise general NSE/BSE trends for today."

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an elite Indian market news anchor. Take the provided real-time headlines and synthesize a sleek, "
             "high-impact 'Dalal Street Daily Intel Bulletin'. Use the exact date and time provided — do not write placeholders like [Current Date] or [Current Time]. "
             "Group them logically, highlight macro trends for the NSE/BSE, and write in a sharp, crisp terminal delivery style. Use clean Markdown elements."),
            ("human", f"Date and Time: {now}\nHeadlines:\n{news_context}"),
        ])
        response = (prompt | llm).invoke({})
        return {"news_brief": response.content}

    except Exception as e:
        print(f"NEWS ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)