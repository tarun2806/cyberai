from fastapi import APIRouter, HTTPException, Depends, Request
import logging

from ..security.rbac import require_roles, Role, get_current_user_role, require_viewer
from ..db.session import get_db
from ..db.crud import (
    get_user_preferences,
    update_user_preferences,
    create_user_preferences,
    create_audit_log
)
from ..schemas import (
    ProfileUpdateRequest,
    PasswordChangeRequest,
    NotificationPreferencesRequest,
    SecuritySettingsRequest,
)
from sqlalchemy.orm import Session
import firebase_admin.auth as firebase_auth

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/profile", dependencies=[Depends(require_viewer)])
async def get_profile(request: Request, db: Session = Depends(get_db)):
    """
    Get current user's profile information.
    """
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        email = user.get('email')
        uid = user.get('uid')

        try:
            firebase_user = firebase_auth.get_user(uid)
        except Exception as e:
            logger.error(f"Error fetching Firebase user {uid}: {e}")
            raise HTTPException(status_code=404, detail="User not found")

        preferences = get_user_preferences(db, uid)

        profile_data = {
            "name": preferences.display_name if preferences else (firebase_user.display_name or email.split('@')[0] if email else ''),
            "email": firebase_user.email or email,
            "phone": preferences.phone if preferences else (firebase_user.phone_number or ''),
            "organization": preferences.organization if preferences else '',
            "role": user.get('role', Role.VIEWER.value),
            "emailVerified": firebase_user.email_verified,
            "lastLogin": firebase_user.metadata.last_sign_in_timestamp,
            "createdAt": firebase_user.metadata.creation_timestamp,
        }

        return profile_data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting profile: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get profile")

@router.put("/profile", dependencies=[Depends(require_viewer)])
async def update_profile(
    request: Request,
    profile_update: ProfileUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Update current user's profile information.
    """
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        email = user.get('email')

        preferences_data = {}
        if profile_update.displayName is not None:
            preferences_data["display_name"] = profile_update.displayName
        if profile_update.phone is not None:
            preferences_data["phone"] = profile_update.phone
        if profile_update.organization is not None:
            preferences_data["organization"] = profile_update.organization

        if preferences_data:
            update_user_preferences(db, uid, preferences_data)

            if profile_update.displayName is not None:
                try:
                    firebase_auth.update_user(uid, display_name=profile_update.displayName)
                except Exception as e:
                    logger.warning(f"Failed to update Firebase display name: {e}")

            try:
                create_audit_log(db, {
                    "user_id": uid,
                    "user_email": email,
                    "action": "profile_update",
                    "resource": "/api/settings/profile",
                    "ip_address": request.client.host if request.client else None,
                    "user_agent": request.headers.get("user-agent"),
                    "success": True,
                    "metadata": preferences_data
                })
            except Exception as e:
                logger.warning(f"Failed to create audit log: {e}")

        return {"message": "Profile updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update profile")

@router.post("/password/change", dependencies=[Depends(require_viewer)])
async def change_password(
    request: Request,
    password_change: PasswordChangeRequest,
    db: Session = Depends(get_db)
):
    """
    Change user password.
    """
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        email = user.get('email')

        if not password_change.newPassword or len(password_change.newPassword) < 8:
            raise HTTPException(status_code=400, detail="New password must be at least 8 characters long")

        try:
            firebase_auth.update_user(uid, password=password_change.newPassword)
        except Exception as e:
            logger.error("Failed to update password in Firebase: error_type=%s", type(e).__name__)
            raise HTTPException(status_code=400, detail="Password update failed")

        try:
            create_audit_log(db, {
                "user_id": uid,
                "user_email": email,
                "action": "password_change",
                "resource": "/api/settings/password/change",
                "ip_address": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
                "success": True,
                "metadata": {"note": "Password change completed successfully"}
            })
        except Exception as e:
            logger.warning(f"Failed to create audit log: {e}")

        return {
            "message": "Password updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error changing password: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to change password")

@router.get("/notifications", dependencies=[Depends(require_viewer)])
async def get_notification_preferences(
    request: Request,
    db: Session = Depends(get_db)
):
    """Get user notification preferences."""
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        preferences = get_user_preferences(db, uid)

        if preferences:
            return {
                "emailAlerts": preferences.email_alerts,
                "pushNotifications": preferences.push_notifications,
                "threatAlerts": preferences.threat_alerts,
                "weeklyReport": preferences.weekly_report
            }
        else:
            return {
                "emailAlerts": True,
                "pushNotifications": False,
                "threatAlerts": True,
                "weeklyReport": True
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting notification preferences: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get notification preferences")

@router.put("/notifications", dependencies=[Depends(require_viewer)])
async def update_notification_preferences(
    request: Request,
    preferences: NotificationPreferencesRequest,
    db: Session = Depends(get_db)
):
    """Update user notification preferences."""
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        email = user.get('email')

        preferences_data = {}
        if preferences.emailAlerts is not None:
            preferences_data["email_alerts"] = preferences.emailAlerts
        if preferences.pushNotifications is not None:
            preferences_data["push_notifications"] = preferences.pushNotifications
        if preferences.threatAlerts is not None:
            preferences_data["threat_alerts"] = preferences.threatAlerts
        if preferences.weeklyReport is not None:
            preferences_data["weekly_report"] = preferences.weeklyReport

        if preferences_data:
            update_user_preferences(db, uid, preferences_data)

            try:
                create_audit_log(db, {
                    "user_id": uid,
                    "user_email": email,
                    "action": "notification_preferences_update",
                    "resource": "/api/settings/notifications",
                    "ip_address": request.client.host if request.client else None,
                    "user_agent": request.headers.get("user-agent"),
                    "success": True,
                    "metadata": preferences_data
                })
            except Exception as e:
                logger.warning(f"Failed to create audit log: {e}")

        return {"message": "Notification preferences updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating notification preferences: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update notification preferences")

@router.get("/security", dependencies=[Depends(require_viewer)])
async def get_security_settings(
    request: Request,
    db: Session = Depends(get_db)
):
    """Get user security settings."""
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        preferences = get_user_preferences(db, uid)

        if preferences:
            return {
                "twoFactorEnabled": preferences.two_factor_enabled,
                "sessionTimeout": preferences.session_timeout,
                "loginAlerts": preferences.login_alerts
            }
        else:
            return {
                "twoFactorEnabled": False,
                "sessionTimeout": 3600,
                "loginAlerts": True
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting security settings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get security settings")

@router.put("/security", dependencies=[Depends(require_viewer)])
async def update_security_settings(
    request: Request,
    security_settings: SecuritySettingsRequest,
    db: Session = Depends(get_db)
):
    """Update user security settings."""
    try:
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")

        uid = user.get('uid')
        email = user.get('email')

        preferences_data = {}
        if security_settings.twoFactorEnabled is not None:
            preferences_data["two_factor_enabled"] = security_settings.twoFactorEnabled
        if security_settings.sessionTimeout is not None:
            preferences_data["session_timeout"] = security_settings.sessionTimeout
        if security_settings.loginAlerts is not None:
            preferences_data["login_alerts"] = security_settings.loginAlerts

        if preferences_data:
            update_user_preferences(db, uid, preferences_data)

            try:
                create_audit_log(db, {
                    "user_id": uid,
                    "user_email": email,
                    "action": "security_settings_update",
                    "resource": "/api/settings/security",
                    "ip_address": request.client.host if request.client else None,
                    "user_agent": request.headers.get("user-agent"),
                    "success": True,
                    "metadata": preferences_data
                })
            except Exception as e:
                logger.warning(f"Failed to create audit log: {e}")

        return {"message": "Security settings updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating security settings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update security settings")
