from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel
from typing import Optional
from app.firebase_config import db
from datetime import datetime

router = APIRouter()

class FeedbackRequest(BaseModel):
    threat_id: Optional[str] = None  # Changed to string for Firestore ID, optional if just reporting
    is_false_positive: bool
    correction_label: Optional[str] = None
    content: Optional[str] = None   # What was scanned (URL/File hash)
    source: Optional[str] = None    # Phishing/Malware

@router.post("/submit")
def submit_feedback(feedback: FeedbackRequest):
    try:
        # Create a feedback document
        feedback_data = feedback.dict()
        feedback_data["timestamp"] = datetime.utcnow()
        
        # If we have a threat_id, we could try to update the original log
        if feedback.threat_id:
            try:
                # Attempt to update original log if it existed
                # (This assumes logs are being saved, which we will implement later)
                doc_ref = db.collection("threat_logs").document(feedback.threat_id)
                doc_ref.update({"is_false_positive": feedback.is_false_positive})
            except Exception:
                # If log not found, just proceed to save the feedback report
                pass

        # Save the feedback report separately
        db.collection("feedback").add(feedback_data)
        
        # 3. "Active Learning" Simulation trigger
        if feedback.is_false_positive:
            print(f"Active Learning Triggered: User flagged False Positive.")
        
        return {"status": "Feedback received", "details": "Model flagged for retraining"}

    except Exception as e:
        print(f"Error saving feedback: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
