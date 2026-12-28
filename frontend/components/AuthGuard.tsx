"use client"

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'

interface AuthGuardProps {
    children: React.ReactNode
    requiredRole?: 'admin' | 'analyst' | 'viewer' | 'user'
}

const ROLE_RANK: Record<string, number> = {
    admin: 4,
    analyst: 3,
    viewer: 2,
    user: 1,
}

/**
 * Fail-closed route guard.
 * Blocks unauthenticated users and redirects to /login.
 * Presentation-level role check only; backend remains the sole authority.
 */
export default function AuthGuard({ children, requiredRole }: AuthGuardProps) {
    const { user, profile, loading } = useAuth()
    const router = useRouter()

    useEffect(() => {
        if (!loading && !user) {
            router.replace('/login')
        }
    }, [loading, user, router])

    if (loading) {
        return (
            <div className="flex h-screen items-center justify-center bg-slate-950 text-slate-400 text-sm font-mono">
                Verifying session...
            </div>
        )
    }

    if (!user) {
        return null
    }

    if (requiredRole) {
        const userRank = ROLE_RANK[profile?.role || 'user'] || 0
        const minRank = ROLE_RANK[requiredRole] || 0
        if (userRank < minRank) {
            return (
                <div role="alert" className="flex h-screen items-center justify-center bg-slate-950 p-6">
                    <div className="max-w-md rounded-2xl border border-red-500/30 bg-red-500/10 p-6 text-center">
                        <h1 className="text-lg font-bold text-red-300">Access Denied</h1>
                        <p className="mt-2 text-sm text-slate-300">
                            Your account does not have permission to view this page.
                        </p>
                    </div>
                </div>
            )
        }
    }

    return <>{children}</>
}
