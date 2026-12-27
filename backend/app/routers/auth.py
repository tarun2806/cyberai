from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_admin import auth
from app.firebase_config import db

router = APIRouter()
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Example: Get current user info from token
@router.get("/users/me")
async def read_users_me(user: dict = Depends(get_current_user)):
    return {
        "uid": user.get("uid"),
        "email": user.get("email"),
        "provider": user.get("firebase", {}).get("sign_in_provider")
    }

# Admin: List users (fetched from Firebase Auth)
@router.get("/users")
async def list_users(user: dict = Depends(get_current_user)):
    # In a real app, check if 'user' has admin role claim
    try:
        page = auth.list_users()
        users = []
        for u in page.users:
            users.append({
                "uid": u.uid,
                "email": u.email,
                "display_name": u.display_name,
                "disabled": u.disabled
            })
        return users
    except Exception as e:
         raise HTTPException(status_code=500, detail=str(e))
