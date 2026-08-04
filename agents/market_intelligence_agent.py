import yfinance as yf
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
# 1. Load API Keys securely
load_dotenv()
# 2. Define the Function to get real market data
def get_stock_data(ticker_symbol, period="6mo"):
    print(f"Fetching {period} historical market data for {ticker_symbol}...")
    stock = yf.Ticker(ticker_symbol)
    # Pull historical data (Open, High, Low, Close, Volume)
    hist = stock.history(period=period)

    # We only need the Close prices to keep the prompt clean and save tokens
    close_prices = hist['Close'].to_string()
    return close_prices

# 3. Initialize the Gemini LLM
print("Initializing LLM...")
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0)

# 4. Create the AI's Prompt/Instructions
system_prompt = (
    "You are an expert AI Market Intelligence Agent. "
    "Your job is to analyze the provided historical stock close prices and summarize the performance. "
    "Highlight the starting price, ending price, highest point, lowest point, and the general trend. "
    "Provide a concise, professional financial summary. Do not give financial advice."
)

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "Here is the daily closing price data for {ticker}: \n\n{stock_data}\n\nAnalyze this performance.")
])

# Create the pipeline (Chain)
chain = prompt | llm

# 5. Test the Market Agent!
if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("Market Intelligence Agent initialized. Ready for queries.")
    print("=" * 50 + "\n")

    # You can change this to AAPL, MSFT, NVDA, etc.
    ticker = "TSLA"
    print(f"User: How has {ticker} stock performed over the last 6 months?\n")

    # Fetch data directly from Yahoo Finance
    data = get_stock_data(ticker)

    # Pass the data to the LLM to analyze
    response = chain.invoke({"ticker": ticker, "stock_data": data})

    print(f"\nMarket Agent:\n{response.content}")