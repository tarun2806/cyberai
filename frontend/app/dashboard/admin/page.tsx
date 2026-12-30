"use client"
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'
import { apiGet } from '@/lib/api'
import {
    ShieldX,
    Crown,
    Database,
    KeyRound,
    CheckCircle2,
    ArrowLeft,
    ExternalLink,
    Server,
    Fingerprint
} from 'lucide-react'
import { cn } from '@/lib/utils'

export const dynamic = 'force-dynamic'

interface HealthResponse {
    status?: string
    database?: string
    redis?: string
    models_loaded?: number
    mode?: string
    version?: string
}

export default function AdminPage() {
    const router = useRouter()
    const { isAdmin, loading: authLoading } = useAuth()
    const [health, setHealth] = useState<HealthResponse | null>(null)
    const [healthError, setHealthError] = useState(false)

    useEffect(() => {
        if (!isAdmin) return
        apiGet<HealthResponse>('/api/health')
            .then((data) => {
                setHealth(data)
                setHealthError(false)
            })
            .catch(() => {
                setHealth(null)
                setHealthError(true)
            })
    }, [isAdmin])

    const systemInfo = [
        { label: 'Database', value: health?.database || (healthError ? 'UNAVAILABLE' : 'CHECKING…'), icon: Database, live: health?.database === 'healthy' },
        { label: 'Redis', value: health?.redis || (healthError ? 'UNAVAILABLE' : 'CHECKING…'), icon: Server, live: health?.redis === 'healthy' },
        { label: 'Models loaded', value: typeof health?.models_loaded === 'number' ? String(health.models_loaded) : (healthError ? 'UNKNOWN' : 'CHECKING…'), icon: KeyRound, live: (health?.models_loaded ?? 0) > 0 },
        { label: 'Overall status', value: health?.status ? health.status.toUpperCase() : (healthError ? 'UNAVAILABLE' : 'CHECKING…'), icon: CheckCircle2, live: health?.status === 'healthy' },
    ]

    if (authLoading) {
        return (
            <div className="flex items-center justify-center py-24">
                <div className="w-10 h-10 rounded-full border-2 border-line border-t-accent animate-spin" />
            </div>
        )
    }

    if (!isAdmin) {
        return (
            <div className="flex flex-col items-center justify-center text-center py-20 max-w-md mx-auto">
                <div className="w-16 h-16 rounded-2xl bg-red-400/10 border border-red-400/20 flex items-center justify-center mb-6">
                    <ShieldX className="w-8 h-8 text-red-300" />
                </div>
                <p className="eyebrow mb-2">Restricted area</p>
                <h2 className="text-xl font-bold text-white mb-2">Access denied</h2>
                <p className="text-[13px] text-ink-500 leading-relaxed mb-7">
                    You don&apos;t have administrator privileges to access this panel.
                </p>
                <button
                    onClick={() => router.push('/dashboard')}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg border border-line bg-white/[0.04] text-ink-200 text-[13px] font-semibold hover:bg-white/[0.08] transition-all"
                >
                    <ArrowLeft className="w-4 h-4" /> Back to dashboard
                </button>
            </div>
        )
    }

    return (
        <div className="space-y-5 pb-8">
            {/* Header */}
            <div>
                <p className="eyebrow mb-2">Administration</p>
                <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                    <span className="w-10 h-10 rounded-xl bg-violet/[0.08] border border-violet/20 flex items-center justify-center">
                        <Crown className="w-5 h-5 text-violet" strokeWidth={1.8} />
                    </span>
                    Admin Panel
                </h1>
                <p className="text-[13px] text-ink-500 mt-2.5">
                    System status and platform configuration. User &amp; role management is handled via Firebase Console and backend RBAC.
                </p>
            </div>

            {/* System info */}
            <div className="panel p-6">
                <h3 className="text-[15px] font-semibold text-white mb-4">Platform status</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {systemInfo.map((item) => (
                        <div key={item.label} className="flex items-center gap-3.5 px-4 py-4 rounded-xl bg-void/50 border border-line-subtle">
                            <div className={cn(
                                'w-10 h-10 rounded-lg border flex items-center justify-center shrink-0',
                                item.live ? 'border-emerald-400/25 bg-emerald-400/[0.07] text-emerald-300' : 'border-line bg-white/[0.03] text-ink-400'
                            )}>
                                <item.icon className="w-5 h-5" strokeWidth={1.8} />
                            </div>
                            <div className="min-w-0">
                                <div className="eyebrow mb-1">{item.label}</div>
                                <div className="text-[13px] font-semibold text-ink-100 truncate">{item.value}</div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* RBAC notice */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <div className="rounded-xl border border-amber-400/20 bg-amber-400/[0.04] p-5">
                    <div className="flex items-center gap-2.5 mb-3">
                        <Fingerprint className="w-4 h-4 text-amber-300" />
                        <h4 className="text-[14px] font-semibold text-amber-200">Access control</h4>
                    </div>
                    <p className="text-[12px] text-ink-400 leading-relaxed">
                        Firestore security rules deny client-side user enumeration and privileged-field writes.
                        Admin roles are assigned via the Firebase console or backend RBAC configuration
                        (<code className="font-mono text-amber-200/80 text-[11px]">backend/app/config/system.yaml</code>),
                        never from this UI.
                    </p>
                </div>
                <div className="rounded-xl border border-line bg-white/[0.02] p-5">
                    <div className="flex items-center gap-2.5 mb-3">
                        <Server className="w-4 h-4 text-accent" />
                        <h4 className="text-[14px] font-semibold text-ink-100">Configuration</h4>
                    </div>
                    <p className="text-[12px] text-ink-400 leading-relaxed mb-4">
                        System configuration is managed through the Firebase Console — Firestore rules,
                        authentication providers, and project settings.
                    </p>
                    <a
                        href="https://console.firebase.google.com"
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-[12px] font-mono font-semibold text-accent hover:text-accent-strong transition-colors"
                    >
                        console.firebase.google.com <ExternalLink className="w-3 h-3" />
                    </a>
                </div>
            </div>
        </div>
    )
}
