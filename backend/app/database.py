from app.firebase_config import db

# Dependency for FastAPI routes
def get_db():
    return db

# No longer using SQL tables, so init_db is just a placeholder or can be removed.
def init_db():
    print("✅ Firebase Firestore is ready (No SQL migration needed).")
