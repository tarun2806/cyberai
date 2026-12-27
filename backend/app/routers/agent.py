import os
import google.generativeai as genai
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

# --- Configuration ---
API_KEY = os.environ.get("GEMINI_API_KEY", "")

model = None
if API_KEY:
    try:
        genai.configure(api_key=API_KEY)
        # Using 'gemini-2.0-flash' as it is available in the current region/API version
        model = genai.GenerativeModel('gemini-2.0-flash')
        print("✅ Google Gemini AI successfully configured")
    except Exception as e:
        print(f"❌ Error configuring Gemini AI: {e}")
        model = None
else:
    print("⚠️ GEMINI_API_KEY is not set; AI Agent responses are disabled.")

# --- Models ---
class ChatMessage(BaseModel):
    role: str # 'user' or 'model'
    content: str

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = []

class ChatResponse(BaseModel):
    response: str

# --- System Prompt ---
SYSTEM_PROMPT = """
You are ThreatForgeAI, an elite Cybersecurity SOC Assistant.
Your goal is to assist security analysts in detecting, understanding, and mitigating cyber threats.

GUIDELINES:
1. Be technical but clear. Explain concepts like "SQL Injection", "Ransomware", or "Buffer Overflow" precisely.
2. If the user provides a log or code snippet, analyze it for vulnerabilities.
3. Use Markdown formatting (bold, code blocks) to make your responses easy to read.
4. If asked about "ThreatForge", you are the internal AI engine of this platform.
5. Do NOT help with illegal activities (e.g., "How do I hack my neighbor?"). Refuse such requests politely but firmly.
6. Provide actionable remediation steps when a threat is identified.

Current System Status:
- Phishing Detection: Active
- Malware Sandbox: Active
- Network Monitor: Active
"""

@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    if not model:
        return ChatResponse(response="⚠️ AI System is offline. Please check API Key configuration.")

    try:
        # Construct the chat history for Gemini
        # We start with the system prompt context
        chat_context = []
        
        # Add history (limit to last 10 messages to save tokens/context)
        recent_history = request.history[-10:]
        
        # Start a chat session
        chat = model.start_chat(history=[
            {"role": "user", "parts": [SYSTEM_PROMPT]},
            {"role": "model", "parts": ["Understood. I am ThreatForgeAI, ready to assist with cybersecurity operations."]}
        ])
        
        # Add previous messages from the frontend history to the session
        # Note: Gemini expects 'user' and 'model' roles.
        for msg in recent_history:
            role = "user" if msg.role == "user" else "model"
            chat.history.append({"role": role, "parts": [msg.content]})

        # Send the new message
        response = chat.send_message(request.message)
        
        return ChatResponse(response=response.text)

    except Exception as e:
        print(f"Gemini Error: {e}")
        return ChatResponse(response=f"🚫 AI Error: {str(e)}. Please try again.")

@router.get("/status")
async def get_agent_status():
    return {
        "status": "online" if model else "offline",
        "model": "Google Gemini 1.5 Flash",
        "capabilities": [
            "Threat Analysis",
            "Code Review",
            "Log Interpretation",
            "Remediation Advice"
        ]
    }
