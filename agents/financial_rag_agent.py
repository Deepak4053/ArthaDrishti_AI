import os
import re
import json
import yfinance as yf
from dotenv import load_dotenv
from tavily import TavilyClient
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0.2)
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    output_dimensionality=768
)
INDEX_NAME = "financial-copilot"
vectorstore = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
# RAG PIPELINE SETUP

system_prompt = """
You are ArthaDrishti AI, an advanced AI Financial Copilot.
You have access to:
1. Uploaded financial reports and documents (provided in Context)
2. General financial knowledge
3. Information supplied by external tools such as stock data and news services
Instructions:

- First determine whether the provided Context is relevant to the user's question.
- If the Context contains relevant information, use it and mention that the answer is based on uploaded documents.
- If the Context does not contain relevant information, answer using your general financial knowledge.
- Do NOT refuse to answer simply because the Context lacks information.
- Only state that information is unavailable when the question requires real-time data that has not been provided.
- Never invent stock prices, market data, company fundamentals, or news.
- For educational and conceptual finance questions, provide a complete answer even if Context is empty or unrelated.
- For company-related questions, answer from general knowledge when the company is not present in the uploaded reports.
- Keep answers professional, concise, and well-structured.

When answering, identify the source of information as one of:
- Uploaded Reports
- General Financial Knowledge
- Live Market Data

Context:
{context}
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}")
])

document_chain = create_stuff_documents_chain(llm, prompt)
rag_chain = create_retrieval_chain(retriever, document_chain)

# =====================================================
# TOOL EXECUTION LAYER
# =====================================================
def get_stock_data(symbol):
    try:
        clean_symbol = symbol.strip().upper()
        stock = yf.Ticker(clean_symbol)
        info = stock.info

        if not info or ("currentPrice" not in info and "regularMarketPrice" not in info):
            if not clean_symbol.endswith(".NS") and not clean_symbol.endswith(".BO"):
                stock = yf.Ticker(f"{clean_symbol}.NS")
                info = stock.info

        return {
            "symbol": clean_symbol,
            "currentPrice": info.get("currentPrice") or info.get("regularMarketPrice"),
            "marketCap": info.get("marketCap"),
            "peRatio": info.get("trailingPE") or info.get("forwardPE"),
            "sector": info.get("sector"),
            "industry": info.get("industry")
        }
    except Exception as e:
        return {"error": f"Failed to retrieve data for symbol '{symbol}': {str(e)}"}


def search_news(query):
    try:
        results = tavily.search(query=f"latest stock market business news updates {query}", max_results=5)
        return results.get("results", [])
    except Exception as e:
        return [{"error": str(e)}]

# SEMANTIC LLM ROUTER & PROPERTY EXTRACTOR

def semantic_router(question):
    routing_prompt = f"""
    Analyze the user's financial question and classify it into exactly one category.

    Categories:

    news:
    Use this when the user asks about:
    - Current events, latest news, recent updates
    - RBI announcements, SEBI updates, economic developments
    - Market movements today or recently
    - Any question containing words like "latest", "recent", "today", "now", "current news"

    stock:
    Use this when the user asks about:
    - Stock price, market cap, PE ratio
    - Valuation metrics, company financial metrics
    - Share price of a specific company

    rag:
    Use this ONLY when the user EXPLICITLY mentions:
    - "uploaded document", "uploaded report", "uploaded file"
    - "annual report", "ESG report", "sustainability report"
    - "the document you have", "the report I uploaded"
    - "from the file", "in the PDF"
    Do NOT use rag just because the user asks about a company.
    Do NOT use rag for general company questions.

    knowledge:
    Use this for ALL other questions including:
    - General finance questions and concepts
    - Company background, history, business model
    - Banking concepts, investment concepts
    - Mutual funds, economics, financial education
    - Any question about a company NOT referencing an uploaded file
    - Questions like "What is HDFC Bank?", "Tell me about TCS", "Explain SIP"

    IMPORTANT RULES:
    - Default to "knowledge" when unsure
    - Only use "rag" if the user explicitly references an uploaded file or document
    - A question about a company alone does NOT mean "rag"

    Question:
    {question}

    Return ONLY valid JSON with no markdown, no backticks, no explanation.

    Example outputs:
    {{"route": "knowledge", "ticker": null}}
    {{"route": "stock", "ticker": "HDFCBANK.NS"}}
    {{"route": "news", "ticker": null}}
    {{"route": "rag", "ticker": null}}
    """

    try:
        response = llm.invoke(routing_prompt)

        # FIX: handle both list and object responses
        if isinstance(response.content, list):
            content = " ".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in response.content
            ).strip()
        else:
            content = response.content.strip()

        content = content.replace("```json", "").replace("```", "").strip()
        data = json.loads(content)
        route = data.get("route", "knowledge")
        ticker = data.get("ticker")
        return route, ticker

    except Exception as e:
        print("Router Error:", e)
        return "knowledge", None

# =====================================================
# COORDINATOR ROUTE HANDLERS
# =====================================================
def answer_from_documents(question):

    result = rag_chain.invoke({"input": question})
    answer = result["answer"]

    fallback_phrases = [
        "do not have enough information",
        "information is missing",
        "not mentioned in the context",
        "not contained in the context",
        "no mention of",
        "cannot be found in the context",
        "provided context",
        "based on the provided context, there is no",
        "no information about",
        "the context does not",
        "context does not contain",
        "not available in the",
        "does not contain any information",
        "doesn't contain any information",
        "no relevant information",
        "not present in the",
        "context provided does not",
        "uploaded documents do not",
        "documents do not contain",
        "i cannot find",
        "i don't have",
        "i do not have",
        "not found in the",
        "unable to find",
    ]

    if any(phrase.lower() in answer.lower() for phrase in fallback_phrases):
        print("[FALLBACK TRIGGERED]: RAG had no relevant docs, switching to general knowledge.")
        response = llm.invoke(f"""
        You are FinNexus AI, a senior financial expert.
        Answer this financial question using your general financial knowledge.
        Give a complete, professional, and well-structured answer.

        Question: {question}
        """)
        return response.content

    return answer


def answer_news(question):
    news_results = search_news(question)
    if news_results and "error" in news_results[0]:
        return f"Could not sync live news wires: {news_results[0]['error']}"

    news_context = ""
    for item in news_results:
        news_context += f"Title: {item.get('title', '')}\nContent: {item.get('content', '')}\n\n"

    response = llm.invoke(f"""
        Summarize these real-time financial updates contextually to address the query: '{question}'.
        Outline critical market impacts, key event takeaways, and structural implications.

        News Context:
        {news_context}
    """)
    return response.content


def answer_stock(question, inferred_ticker):
    if not inferred_ticker:
        return "Please explicitly include a stock ticker symbol (e.g., AAPL, NVDA, TCS.NS) to query live market metrics."

    stock_data = get_stock_data(inferred_ticker)
    if "error" in stock_data:
        return stock_data["error"]

    response = llm.invoke(f"""
        You are an elite equity analyst terminal. Translate this raw, live stock data into a sharp,
        concise summary overview. Highlight current prices and operational sectors.

        Data Profile:
        {stock_data}
    """)
    return response.content


def answer_finance_knowledge(question):
    response = llm.invoke(f"""
        You are ArthaDrishti AI, a senior financial educator and expert.
        Provide a complete, highly structured, and accurate answer to the question
        using your general financial knowledge.

        Question: {question}
    """)
    return response.content


# MULTI-AGENT COORDINATION SWITCH
def ask_arthdristi(question):
    route, ticker = semantic_router(question)

    print(f"\n[SEMANTIC ROUTE DETECTED]: {route.upper()} | [EXTRACTED TICKER]: {ticker}")

    if route == "news":
        answer = answer_news(question)
    elif route == "stock":
        answer = answer_stock(question, ticker)
    elif route == "rag":
        answer = answer_from_documents(question)
    else:
        answer = answer_finance_knowledge(question)

    # FIX: always return a plain string
    if isinstance(answer, list):
        return " ".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in answer
        )
    return str(answer)


# RUN TIME CLI TERMINAL INTERFACE
if __name__ == "__main__":
    print("=" * 60)
    print(" ArthaDrishti AI: Hello , how can i help you ? ")
    print("=" * 60)

    while True:
        user_query = input("\nYou: ")
        if user_query.lower() in ["exit", "quit"]:
            print("Disconnecting terminal link. Goodbye.")
            break

        if not user_query.strip():
            continue

        answer = ask_arthdristi(user_query)
        print("\nArthaDrishti AI:\n" + answer)