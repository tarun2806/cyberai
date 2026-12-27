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
    User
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
    serverTimestamp,
    Timestamp
} from 'firebase/firestore'

// Firebase configuration
const firebaseConfig = {
    apiKey: "AIzaSyApQVgmC-FbBVj7lsfDmLPf4Qm3LS8mPQU",
    authDomain: "threatforgeai-448d7.firebaseapp.com",
    projectId: "threatforgeai-448d7",
    storageBucket: "threatforgeai-448d7.appspot.com",
    messagingSenderId: "390599877856",
    appId: "1:390599877856:web:727a5edc0aad574b005c85"
}

// Initialize Firebase
const app = getApps().length === 0 ? initializeApp(firebaseConfig) : getApps()[0]
export const auth = getAuth(app)
export const db = getFirestore(app)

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
    } catch (error: any) {
        let errorMessage = 'Registration failed'
        switch (error.code) {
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
                errorMessage = error.message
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
    } catch (error: any) {
        let errorMessage = 'Login failed'
        switch (error.code) {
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
                errorMessage = error.message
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
    } catch (error: any) {
        let errorMessage = 'Failed to send reset email'
        switch (error.code) {
            case 'auth/user-not-found':
                errorMessage = 'No account found with this email'
                break
            case 'auth/invalid-email':
                errorMessage = 'Invalid email address'
                break
            default:
                errorMessage = error.message
        }
        return { success: false, error: errorMessage }
    }
}

// Resend verification email
export async function resendVerificationEmail(): Promise<{ success: boolean; error: string | null }> {
    try {
        const user = auth.currentUser
        if (!user) {
            return { success: false, error: 'No user signed in' }
        }
        await sendEmailVerification(user)
        return { success: true, error: null }
    } catch (error: any) {
        return { success: false, error: error.message }
    }
}

// Sign out
export async function logoutUser(): Promise<void> {
    await signOut(auth)
}

// Auth state listener
export function onAuthChange(callback: (user: User | null) => void): () => void {
    return onAuthStateChanged(auth, callback)
}

export default app
