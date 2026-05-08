# =============================================================================
# chatbot/routes.py — Chatbot API Endpoints (Flask Blueprint)
# =============================================================================
# This module defines a Flask Blueprint that exposes three REST API
# endpoints for the AI chatbot. The Blueprint is registered in app.py
# and all routes are prefixed with /api/chatbot/.
#
# Endpoints:
#   POST /api/chatbot/ingest  — Trigger data ingestion into FAISS
#   POST /api/chatbot/ask     — Send a question and get an AI answer
#   GET  /api/chatbot/status  — Check if data has been ingested
# =============================================================================

from flask import Blueprint, jsonify, request

from chatbot.rag_engine import ask, ingest_data, is_ingested


# Create a Blueprint named "chatbot" with URL prefix "/api/chatbot"
# This groups all chatbot routes together, separate from the main app
chatbot_bp = Blueprint("chatbot", __name__, url_prefix="/api/chatbot")


# =============================================================================
# POST /api/chatbot/ingest — Ingest Dashboard Data
# =============================================================================

@chatbot_bp.route("/ingest", methods=["POST"])
def ingest():
    """
    Trigger data ingestion into the FAISS vector store.

    Called when the user clicks the "⚡ Ingest Data" button in the chat UI.
    Fetches all dashboard API data, embeds it, and saves to FAISS.

    Returns:
        200: {"status": "success", "message": "...", "chunks": N, "sources": N}
        500: {"status": "error", "message": "..."} if something goes wrong
    """
    try:
        result = ingest_data()
        return jsonify(result)
    except Exception as error:
        return jsonify({"status": "error", "message": str(error)}), 500


# =============================================================================
# POST /api/chatbot/ask — Ask a Question
# =============================================================================

@chatbot_bp.route("/ask", methods=["POST"])
def ask_question():
    """
    Send a question to the RAG chatbot and receive an AI-generated answer.

    The request body must be JSON with a "question" field:
        {"question": "What is the total revenue?"}

    Returns:
        200: {"answer": "...", "sources": ["KPIs", "Monthly Revenue", ...]}
        400: {"error": "Missing 'question' field."} if question is not provided
        500: {"error": "..."} if something goes wrong
    """
    # Parse the JSON body from the request
    request_data = request.get_json()

    # Validate that the question field exists and is not empty
    if not request_data or not request_data.get("question"):
        return jsonify({"error": "Missing 'question' field."}), 400

    try:
        question = request_data["question"]
        result = ask(question)
        return jsonify(result)
    except Exception as error:
        return jsonify({"error": str(error)}), 500


# =============================================================================
# GET /api/chatbot/status — Check Ingestion Status
# =============================================================================

@chatbot_bp.route("/status", methods=["GET"])
def status():
    """
    Check whether the vector store has been populated with data.

    The frontend calls this when the chat window opens to determine
    whether to show a green "Ready" dot or an orange "No data" indicator.

    Returns:
        200: {"ingested": true} or {"ingested": false}
    """
    return jsonify({"ingested": is_ingested()})
