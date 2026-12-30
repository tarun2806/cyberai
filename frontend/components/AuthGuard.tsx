"use client"

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { ShieldX, RefreshCw, Loader2 } from 'lucide-react'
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
            <div className="flex h-screen items-center justify-center bg-void text-ink-500">
                <div className="flex flex-col items-center gap-4">
                    <div className="w-12 h-12 rounded-xl border border-accent/25 bg-accent/[0.06] flex items-center justify-center">
                        <Loader2 className="w-5 h-5 text-accent animate-spin" />
                    </div>
                    <span className="eyebrow">Verifying session…</span>
                </div>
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
                <div role="alert" className="flex h-screen items-center justify-center bg-void p-6">
                    <div className="max-w-md w-full rounded-2xl border border-red-400/25 bg-red-400/[0.06] p-8 text-center">
                        <div className="w-14 h-14 mx-auto mb-5 rounded-full bg-red-400/10 border border-red-400/20 flex items-center justify-center">
                            <ShieldX className="w-7 h-7 text-red-300" />
                        </div>
                        <h1 className="text-lg font-bold text-red-200 tracking-tight">Access Denied</h1>
                        <p className="mt-2 text-sm text-ink-300 leading-relaxed">
                            Your account does not have permission to view this page.
                        </p>
                        <button
                            onClick={() => router.back()}
                            className="mt-6 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-white/[0.05] border border-line text-sm font-medium text-ink-200 hover:bg-white/[0.08] transition-colors"
                        >
                            <RefreshCw className="w-3.5 h-3.5" />
                            Go back
                        </button>
                    </div>
                </div>
            )
        }
    }

    return <>{children}</>
}
