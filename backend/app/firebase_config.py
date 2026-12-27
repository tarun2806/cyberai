import firebase_admin
from firebase_admin import credentials, firestore, auth
import os
import json
import tempfile

def get_firebase_credentials():
    """
    Get Firebase credentials from either:
    1. FIREBASE_CREDENTIALS environment variable (JSON string) - for cloud deployment
    2. serviceAccountKey.json file - for local development
    """
    # Check for environment variable first (used in cloud deployment)
    firebase_creds_env = os.environ.get('FIREBASE_CREDENTIALS')
    
    if firebase_creds_env:
        print("📦 Loading Firebase credentials from environment variable...")
        try:
            # Parse the JSON string
            creds_dict = json.loads(firebase_creds_env)
            return credentials.Certificate(creds_dict)
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse FIREBASE_CREDENTIALS: {e}")
            raise
    
    # Fall back to file-based credentials (local development)
    SERVICE_ACCOUNT_KEY = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        "serviceAccountKey.json"
    )
    
    print(f"📁 Loading Firebase credentials from file: {SERVICE_ACCOUNT_KEY}")
    
    if not os.path.exists(SERVICE_ACCOUNT_KEY):
        raise FileNotFoundError(
            f"Missing serviceAccountKey.json at {SERVICE_ACCOUNT_KEY}\n"
            "For cloud deployment, set the FIREBASE_CREDENTIALS environment variable."
        )
    
    return credentials.Certificate(SERVICE_ACCOUNT_KEY)

# Initialize Firebase
print("🔥 Initializing Firebase...")

try:
    if not firebase_admin._apps:
        cred = get_firebase_credentials()
        firebase_admin.initialize_app(cred)
        print("✅ Firebase Admin Initialized Successfully!")
except Exception as e:
    print(f"❌ Error initializing Firebase: {e}")
    raise e

# Expose clients
db = firestore.client()
# auth is already imported from firebase_admin
