import os
import time
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore

# Load API keys securely
load_dotenv()
# Define the directory where your PDFs are stored
docs_dir = "docs"
all_docs = []

# 1. Loop through ALL PDFs in the docs folder
print("Starting document loading process...")
for filename in os.listdir(docs_dir):
    if filename.endswith(".pdf"):
        file_path = os.path.join(docs_dir, filename)
        print(f"Loading: {filename}")
        loader = PyPDFLoader(file_path)
        # Use .extend() to add the pages from each PDF to our master list
        all_docs.extend(loader.load())

print(f"Successfully loaded {len(all_docs)} total pages from all PDFs.")

# 2. Chunk the Text to save RAM
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)
chunks = text_splitter.split_documents(all_docs)
print(f"Successfully split the documents into {len(chunks)} chunks.")

# 3. Initialize Embeddings (Gemini's free model)
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    output_dimensionality=768
)

# 4. Connect to Pinecone and create index
index_name = os.environ["PUBLIC_REPORT_INDEX"]
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

if index_name not in pc.list_indexes().names():
    print(f"Creating new Pinecone index: {index_name}...")
    pc.create_index(
        name=index_name,
        dimension=768,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

# 5. Push the chunks to Pinecone in BATCHES to avoid rate limits
print("Pushing data to Pinecone in batches to respect free tier limits...")

batch_size = 80  # Stay safely under the 100 requests/minute limit

for i in range(800, len(chunks), batch_size):
    batch = chunks[i:i + batch_size]
    print(
        f"Processing batch {i // batch_size + 1} (Chunks {i} to {min(i + batch_size, len(chunks))} of {len(chunks)})...")

    PineconeVectorStore.from_documents(
        documents=batch,
        embedding=embeddings,
        index_name=index_name
    )

    # If there are still more chunks left, sleep for 60 seconds to reset the API quota
    if i + batch_size < len(chunks):
        print("Sleeping for 60 seconds to reset API quota. Do not close the terminal...")
        time.sleep(60)

print("Success! All financial PDFs are now stored in your vector database.")
