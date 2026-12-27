# Firebase Environment Variables for ThreatForgeAI
# ==================================================
# 
# To configure Firebase authentication:
# 
# 1. Go to https://console.firebase.google.com/
# 2. Select your project (threatforgeai-448d7)
# 3. Click on the gear icon (Settings) > Project Settings
# 4. Scroll down to "Your apps" section
# 5. If no web app exists, click "Add app" and select Web (</>)
# 6. Copy the API Key and App ID from the config
# 7. Create a file called .env.local in the frontend folder
# 8. Add these lines with your actual values:
#
#    NEXT_PUBLIC_FIREBASE_API_KEY=your_actual_api_key
#    NEXT_PUBLIC_FIREBASE_APP_ID=your_actual_app_id
#
# Firebase Console also requires enabling Authentication:
# 1. Go to Build > Authentication
# 2. Click "Get Started"
# 3. Enable "Email/Password" provider
# 4. Optionally enable "Email link (passwordless sign-in)"
#
# Project Configuration (already set in code):
# - Auth Domain: threatforgeai-448d7.firebaseapp.com
# - Project ID: threatforgeai-448d7
# - Storage Bucket: threatforgeai-448d7.firebasestorage.app
# - Messaging Sender ID: 390599877856
