"use client"
import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { User } from 'firebase/auth'
import { getUserProfile, onAuthChange, logoutUser, UserProfile } from '@/lib/firebase'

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
    email: 'admin@cyberai.soc',
    displayName: 'SOC Administrator',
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

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [profile, setProfile] = useState<UserProfile | null>(defaultProfile)
    const [loading, setLoading] = useState(false)

    useEffect(() => {
        // Ensure default admin session exists in localStorage
        if (typeof window !== 'undefined') {
            if (!localStorage.getItem('token')) {
                localStorage.setItem('token', 'auth-bypass-token')
            }
            if (!localStorage.getItem('userRole')) {
                localStorage.setItem('userRole', 'admin')
            }
            if (!localStorage.getItem('username')) {
                localStorage.setItem('username', 'SOC Administrator')
            }
            if (!localStorage.getItem('userEmail')) {
                localStorage.setItem('userEmail', 'admin@cyberai.soc')
            }
            if (!localStorage.getItem('userId')) {
                localStorage.setItem('userId', 'admin-default')
            }
        }

        const unsubscribe = onAuthChange(async (firebaseUser) => {
            setUser(firebaseUser)
            
            if (firebaseUser) {
                // Get user profile from Firestore
                const userProfile = await getUserProfile(firebaseUser.uid)
                setProfile(userProfile || defaultProfile)
                
                if (userProfile) {
                    localStorage.setItem('userRole', userProfile.role)
                    localStorage.setItem('username', userProfile.displayName)
                    localStorage.setItem('userEmail', userProfile.email)
                    localStorage.setItem('userId', userProfile.uid)
                }
            } else {
                setProfile(defaultProfile)
                if (typeof window !== 'undefined') {
                    localStorage.setItem('userRole', 'admin')
                    localStorage.setItem('username', 'SOC Administrator')
                    localStorage.setItem('userEmail', 'admin@cyberai.soc')
                    localStorage.setItem('userId', 'admin-default')
                }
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

