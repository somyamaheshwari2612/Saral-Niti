# backend/routes/whatsapp.py
# ══════════════════════════════════════════════════════════════════════════════
# Saral Niti — Production WhatsApp Webhook Gateway for Citizen Welfare Outreach
# Supports:
# 1. Meta / WhatsApp Cloud API & Twilio WhatsApp formats (dual-mode)
# 2. Webhook verification challenge (GET hub.challenge / hub.verify_token)
# 3. Inbound message extraction (text, quick-replies, button payloads)
# 4. Multilingual Indic RAG & deterministic rulebook fallback (Hindi/English)
# 5. Twilio TwiML and Meta Graph API response generation
# ══════════════════════════════════════════════════════════════════════════════

import os
import re
import json
import logging
import requests
from flask import Blueprint, request, Response, jsonify
from routes.chatbot import generate_grounded_response

whatsapp_bp = Blueprint("whatsapp", __name__)
logger = logging.getLogger("saral_whatsapp")

# Config from environment
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "saral_niti_wa_verify_2026")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v20.0")

# ══════════════════════════════════════════════════════════════════════════════
# 1. WEBHOOK VERIFICATION (Required by Meta WhatsApp Cloud API)
# ══════════════════════════════════════════════════════════════════════════════
@whatsapp_bp.route("/api/whatsapp/webhook", methods=["GET"])
@whatsapp_bp.route("/webhook/whatsapp", methods=["GET"])
def verify_webhook():
    """
    Handles Meta's initial verification challenge handshake.
    GET /api/whatsapp/webhook?hub.mode=subscribe&hub.challenge=...&hub.verify_token=...
    """
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == WHATSAPP_VERIFY_TOKEN:
        logger.info("WhatsApp webhook verified successfully.")
        return Response(challenge, status=200, mimetype="text/plain")

    logger.warning("WhatsApp webhook verification failed. Token mismatch.")
    return jsonify({"error": "Forbidden: Token mismatch"}), 403


# ══════════════════════════════════════════════════════════════════════════════
# 2. INBOUND MESSAGE PROCESSING (Dual-Mode: Meta Cloud API + Twilio)
# ══════════════════════════════════════════════════════════════════════════════
@whatsapp_bp.route("/api/whatsapp/webhook", methods=["POST"])
@whatsapp_bp.route("/webhook/whatsapp", methods=["POST"])
def incoming_message():
    """
    Handles incoming messages from WhatsApp users.
    Auto-detects:
      A. Twilio format (application/x-www-form-urlencoded: Body, From, To)
      B. Meta WhatsApp Cloud API format (JSON with entry -> changes -> messages)
    """
    try:
        # ──────────────────────────────────────────────────────────────────────
        # A. TWILIO FORMAT DETECTION
        # ──────────────────────────────────────────────────────────────────────
        if request.form and "Body" in request.form:
            from_number = request.form.get("From", "").replace("whatsapp:", "").strip()
            user_text = request.form.get("Body", "").strip()
            
            logger.info("Inbound Twilio WhatsApp message from %s: %s", from_number, user_text)
            reply_text = process_citizen_query(user_text, from_number)
            
            # Format XML TwiML Response
            twiml_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{escape_xml(reply_text)}</Message>
</Response>"""
            return Response(twiml_xml, status=200, mimetype="application/xml")

        # ──────────────────────────────────────────────────────────────────────
        # B. META CLOUD API FORMAT DETECTION
        # ──────────────────────────────────────────────────────────────────────
        data = request.get_json(silent=True) or {}
        entry = (data.get("entry") or [{}])[0]
        changes = (entry.get("changes") or [{}])[0]
        value = changes.get("value") or {}
        messages = value.get("messages") or []

        if not messages:
            # Acknowledgement for status updates / deliveries
            return jsonify({"status": "received", "action": "ignored_status"}), 200

        msg_obj = messages[0]
        from_number = msg_obj.get("from", "")
        msg_type = msg_obj.get("type", "")

        # Extract text from plain text or interactive button clicks
        user_text = ""
        if msg_type == "text":
            user_text = msg_obj.get("text", {}).get("body", "").strip()
        elif msg_type == "interactive":
            interactive = msg_obj.get("interactive", {})
            user_text = (
                interactive.get("button_reply", {}).get("title")
                or interactive.get("list_reply", {}).get("title")
                or interactive.get("button_reply", {}).get("id")
                or ""
            ).strip()
        elif msg_type == "button":
            user_text = msg_obj.get("button", {}).get("text", "").strip()
        elif msg_type == "audio":
            user_text = "kisan scheme"  # default fallback prompt for voice note reminder

        if not user_text:
            return jsonify({"status": "ignored", "reason": "empty_or_unsupported_media"}), 200

        logger.info("Inbound Meta WhatsApp message from %s: %s", from_number, user_text)
        reply_text = process_citizen_query(user_text, from_number)

        # Dispatch outgoing WhatsApp message via Meta Graph API if token is configured
        if WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID:
            send_meta_whatsapp_message(from_number, reply_text)

        return jsonify({"status": "success", "reply": reply_text}), 200

    except Exception as e:
        logger.error("Error processing WhatsApp webhook: %s", str(e), exc_info=True)
        return jsonify({"error": "Internal processing error", "details": str(e)}), 500


# ══════════════════════════════════════════════════════════════════════════════
# 3. CITIZEN QUERY DISPATCHER (Multilingual RAG + WhatsApp Formatter)
# ══════════════════════════════════════════════════════════════════════════════
def process_citizen_query(user_text, from_number=""):
    """
    Routes citizen WhatsApp query into Saral Niti RAG engine.
    Formats responses cleanly for WhatsApp's text limits and bold markdown (*bold*).
    """
    norm_text = user_text.strip().lower()

    # WhatsApp Quick Menu Greeting
    if norm_text in ("hi", "hello", "namaste", "start", "help", "menu", "yojana", "योजना"):
        return (
            "🙏 *नमस्ते / Welcome to Saral Niti (सरल नीति)* 🇮🇳\n\n"
            "आप WhatsApp पर सरकारी योजनाओं की जानकारी और पात्रता जांच सकते हैं।\n\n"
            "*उदाहरण के लिए ऐसे सवाल पूछें:*\n"
            "• *किसान* — PM-KISAN, खाद, बीज, फसल बीमा\n"
            "• *छात्रवृत्ति* — 10th/12th/कॉलेज छात्रवृत्ति योजनाएं\n"
            "• *स्वास्थ्य* — आयुष्मान भारत ₹5 लाख कार्ड\n"
            "• *आवास* — PM आवास योजना (मकान सहायता)\n"
            "• *लोन* — मुद्रा लोन (Mudra Loan), PM SVANidhi\n"
            "• *पेंशन* — वृद्धावस्था, विधवा, दिव्यांग पेंशन\n\n"
            "👉 अपना सवाल हिंदी, Hinglish या English में लिखकर भेजें!"
        )

    # Core grounded response from chatbot RAG engine
    response_data = generate_grounded_response(user_text, history=[], lang="auto")
    reply_markdown = response_data.get("reply", "")

    # Convert standard markdown bold (**text**) to WhatsApp bold (*text*)
    reply_wa = re.sub(r'\*\*(.*?)\*\*', r'*\1*', reply_markdown)

    # WhatsApp header and footer formatting
    disclaimer = (
        "\n\n─────────────────────\n"
        "🔗 *आधिकारिक पोर्टल:* https://www.myscheme.gov.in\n"
        "⚠️ *सतर्कता:* सरल नीति किसी भी सेवा के लिए पैसे नहीं मांगता।"
    )

    # Truncate to stay comfortably within WhatsApp's 4096 character limit
    final_reply = reply_wa[:3500] + disclaimer
    return final_reply


# ══════════════════════════════════════════════════════════════════════════════
# 4. META GRAPH API DISPATCHER
# ══════════════════════════════════════════════════════════════════════════════
def send_meta_whatsapp_message(to_number, text_content):
    """
    Sends an outbound message to a citizen WhatsApp number using Meta Graph API.
    """
    url = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_number,
        "type": "text",
        "text": {"preview_url": False, "body": text_content}
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=8)
        if res.status_code not in (200, 201):
            logger.error("Meta WhatsApp dispatch failed (%d): %s", res.status_code, res.text)
        return res.status_code in (200, 201)
    except Exception as e:
        logger.error("Exception sending Meta WhatsApp message: %s", str(e))
        return False


def escape_xml(s):
    """Escapes XML entities for safe Twilio TwiML rendering."""
    if not s:
        return ""
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )

