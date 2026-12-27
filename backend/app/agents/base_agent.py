import logging
import time
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    """
    Base class for all Cybersecurity Agents.
    Implements the Observe -> Decide -> Act loop.
    NOTE: This agent does NOT learn online. Behavior is determined by frozen models.
    """
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"Agent.{name}")
        self.threat_store = None # Will be linked to StateEngine/DB

    @abstractmethod
    def observe(self, raw_data: dict):
        """Pre-process and extract features from raw telemetry."""
        pass

    @abstractmethod
    async def decide(self, features: dict) -> dict:
        """Execute ML/DL models and determine threat probability."""
        pass

    @abstractmethod
    def act(self, decision: dict) -> dict:
        """Perform autonomous mitigation (Block/Kill/Alert)."""
        pass

    def record_feedback(self, feedback: dict):
        """
        STRICT AUDIT NOTE: This agent is STATIC and does NOT learn online.
        Feedback is recorded for manual model retraining only.
        
        TODO: Future implementation of online learning is disabled to ensure deterministic SOC behavior.
        """
        pass

    def run_pipeline(self, data: dict):
        """Standard execution flow for unified telemetry processing."""
        self.logger.info(f"[*] {self.name} received new event telemetry...")
        obs = self.observe(data)
        
        # This will be called via an async loop in the SOC
        return obs
