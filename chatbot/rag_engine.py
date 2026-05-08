# =============================================================================
# chatbot/rag_engine.py — Core RAG Engine
# =============================================================================
# RAG = Retrieval-Augmented Generation
#
# This module handles the full AI pipeline:
#   1. Embedding  — converting text into numerical vectors (Google Gemini)
#   2. Storage    — saving vectors in a FAISS vector database on disk
#   3. Retrieval  — finding the most relevant data chunks for a question
#   4. Generation — sending the retrieved context + question to the LLM
#
# The two main public functions are:
#   ingest_data()  — collect dashboard data, embed it, store in FAISS
#   ask(question)  — retrieve relevant context and generate an AI answer
# =============================================================================

import os
import shutil

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from chatbot.data_collector import collect_all_data

# Load environment variables from the .env file at project root
load_dotenv()


# =============================================================================
# Configuration  (all values loaded from .env — never hardcode secrets here)
# =============================================================================

# --- API Keys ---
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
GEMINI_API_KEY   = os.getenv("GEMINI_API_KEY")

# Fail fast if a required key is missing, so the error is obvious at startup
if not DEEPSEEK_API_KEY:
    raise EnvironmentError("DEEPSEEK_API_KEY is not set. Add it to your .env file.")
if not GEMINI_API_KEY:
    raise EnvironmentError("GEMINI_API_KEY is not set. Add it to your .env file.")

# --- Model Names ---
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")
DEEPSEEK_MODEL         = os.getenv("DEEPSEEK_MODEL",         "deepseek-v4-flash")

# --- DeepSeek API Config ---
DEEPSEEK_BASE_URL   = os.getenv("DEEPSEEK_BASE_URL",    "https://api.deepseek.com/v1")
DEEPSEEK_TEMP       = float(os.getenv("DEEPSEEK_TEMPERATURE", "0.3"))
DEEPSEEK_MAX_TOKENS = int(os.getenv("DEEPSEEK_MAX_TOKENS",    "1024"))

# --- Vector Store ---
# Directory where the FAISS index is saved to / loaded from disk
VECTOR_DB_DIR = os.path.join(os.path.dirname(__file__), "faiss_index")

# The system prompt instructs the LLM how to behave.
# {context} is replaced with the retrieved data chunks at query time.
SYSTEM_PROMPT = (
    "You are an expert E-Commerce Analytics Assistant for the "
    "E-Commerce Intelligence Dashboard. You answer questions about "
    "the analyzed sales data from the Online Retail II dataset.\n\n"
    "Use ONLY the following context documents to answer the user's question.\n"
    "If the context does not contain enough information, say so honestly.\n"
    "Keep answers concise, data-driven, and well-formatted.\n"
    "When mentioning monetary values, use the £ symbol.\n\n"
    "Context:\n{context}"
)


# =============================================================================
# Singleton Model Instances
# =============================================================================
# These global variables hold the model clients so they are created only once.
# Creating API clients is expensive (authentication, network handshake),
# so we use a "lazy singleton" pattern: create on first use, reuse forever.
# =============================================================================

_embeddings   = None   # Google Gemini embedding model instance
_vector_store = None   # FAISS vector store instance (in-memory)
_llm          = None   # DeepSeek LLM client instance


def _get_embeddings():
    """
    Lazily create and return the Google Gemini embedding model.

    This model converts text into numerical vectors (embeddings).
    Two texts with similar meanings will have vectors that are
    mathematically close together, enabling similarity search.

    Returns:
        GoogleGenerativeAIEmbeddings: The embedding model instance.
    """
    global _embeddings

    if _embeddings is None:
        _embeddings = GoogleGenerativeAIEmbeddings(
            model=GEMINI_EMBEDDING_MODEL,
            google_api_key=GEMINI_API_KEY,
        )

    return _embeddings


def _get_llm():
    """
    Lazily create and return the DeepSeek LLM client.

    DeepSeek provides an OpenAI-compatible API, so we use LangChain's
    ChatOpenAI class but point it at DeepSeek's servers instead of OpenAI's.

    Configuration:
        model       — deepseek-v4-flash (fast and capable)
        temperature — 0.3 (low = more factual, less creative)
        max_tokens  — 1024 (maximum length of the AI's response)

    Returns:
        ChatOpenAI: The LLM client instance.
    """
    global _llm

    if _llm is None:
        _llm = ChatOpenAI(
            model=DEEPSEEK_MODEL,
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
            temperature=DEEPSEEK_TEMP,
            max_tokens=DEEPSEEK_MAX_TOKENS,
        )

    return _llm


# =============================================================================
# Data Ingestion Pipeline
# =============================================================================

def ingest_data():
    """
    Collect all dashboard data, split it into chunks, embed each chunk,
    and store the embeddings in a FAISS vector database on disk.

    This is triggered when the user clicks the "Ingest Data" button
    in the chatbot UI.

    Pipeline steps:
        1. Collect  — fetch text documents from all dashboard APIs
        2. Convert  — wrap raw text into LangChain Document objects
        3. Split    — break large texts into smaller chunks (500 chars)
        4. Embed    — convert each chunk into a vector using Gemini
        5. Save     — persist the FAISS index to disk

    Returns:
        dict: Status information with keys:
            - status  (str): "success" or "error"
            - message (str): Human-readable result description
            - chunks  (int): Number of text chunks created
            - sources (int): Number of data sources processed
    """
    global _vector_store

    # --- Step 1: Collect text documents from all dashboard APIs ---
    raw_documents = collect_all_data()

    if not raw_documents:
        return {"status": "error", "message": "No data collected from APIs."}

    # --- Step 2: Convert raw dicts into LangChain Document objects ---
    # Each Document has page_content (the text) and metadata (the source label)
    langchain_documents = [
        Document(
            page_content=doc["text"],
            metadata={"source": doc["source"]},
        )
        for doc in raw_documents
    ]

    # --- Step 3: Split documents into smaller chunks ---
    # Smaller chunks give better retrieval accuracy because the AI can
    # find the exact piece of data relevant to a question, rather than
    # searching through large blocks of mixed information.
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,       # Maximum characters per chunk
        chunk_overlap=50,     # Characters shared between adjacent chunks
        separators=["\n\n", "\n", ". ", ", ", " "],
    )
    chunks = text_splitter.split_documents(langchain_documents)

    # --- Step 4: Embed chunks and build the FAISS vector store ---
    embeddings = _get_embeddings()

    # Delete the old index if it exists (clean re-ingestion)
    if os.path.exists(VECTOR_DB_DIR):
        shutil.rmtree(VECTOR_DB_DIR)

    # This sends every chunk to Gemini for embedding, then builds the index
    _vector_store = FAISS.from_documents(chunks, embeddings)

    # --- Step 5: Save the index to disk ---
    # This allows the index to survive server restarts without re-ingesting
    _vector_store.save_local(VECTOR_DB_DIR)

    return {
        "status":  "success",
        "message": f"Ingested {len(chunks)} chunks from {len(raw_documents)} data sources.",
        "chunks":  len(chunks),
        "sources": len(raw_documents),
    }


# =============================================================================
# Vector Store Loading
# =============================================================================

def _load_vector_store():
    """
    Load the FAISS vector store into memory if it is not already loaded.

    First checks if the store is already in memory (fast path).
    If not, checks if a saved index exists on disk and loads it.

    Returns:
        bool: True if the vector store is now available, False otherwise.
    """
    global _vector_store

    # Fast path: already loaded in memory
    if _vector_store is not None:
        return True

    # Try to load from disk
    if os.path.exists(VECTOR_DB_DIR):
        embeddings = _get_embeddings()
        _vector_store = FAISS.load_local(
            VECTOR_DB_DIR,
            embeddings,
            # Safe here because we created the index file ourselves
            allow_dangerous_deserialization=True,
        )
        return True

    # No index exists — user needs to click "Ingest Data" first
    return False


def is_ingested():
    """
    Check whether dashboard data has been ingested into the vector store.

    This is called by the /api/chatbot/status endpoint so the frontend
    can show a green "Ready" dot or an orange "No data loaded" indicator.

    Returns:
        bool: True if data is available for querying, False otherwise.
    """
    return _load_vector_store()


# =============================================================================
# RAG Query Pipeline
# =============================================================================

def ask(question):
    """
    Answer a user question using Retrieval-Augmented Generation (RAG).

    The RAG pipeline:
        1. Retrieve — find the 5 most relevant text chunks from FAISS
        2. Build    — combine retrieved chunks into a context string
        3. Prompt   — inject the context into the system prompt
        4. Generate — send the prompt + question to DeepSeek LLM
        5. Return   — package the answer and source labels

    Args:
        question (str): The user's natural-language question.

    Returns:
        dict: Response with keys:
            - answer  (str):        The AI-generated answer text
            - sources (list[str]):  Labels of data sources used
    """
    # Make sure the vector store is loaded before querying
    if not _load_vector_store():
        return {
            "answer": "⚠️ No data has been ingested yet. "
                      "Please click the **Ingest Data** button first.",
            "sources": [],
        }

    # --- Step 1: Retrieve the most relevant chunks ---
    retriever = _vector_store.as_retriever(search_kwargs={"k": 5})
    relevant_chunks = retriever.invoke(question)

    # --- Step 2: Build the context string ---
    # Join all retrieved chunks with a separator so the LLM can
    # distinguish between different pieces of information
    context = "\n\n---\n\n".join(
        chunk.page_content for chunk in relevant_chunks
    )

    # --- Step 3: Build the prompt messages ---
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
        {"role": "user",   "content": question},
    ]

    # --- Step 4: Send to the LLM and get the response ---
    llm = _get_llm()
    llm_response = llm.invoke(messages)

    # --- Step 5: Collect unique source labels for attribution ---
    source_labels = list({
        chunk.metadata.get("source", "Unknown")
        for chunk in relevant_chunks
    })

    return {
        "answer":  llm_response.content,
        "sources": source_labels,
    }
