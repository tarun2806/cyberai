"use client"

import { createContext, useContext, useState, useEffect, ReactNode, useCallback } from 'react'
import { User } from 'firebase/auth'
import { getUserProfile, onAuthChange, logoutUser, UserProfile } from '@/lib/firebase'
import { setActiveTenantId } from '@/lib/api'

interface AuthContextType {
    user: User | null
    profile: UserProfile | null
    loading: boolean
    isAdmin: boolean
    refreshProfile: () => Promise<void>
    logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextType>({
    user: null,
    profile: null,
    loading: true,
    isAdmin: false,
    refreshProfile: async () => {},
    logout: async () => {},
})

const CLIENT_SESSION_KEYS = [
    'token',
    'userRole',
    'username',
    'userEmail',
    'userId',
    'cyberai_active_tenant_id',
] as const

function clearClientSessionState(): void {
    setActiveTenantId(null)
    if (typeof window !== 'undefined') {
        for (const key of CLIENT_SESSION_KEYS) {
            window.localStorage.removeItem(key)
        }
    }
}

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [profile, setProfile] = useState<UserProfile | null>(null)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        let active = true

        const unsubscribe = onAuthChange(async (firebaseUser) => {
            if (!active) return

            if (!firebaseUser) {
                setUser(null)
                setProfile(null)
                clearClientSessionState()
                setLoading(false)
                return
            }

            // Clear any prior user's tenant context before loading the new profile
            setActiveTenantId(null)
            setUser(firebaseUser)

            try {
                const isEmulator =
                    process.env.NODE_ENV !== 'production' &&
                    Boolean(process.env.NEXT_PUBLIC_FIREBASE_AUTH_EMULATOR_HOST)
                const userProfile = isEmulator
                    ? {
                          uid: firebaseUser.uid,
                          email: firebaseUser.email || '',
                          displayName: firebaseUser.displayName || firebaseUser.email || 'Operator',
                          role: 'user' as const,
                          emailVerified: Boolean(firebaseUser.emailVerified),
                          createdAt: new Date(),
                          status: 'active' as const,
                      }
                    : await Promise.race([
                          getUserProfile(firebaseUser.uid),
                          new Promise<null>((resolve) => setTimeout(() => resolve(null), 5000)),
                      ])
                if (!active) return
                setProfile(userProfile)
                if (typeof window !== 'undefined' && userProfile) {
                    window.localStorage.setItem('username', userProfile.displayName || '')
                    window.localStorage.setItem('userEmail', userProfile.email || '')
                    window.localStorage.setItem('userId', userProfile.uid || firebaseUser.uid)
                }
            } catch {
                if (!active) return
                setProfile(null)
            } finally {
                if (active) setLoading(false)
            }
        })

        return () => {
            active = false
            unsubscribe()
        }
    }, [])

    const refreshProfile = useCallback(async () => {
        if (!user) return
        try {
            const userProfile = await getUserProfile(user.uid)
            setProfile(userProfile)
        } catch {
            setProfile(null)
        }
    }, [user])

    const logout = useCallback(async () => {
        try {
            await logoutUser()
        } finally {
            setUser(null)
            setProfile(null)
            clearClientSessionState()
        }
    }, [])

    // Presentation-only convenience flag; backend authorization is always authoritative.
    const isAdmin = profile?.role === 'admin'

    return (
        <AuthContext.Provider value={{
            user,
            profile,
            loading,
            isAdmin,
            refreshProfile,
            logout,
        }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    return useContext(AuthContext)
}

export default AuthContext
