import json
import logging
import os
import re
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


RULES = (
    (r"\b(reset|forgot|change)\b.*\bpassword\b|\bpassword reset\b",
     "Ask the administrator in this conversation for help recovering your account. Never send your password in chat."),
    (r"\b(can.t|cannot|unable to|trouble)\b.*\b(log ?in|sign ?in)\b|\blogin (problem|error)\b",
     "Check your username and password on the sign-in page. If the error persists, ask the administrator to verify your account."),
    (r"\b(register|sign up|create an? account)\b",
     "Choose Register on the sign-in page and enter your name, username and a password of at least eight characters."),
    (r"\b(kwh|kilowatt.hour)\b.*\b(mean|stands for|unit)\b|\bwhat (is|does)\b.*\bkwh\b",
     "A kilowatt-hour (kWh) measures energy. A 1 kW device running for one hour uses 1 kWh."),
    (r"\b(time ?zone|utc|wrong hour|clock)\b",
     "The daily chart uses UTC. Convert the local time to UTC to find the corresponding bar."),
    (r"\b(alerts?|notifications?|overconsumption|threshold|consumption limit|maximum consumption)\b",
     "An alert appears when a device's hourly total exceeds its configured limit in kWh. Ask the administrator to change that limit."),
    (r"\b(missing|no|zero|empty)\b.*\b(readings?|data|bars?|consumption)\b",
     "Select the right device and UTC date, then click Refresh. An hour without readings appears as zero."),
    (r"\b(history|historical|chart|graph|calendar)\b",
     "Open Daily Energy Consumption on your dashboard. Select a device and date to see the 24 hourly totals in kWh."),
    (r"\b(missing|add|new|assign|remove|lost)\b.*\b(devices?|meters?)\b|\bno (devices?|meters?)\b",
     "Only assigned devices appear on your dashboard. Ask the administrator to verify the meter assignment, then refresh the page."),
    (r"\b(ten|10)\s*[- ]?minutes?\b|\b(reading|measurement) interval\b",
     "Each reading covers 10 minutes. Monitoring adds its kWh to the hour in which that interval starts."),
    (r"\b(save energy|reduce consumption|energy savings?|lower my usage)\b",
     "Compare your largest hourly bars, then check which appliances were running. Scheduling flexible loads outside those hours can reduce peaks."),
    (r"\b(human|administrator|admin|support agent)\b",
     "Your message is already in the administrator's support inbox. Their replies will appear in this conversation."),
)

UNAVAILABLE = "The automated assistant is unavailable. Your message is in the administrator's inbox."
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
BASE_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com").rstrip("/")


def rule_answer(message):
    return next((answer for pattern, answer in RULES if re.search(pattern, message, re.IGNORECASE)), None)


def gemini_answer(message):
    if not API_KEY:
        return UNAVAILABLE
    payload = {
        "systemInstruction": {"parts": [{"text": (
            "You are a support assistant for the Energy Management System. Answer in English in at most "
            "three sentences. Clients see hourly kWh for their own meters in UTC. Administrators manage accounts "
            "and assignments. You cannot access account or meter data or perform actions. Direct account-specific "
            "questions to the administrator in the support chat."
        )}]},
        "contents": [{"role": "user", "parts": [{"text": message}]}],
        "generationConfig": {"maxOutputTokens": 350},
    }
    request = Request(
        f"{BASE_URL}/v1beta/models/{quote(MODEL, safe='')}:generateContent",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": API_KEY},
        method="POST",
    )
    try:
        with urlopen(request, timeout=7) as reply:
            response = json.load(reply)
        parts = response["candidates"][0]["content"]["parts"]
        answer = " ".join(part["text"] for part in parts if "text" in part and not part.get("thought"))
        return answer.strip()[:2000] or UNAVAILABLE
    except (URLError, TimeoutError, KeyError, IndexError, ValueError, TypeError) as error:
        logging.warning("Gemini request failed (%s)", type(error).__name__)
        return UNAVAILABLE
