# Frontend Setup & Production Guide

## ✅ Completed Enhancements

### 1. **API Integration**
- ✅ Fixed all API endpoints to match backend routes
- ✅ Added proper TypeScript types for API responses
- ✅ Implemented error handling for network failures
- ✅ Added response transformation for backend compatibility

### 2. **Error Handling**
- ✅ Created ErrorBoundary component for React error catching
- ✅ Added comprehensive error messages
- ✅ Implemented graceful fallbacks for API failures
- ✅ Added loading states throughout the application

### 3. **UX Enhancements**
- ✅ Modern, professional design system
- ✅ Smooth animations with Framer Motion
- ✅ Responsive design (mobile, tablet, desktop)
- ✅ Dark/Light theme support
- ✅ Toast notifications for user feedback
- ✅ Loading indicators for async operations

### 4. **Components**
- ✅ Landing page with split-screen design
- ✅ Dashboard with real-time stats
- ✅ Phishing detection page
- ✅ Malware detection page
- ✅ Network anomaly detection page
- ✅ AI Chatbot interface
- ✅ Settings page with all features
- ✅ Sidebar navigation
- ✅ Top notification bar

## 🔧 API Endpoints

### Phishing
- `POST /api/phishing/scan` - Scan URL
- `POST /api/phishing/analyze` - Analyze email

### Malware
- `POST /api/malware/scan` - Scan file

### Network
- `POST /api/network/analyze` - Analyze network event

### Settings
- `GET /api/settings/profile` - Get profile
- `PUT /api/settings/profile` - Update profile
- `GET /api/settings/security` - Get security settings
- `PUT /api/settings/security` - Update security settings
- `GET /api/settings/notifications` - Get notifications
- `PUT /api/settings/notifications` - Update notifications
- `POST /api/settings/password/change` - Change password

### Agent/Chatbot
- `POST /api/agent/chat` - Chat with AI agent
- `POST /api/agent/ask` - Ask agent for structured security response
- `GET /api/agent/status` - Agent status check

### Forensics
- `GET /api/forensics/verify` - Evidence chain integrity verification

### Decision / Accountability
- `POST /api/decision/{event_id}/attest` - Attest/approve analyst decision

### Analytics
- `GET /api/analytics/performance` - Performance stats
- `POST /api/analytics/outcome` - Record hindsight outcome

### Scenarios (Admin)
- `POST /api/scenarios/simulate/{event_id}` - Counterfactual what-if simulation

## 🚀 Getting Started

1. **Install Dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env.local
   # Edit .env.local with your Firebase and API credentials
   ```

3. **Run Development Server**
   ```bash
   npm run dev
   ```

4. **Build for Production**
   ```bash
   npm run build
   npm start
   ```

## 📝 Environment Variables

Required environment variables:
- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8000)
- `NEXT_PUBLIC_FIREBASE_API_KEY` - Firebase API key
- `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN` - Firebase auth domain
- `NEXT_PUBLIC_FIREBASE_PROJECT_ID` - Firebase project ID
- `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET` - Firebase storage bucket
- `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID` - Firebase messaging sender ID
- `NEXT_PUBLIC_FIREBASE_APP_ID` - Firebase app ID

## 🎨 Design System

The frontend uses a modern design system with:
- **Colors**: Slate-based palette with blue/purple accents
- **Typography**: Inter font family
- **Spacing**: Consistent 4px grid system
- **Components**: Reusable UI components in `components/ui/`
- **Animations**: Framer Motion for smooth transitions

## 🔒 Security Features

- Firebase Authentication integration
- JWT token management
- Role-based access control (RBAC)
- Secure API communication
- XSS protection
- CSRF protection via SameSite cookies

## 📱 Responsive Design

The application is fully responsive:
- **Mobile**: < 768px
- **Tablet**: 768px - 1024px
- **Desktop**: > 1024px

## 🐛 Error Handling

- ErrorBoundary catches React errors
- API errors are handled gracefully
- User-friendly error messages
- Automatic retry for failed requests
- Fallback UI for offline state

## 🚀 Performance

- Code splitting with Next.js
- Image optimization
- Lazy loading for components
- Efficient re-renders with React hooks
- WebSocket connection management

## 📚 Project Structure

```
frontend/
├── app/                    # Next.js app directory
│   ├── dashboard/         # Dashboard pages
│   ├── login/             # Login page
│   └── page.tsx           # Landing page
├── components/            # React components
│   ├── ui/               # UI components
│   └── ...               # Feature components
├── contexts/              # React contexts
├── hooks/                 # Custom hooks
├── lib/                   # Utilities
│   ├── api.ts            # API client
│   ├── firebase.ts       # Firebase config
│   └── config.ts         # App config
└── public/               # Static assets
```

## 🔄 Backend Integration

The frontend is fully integrated with the backend:
- All API endpoints match backend routes
- Response formats are properly handled
- Error responses are transformed for UI
- Authentication tokens are automatically included

## ✨ Next Steps

1. Add unit tests
2. Add E2E tests with Playwright
3. Implement caching strategy
4. Add analytics
5. Optimize bundle size
6. Add PWA support
