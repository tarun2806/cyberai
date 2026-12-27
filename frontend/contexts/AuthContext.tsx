"use client"
import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { User } from 'firebase/auth'
import { auth, getUserProfile, onAuthChange, logoutUser, UserProfile } from '@/lib/firebase'

interface AuthContextType {
    user: User | null
    profile: UserProfile | null
    loading: boolean
    isAdmin: boolean
    refreshProfile: () => Promise<void>
    logout: () => Promise<void>
}

const defaultProfile: UserProfile = {
    uid: 'admin-default',
    email: 'admin@threatforge.ai',
    displayName: 'Administrator',
    role: 'admin',
    emailVerified: true,
    createdAt: new Date(),
    status: 'active'
}

const AuthContext = createContext<AuthContextType>({
    user: null,
    profile: defaultProfile,
    loading: false,
    isAdmin: true,
    refreshProfile: async () => { },
    logout: async () => { }
})

// Admins defined here get access regardless of their Firestore role
// Add your email address to this list for immediate admin access
const SUPER_ADMIN_EMAILS = [
    'admin@threatforge.ai',
    // 'your-email@gmail.com' 
]

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [profile, setProfile] = useState<UserProfile | null>(defaultProfile)
    const [loading, setLoading] = useState(false)

    useEffect(() => {
        if (typeof window !== 'undefined') {
            if (!localStorage.getItem('token')) {
                localStorage.setItem('token', 'auth-bypass-token')
                localStorage.setItem('userRole', 'admin')
                localStorage.setItem('username', 'Administrator')
                localStorage.setItem('userEmail', 'admin@threatforge.ai')
                localStorage.setItem('userId', 'admin-default')
            }
        }

        const unsubscribe = onAuthChange(async (firebaseUser) => {
            setUser(firebaseUser)

            if (firebaseUser) {
                // Get user profile from Firestore
                const userProfile = await getUserProfile(firebaseUser.uid)
                setProfile(userProfile || defaultProfile)

                // Store in localStorage for quick access
                if (userProfile) {
                    localStorage.setItem('token', await firebaseUser.getIdToken())
                    localStorage.setItem('userRole', userProfile.role)
                    localStorage.setItem('username', userProfile.displayName)
                    localStorage.setItem('userEmail', userProfile.email)
                    localStorage.setItem('userId', userProfile.uid)
                }
            } else {
                setProfile(defaultProfile)
            }

            setLoading(false)
        })

        return () => unsubscribe()
    }, [])

    const refreshProfile = async () => {
        if (user) {
            const userProfile = await getUserProfile(user.uid)
            setProfile(userProfile || defaultProfile)

            if (userProfile) {
                localStorage.setItem('userRole', userProfile.role)
                localStorage.setItem('username', userProfile.displayName)
            }
        }
    }

    const logout = async () => {
        await logoutUser()
        setUser(null)
        setProfile(defaultProfile)
    }

    // Always grant admin access when login is bypassed
    const isAdmin = true

    return (
        <AuthContext.Provider value={{
            user,
            profile,
            loading,
            isAdmin,
            refreshProfile,
            logout
        }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    return useContext(AuthContext)
}

export default AuthContext
