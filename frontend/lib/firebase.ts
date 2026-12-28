import { initializeApp, getApps } from 'firebase/app'
import {
    getAuth,
    signInWithEmailAndPassword,
    createUserWithEmailAndPassword,
    sendEmailVerification,
    sendPasswordResetEmail,
    signOut,
    updateProfile,
    onAuthStateChanged,
    User,
    GoogleAuthProvider,
    signInWithPopup,
    signInWithPhoneNumber,
    RecaptchaVerifier,
    ConfirmationResult,
    EmailAuthProvider,
    reauthenticateWithCredential,
    connectAuthEmulator
} from 'firebase/auth'
import {
    getFirestore,
    doc,
    setDoc,
    getDoc,
    updateDoc,
    collection,
    getDocs,
    query,
    orderBy,
    serverTimestamp
} from 'firebase/firestore'

// Firebase configuration from environment variables
// SECURITY: Never commit actual credentials. Use .env.local for development.
const firebaseConfig = {
    apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
    authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
    projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
    storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
    messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
    appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
    measurementId: process.env.NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID
}

// Validate required Firebase config
const hasFirebaseConfig = Boolean(
    firebaseConfig.apiKey &&
    firebaseConfig.apiKey !== 'undefined' &&
    firebaseConfig.authDomain &&
    firebaseConfig.projectId
)
if (!hasFirebaseConfig) {
    console.warn('Firebase configuration is missing. Please check your .env.local file.')
}

// Initialize Firebase only when configured
const app = hasFirebaseConfig
    ? (getApps().length === 0 ? initializeApp(firebaseConfig) : getApps()[0])
    : null
export const auth = app ? getAuth(app) : null as any
// Explicitly test-only: cannot activate in production builds.
if (
    auth &&
    process.env.NODE_ENV !== 'production' &&
    process.env.NEXT_PUBLIC_FIREBASE_AUTH_EMULATOR_HOST
) {
    try {
        const host = process.env.NEXT_PUBLIC_FIREBASE_AUTH_EMULATOR_HOST
        const url = host.startsWith('http') ? host : `http://${host}`
        connectAuthEmulator(auth, url, { disableWarnings: true })
    } catch {
        // Already connected during HMR
    }
}
export const db = app ? getFirestore(app) : null as any

// User profile interface
export interface UserProfile {
    uid: string
    email: string
    displayName: string
    role: 'admin' | 'user'
    emailVerified: boolean
    createdAt: Date
    lastLogin?: Date
    status: 'active' | 'inactive'
}

// Check if Firebase is configured (always true now)
export function isFirebaseConfigured(): boolean {
    return true
}

// Auth Error Interface
interface AuthError {
    code: string;
    message: string;
}

// Register a new user
export async function registerWithEmail(
    email: string,
    password: string,
    displayName: string
): Promise<{ user: User | null; error: string | null }> {
    try {
        const userCredential = await createUserWithEmailAndPassword(auth, email, password)
        const user = userCredential.user

        // Update display name
        await updateProfile(user, { displayName })

        // Create user profile in Firestore with 'user' role (never admin on registration)
        await setDoc(doc(db, 'users', user.uid), {
            uid: user.uid,
            email: user.email,
            displayName: displayName,
            role: 'user', // Always start as user - admin must be assigned manually
            emailVerified: false,
            createdAt: serverTimestamp(),
            lastLogin: serverTimestamp(),
            status: 'active'
        })

        // Send email verification
        await sendEmailVerification(user)

        return { user, error: null }
    } catch (error: unknown) {
        let errorMessage = 'Registration failed'
        if (error && typeof error === 'object' && 'code' in error) {
             const authError = error as AuthError;
             switch (authError.code) {
                case 'auth/email-already-in-use':
                    errorMessage = 'This email is already registered'
                    break
                case 'auth/invalid-email':
                    errorMessage = 'Invalid email address'
                    break
                case 'auth/weak-password':
                    errorMessage = 'Password is too weak (min 6 characters)'
                    break
                default:
                    errorMessage = authError.message
            }
        }
        return { user: null, error: errorMessage }
    }
}

// Login with email
export async function loginWithEmail(
    email: string,
    password: string
): Promise<{ user: User | null; profile: UserProfile | null; error: string | null }> {
    try {
        const userCredential = await signInWithEmailAndPassword(auth, email, password)
        const user = userCredential.user

        // Get user profile from Firestore
        const userDoc = await getDoc(doc(db, 'users', user.uid))
        let profile: UserProfile | null = null

        if (userDoc.exists()) {
            const data = userDoc.data()
            profile = {
                uid: data.uid,
                email: data.email,
                displayName: data.displayName,
                role: data.role,
                emailVerified: user.emailVerified,
                createdAt: data.createdAt?.toDate() || new Date(),
                lastLogin: new Date(),
                status: data.status || 'active'
            }

            // Update last login
            await updateDoc(doc(db, 'users', user.uid), {
                lastLogin: serverTimestamp(),
                emailVerified: user.emailVerified
            })
        } else {
            // Create profile if it doesn't exist (for users registered before Firestore setup)
            profile = {
                uid: user.uid,
                email: user.email || email,
                displayName: user.displayName || email.split('@')[0],
                role: 'user',
                emailVerified: user.emailVerified,
                createdAt: new Date(),
                lastLogin: new Date(),
                status: 'active'
            }

            await setDoc(doc(db, 'users', user.uid), {
                ...profile,
                createdAt: serverTimestamp(),
                lastLogin: serverTimestamp()
            })
        }

        return { user, profile, error: null }
    } catch (error: unknown) {
        let errorMessage = 'Login failed'
         if (error && typeof error === 'object' && 'code' in error) {
            const authError = error as AuthError;
            switch (authError.code) {
                case 'auth/user-not-found':
                    errorMessage = 'No account found with this email'
                    break
                case 'auth/wrong-password':
                    errorMessage = 'Incorrect password'
                    break
                case 'auth/invalid-email':
                    errorMessage = 'Invalid email address'
                    break
                case 'auth/too-many-requests':
                    errorMessage = 'Too many attempts. Please try again later'
                    break
                case 'auth/invalid-credential':
                    errorMessage = 'Invalid email or password'
                    break
                default:
                    errorMessage = authError.message
            }
         }
        return { user: null, profile: null, error: errorMessage }
    }
}

// Get user profile from Firestore
export async function getUserProfile(uid: string): Promise<UserProfile | null> {
    try {
        const userDoc = await getDoc(doc(db, 'users', uid))
        if (userDoc.exists()) {
            const data = userDoc.data()
            return {
                uid: data.uid,
                email: data.email,
                displayName: data.displayName,
                role: data.role,
                emailVerified: data.emailVerified,
                createdAt: data.createdAt?.toDate() || new Date(),
                lastLogin: data.lastLogin?.toDate(),
                status: data.status || 'active'
            }
        }
        return null
    } catch (error) {
        console.error('Error getting user profile:', error)
        return null
    }
}

// Get all users (admin only)
export async function getAllUsers(): Promise<UserProfile[]> {
    try {
        const usersRef = collection(db, 'users')
        const q = query(usersRef, orderBy('createdAt', 'desc'))
        const snapshot = await getDocs(q)

        return snapshot.docs.map(doc => {
            const data = doc.data()
            return {
                uid: data.uid,
                email: data.email,
                displayName: data.displayName,
                role: data.role,
                emailVerified: data.emailVerified,
                createdAt: data.createdAt?.toDate() || new Date(),
                lastLogin: data.lastLogin?.toDate(),
                status: data.status || 'active'
            }
        })
    } catch (error) {
        console.error('Error getting users:', error)
        return []
    }
}

// Update user role (admin only)
export async function updateUserRole(uid: string, role: 'admin' | 'user'): Promise<boolean> {
    try {
        await updateDoc(doc(db, 'users', uid), { role })
        return true
    } catch (error) {
        console.error('Error updating user role:', error)
        return false
    }
}

// Update user status (admin only)
export async function updateUserStatus(uid: string, status: 'active' | 'inactive'): Promise<boolean> {
    try {
        await updateDoc(doc(db, 'users', uid), { status })
        return true
    } catch (error) {
        console.error('Error updating user status:', error)
        return false
    }
}

// Send password reset email
export async function resetPassword(email: string): Promise<{ success: boolean; error: string | null }> {
    try {
        await sendPasswordResetEmail(auth, email)
        return { success: true, error: null }
    } catch (error: unknown) {
        let errorMessage = 'Failed to send reset email'
        if (error && typeof error === 'object' && 'code' in error) {
            const authError = error as AuthError;
            switch (authError.code) {
                case 'auth/user-not-found':
                    errorMessage = 'No account found with this email'
                    break
                case 'auth/invalid-email':
                    errorMessage = 'Invalid email address'
                    break
                default:
                    errorMessage = authError.message
            }
        }
        return { success: false, error: errorMessage }
    }
}

// Resend verification email
export async function resendVerificationEmail(): Promise<{ success: boolean; error: string | null }> {
    try {
        const user = auth?.currentUser
        if (!user) {
            return { success: false, error: 'No user signed in' }
        }
        await sendEmailVerification(user)
        return { success: true, error: null }
    } catch (error: unknown) {
        return { success: false, error: (error as Error).message || 'Unknown error' }
    }
}

// Sign out
export async function logoutUser(): Promise<void> {
    if (!auth) return
    await signOut(auth)
}

// Google Sign In
export async function loginWithGoogle(): Promise<{ user: User | null; profile: UserProfile | null; isNewUser: boolean; error: string | null }> {
    try {
        const provider = new GoogleAuthProvider()
        const userCredential = await signInWithPopup(auth, provider)
        const user = userCredential.user
        let isNewUser = false

        // Check/Create profile
        const userDoc = await getDoc(doc(db, 'users', user.uid))
        let profile: UserProfile | null = null

        if (userDoc.exists()) {
            const data = userDoc.data()
            profile = {
                uid: data.uid,
                email: data.email,
                displayName: data.displayName,
                role: data.role,
                emailVerified: true, // Google accounts are verified
                createdAt: data.createdAt?.toDate() || new Date(),
                lastLogin: new Date(),
                status: data.status || 'active'
            }
            await updateDoc(doc(db, 'users', user.uid), {
                lastLogin: serverTimestamp(),
            })
        } else {
            // New user
            isNewUser = true
            profile = {
                uid: user.uid,
                email: user.email || '',
                displayName: user.displayName || 'Google User',
                role: 'user',
                emailVerified: true,
                createdAt: new Date(),
                lastLogin: new Date(),
                status: 'active'
            }
            await setDoc(doc(db, 'users', user.uid), {
                ...profile,
                createdAt: serverTimestamp(),
                lastLogin: serverTimestamp()
            })
        }

        return { user, profile, isNewUser, error: null }
    } catch (error: unknown) {
        return { user: null, profile: null, isNewUser: false, error: (error as Error).message || 'Google login failed' }
    }
}

// Phone Auth Helper
// Note: Verification must be handled in the UI with a RecaptchaVerifier
export async function setupRecaptcha(elementId: string): Promise<RecaptchaVerifier> {
    const verifier = new RecaptchaVerifier(auth, elementId, {
        'size': 'invisible',
        'callback': () => {
            // reCAPTCHA solved
        }
    });
    return verifier
}

export async function loginWithPhone(phoneNumber: string, appVerifier: RecaptchaVerifier): Promise<{ confirmationResult: ConfirmationResult | null; error: string | null }> {
    try {
        const confirmationResult = await signInWithPhoneNumber(auth, phoneNumber, appVerifier)
        return { confirmationResult, error: null }
    } catch (error: unknown) {
        return { confirmationResult: null, error: (error as Error).message || 'Phone login failed' }
    }
}

export async function completePhoneLogin(user: User): Promise<{ profile: UserProfile | null; isNewUser: boolean; error: string | null }> {
    try {
        const userDoc = await getDoc(doc(db, 'users', user.uid))
        let profile: UserProfile | null = null
        let isNewUser = false

        if (userDoc.exists()) {
            const data = userDoc.data()
            profile = {
                uid: data.uid,
                email: data.email || '',
                displayName: data.displayName,
                role: data.role,
                emailVerified: true,
                createdAt: data.createdAt?.toDate() || new Date(),
                lastLogin: new Date(),
                status: data.status || 'active'
            }
            await updateDoc(doc(db, 'users', user.uid), {
                lastLogin: serverTimestamp(),
            })
        } else {
            // New user
            isNewUser = true
            profile = {
                uid: user.uid,
                email: user.email || '',
                displayName: user.displayName || 'Phone User',
                role: 'user',
                emailVerified: true,
                createdAt: new Date(),
                lastLogin: new Date(),
                status: 'active'
            }
            await setDoc(doc(db, 'users', user.uid), {
                ...profile,
                createdAt: serverTimestamp(),
                lastLogin: serverTimestamp()
            })
        }
        return { profile, isNewUser, error: null }
    } catch (error) {
        return { profile: null, isNewUser: false, error: (error as Error).message || 'Failed to create profile' }
    }
}

// Auth state listener
export function onAuthChange(callback: (user: User | null) => void): () => void {
    if (!auth) {
        callback(null)
        return () => {}
    }
    return onAuthStateChanged(auth, callback)
}

export { EmailAuthProvider, reauthenticateWithCredential }

export default app
