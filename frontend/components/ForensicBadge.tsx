import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { ShieldCheck, ShieldAlert, Lock, Loader2 } from 'lucide-react'
import { apiGet, ApiError } from '@/lib/api'

interface VerificationReport {
    status: 'VERIFIED' | 'TAMPERED'
    threat_escalated: boolean
    total_verified: number
    issues?: any[]
}

export function ForensicBadge() {
    const [status, setStatus] = useState<'loading' | 'verified' | 'tampered' | 'unavailable' | 'restricted'>('loading')
    const [unavailableReason, setUnavailableReason] = useState<string | null>(null)
    const [stats, setStats] = useState<VerificationReport | null>(null)

    useEffect(() => {
        let cancelled = false
        let interval: ReturnType<typeof setInterval> | null = null

        const verifyIntegrity = async () => {
            try {
                const data = await apiGet<VerificationReport>('/api/forensics/verify')
                if (cancelled) return
                if (data && (data.status === 'VERIFIED' || data.status === 'TAMPERED')) {
                    setStats(data)
                    setUnavailableReason(null)
                    setStatus(data.status === 'VERIFIED' ? 'verified' : 'tampered')
                } else {
                    setUnavailableReason('Unexpected response')
                    setStatus('unavailable')
                }
            } catch (e) {
                if (cancelled) return
                if (e instanceof ApiError && e.status === 403) {
                    setStatus('restricted')
                    if (interval) {
                        clearInterval(interval)
                        interval = null
                    }
                    return
                }
                console.warn("Forensic verification unavailable:", e)
                if (e instanceof ApiError && e.status === 429) {
                    setUnavailableReason('Rate limited (429)')
                } else if (e instanceof ApiError && e.status >= 500) {
                    setUnavailableReason(`Server error (${e.status})`)
                } else {
                    setUnavailableReason('Verification unreachable')
                }
                setStatus('unavailable')
            }
        }

        verifyIntegrity()
        // Re-verify every 60 seconds
        interval = setInterval(verifyIntegrity, 60000)
        return () => {
            cancelled = true
            if (interval) clearInterval(interval)
        }
    }, [])

    if (status === 'loading') {
        return (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-line bg-white/[0.03] backdrop-blur-sm">
                <Loader2 className="w-3.5 h-3.5 text-ink-500 animate-spin" />
                <span className="eyebrow">
                    Verifying chain…
                </span>
            </div>
        )
    }

    if (status === 'restricted') {
        return (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-line bg-white/[0.03] backdrop-blur-sm">
                <Lock className="w-3.5 h-3.5 text-ink-400" />
                <span className="eyebrow text-ink-400">
                    Chain verify · analyst only
                </span>
            </div>
        )
    }

    if (status === 'unavailable') {
        return (
            <div className="flex items-center gap-2.5 px-3.5 py-2 rounded-lg border border-amber-400/25 bg-amber-400/[0.06] backdrop-blur-md">
                <div className="p-1.5 rounded-md bg-amber-400/10 text-amber-300">
                    <ShieldAlert className="w-4 h-4" />
                </div>
                <div className="flex flex-col">
                    <span className="text-[11px] font-bold uppercase tracking-wider font-mono text-amber-300">
                        Verify Unavailable
                    </span>
                    <span className="text-[9px] text-amber-300/70 font-mono">
                        {unavailableReason || 'Status unknown'}
                    </span>
                </div>
            </div>
        )
    }

    const verified = status === 'verified'

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            className={`flex items-center gap-2.5 px-3.5 py-2 rounded-lg border backdrop-blur-md transition-colors duration-500 ${
                verified
                    ? 'bg-emerald-400/[0.06] border-emerald-400/20'
                    : 'bg-red-400/[0.08] border-red-400/30 animate-pulse'
            }`}
        >
            <div className={`p-1.5 rounded-md ${
                verified ? 'bg-emerald-400/10 text-emerald-300' : 'bg-red-400/15 text-red-300'
            }`}>
                {verified ? (
                    <ShieldCheck className="w-4 h-4" />
                ) : (
                    <ShieldAlert className="w-4 h-4" />
                )}
            </div>

            <div className="flex flex-col">
                <div className="flex items-center gap-2">
                    <span className={`text-[11px] font-bold uppercase tracking-wider font-mono ${
                        verified ? 'text-emerald-300' : 'text-red-300'
                    }`}>
                        {verified ? 'Evidence Verified' : 'Chain Tampered'}
                    </span>
                    {verified && (
                        <div className="flex items-center gap-1 text-[9px] text-emerald-400/70 font-mono">
                            <Lock className="w-2.5 h-2.5" />
                            <span>SHA-256</span>
                        </div>
                    )}
                </div>
                {verified && stats && (
                    <span className="text-[9px] text-emerald-400/60 font-mono">
                        {stats.total_verified.toLocaleString()} records sealed
                    </span>
                )}
                {!verified && (
                    <span className="text-[9px] text-red-300 font-bold font-mono">
                        DEFCON escalated
                    </span>
                )}
            </div>
        </motion.div>
    )
}
