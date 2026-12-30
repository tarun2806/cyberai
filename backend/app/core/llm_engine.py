import os
import asyncio
import logging
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)

class LLMEngine:
    """
    LLMEngine: Handles integration with advanced models (Gemini, OpenAI).
    Provides deep forensic reasoning and security advice.
    """
    
    def __init__(self):
        self.gemini_available = False
        self.openai_available = False
        
        # Try to initialize Gemini
        try:
            import google.generativeai as genai
            api_key = os.environ.get("GEMINI_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                self.gemini_model = genai.GenerativeModel('gemini-1.5-pro')
                self.gemini_available = True
                logger.info("[LLM] Gemini 1.5 Pro initialized")
        except ImportError:
            logger.warning("[LLM] google-generativeai not installed")
        except Exception as e:
            logger.error(f"[LLM] Gemini init failed: {e}")

        # Try to initialize OpenAI as fallback
        if not self.gemini_available:
            try:
                from openai import OpenAI
                api_key = os.environ.get("OPENAI_API_KEY")
                if api_key:
                    self.openai_client = OpenAI(api_key=api_key)
                    self.openai_available = True
                    logger.info("[LLM] OpenAI GPT-4o initialized")
            except ImportError:
                logger.warning("[LLM] openai not installed")
            except Exception as e:
                logger.error(f"[LLM] OpenAI init failed: {e}")

    async def get_security_advice(self, message: str, context: Optional[Dict[str, Any]] = None, mode: str = "analyst") -> str:
        """
        Generates security advice using an advanced model.
        """
        prompt = self._build_chat_prompt(message, context, mode)
        
        if self.gemini_available:
            try:
                # SDK calls are synchronous — keep them off the event loop.
                response = await asyncio.to_thread(self.gemini_model.generate_content, prompt)
                return response.text.strip()
            except Exception as e:
                logger.error(f"[LLM] Gemini generation failed: {e}")

        if self.openai_available:
            try:
                response = await asyncio.to_thread(
                    self.openai_client.chat.completions.create,
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error(f"[LLM] OpenAI generation failed: {e}")
        
        # Ultimate Fallback: High-quality heuristic response
        return self._generate_simulated_advanced_response(message, context, mode)

    async def analyze_threat_forensics(self, context: Dict[str, Any], mode: str = "analyst") -> Dict[str, Any]:
        """
        Performs deep forensic analysis of a threat context.
        """
        prompt = self._build_forensic_prompt(context, mode)
        
        raw_response = ""
        if self.gemini_available:
            try:
                response = await asyncio.to_thread(self.gemini_model.generate_content, prompt)
                raw_response = response.text.strip()
            except Exception as e:
                logger.error(f"[LLM] Gemini forensic failed: {e}")

        if not raw_response and self.openai_available:
            try:
                response = await asyncio.to_thread(
                    self.openai_client.chat.completions.create,
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}],
                )
                raw_response = response.choices[0].message.content.strip()
            except Exception as e:
                logger.error(f"[LLM] OpenAI forensic failed: {e}")

        if raw_response:
            return self._parse_llm_response(raw_response)
        
        return {
            "analysis": "Advanced model analysis is currently unavailable. Using heuristic reasoning.",
            "recommendation": "Perform manual forensic sweep of the source IP.",
            "risk_factors": ["High Score", "Temporal Anomaly"]
        }

    def _build_chat_prompt(self, message: str, context: Optional[Dict[str, Any]], mode: str) -> str:
        base_prompt = f"""
        You are CyberAI, an advanced Cybersecurity AI Assistant.
        User Role: {mode}
        
        Context: {json.dumps(context) if context else "No specific threat context provided."}
        
        User Question: {message}
        
        Provide professional, accurate, and actionable security advice. 
        If it's an 'executive' mode, keep it high-level and focus on business impact.
        If it's an 'analyst' mode, be technical and specific.
        """
        return base_prompt

    def _build_forensic_prompt(self, context: Dict[str, Any], mode: str) -> str:
        return f"""
        Perform a deep forensic analysis of the following security event:
        {json.dumps(context)}
        
        Provide a structured response with:
        1. Comprehensive Analysis
        2. Immediate Recommendations
        3. Key Risk Factors
        
        Format the output as clear Markdown.
        """

    def _parse_llm_response(self, text: str) -> Dict[str, Any]:
        # Simple parser for structured LLM output
        return {
            "analysis": text,
            "recommendation": "See analysis for details.",
            "risk_factors": ["Extracted from AI analysis"]
        }

    def _generate_simulated_advanced_response(self, message: str, context: Optional[Dict[str, Any]], mode: str) -> str:
        """Truthful offline fallback when no external LLM provider is configured."""
        responses = {
            "phishing": "Offline guidance (LLM unavailable): review the URL structure, sender authentication, and phishing model score before taking action. Automated blocking is disabled by policy.",
            "malware": "Offline guidance (LLM unavailable): malware detection is alert-only (no automated isolation or quarantine is executed). Review the PE scan evidence, hashes, and analyst triage notes.",
            "network": "Offline guidance (LLM unavailable): inspect the flagged flow evidence, source/destination telemetry, and temporal context. Automated blocking is disabled by policy.",
            "default": "No external LLM provider is currently configured. Review structured detection evidence and canonical alerts directly in the SOC dashboard."
        }
        
        text = message.lower()
        if "phishing" in text: return responses["phishing"]
        if "malware" in text or "virus" in text: return responses["malware"]
        if "network" in text or "traffic" in text: return responses["network"]
        return responses["default"]

llm = LLMEngine()
