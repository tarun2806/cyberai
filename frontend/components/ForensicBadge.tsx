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
    const [status, setStatus] = useState<'loading' | 'verified' | 'tampered' | 'restricted'>('loading')
    const [stats, setStats] = useState<VerificationReport | null>(null)

    useEffect(() => {
        let cancelled = false
        let interval: ReturnType<typeof setInterval> | null = null

        const verifyIntegrity = async () => {
            try {
                const data = await apiGet<VerificationReport>('/api/forensics/verify')
                if (cancelled) return
                if (data) {
                    setStats(data)
                    setStatus(data.status === 'VERIFIED' ? 'verified' : 'tampered')
                } else {
                    setStatus('tampered') // Fail-safe assumption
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
                console.error("Forensic verification failed:", e)
                setStatus('tampered') // Network failure = potential tampering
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
            <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-900/50 border border-slate-800 rounded-full backdrop-blur-sm">
                <Loader2 className="w-3.5 h-3.5 text-slate-500 animate-spin" />
                <span className="text-[10px] font-mono font-medium text-slate-500 uppercase tracking-wider">
                    VERIFYING CHAIN...
                </span>
            </div>
        )
    }

    if (status === 'restricted') {
        return (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-900/50 border border-slate-700/60 rounded-full backdrop-blur-sm">
                <Lock className="w-3.5 h-3.5 text-slate-400" />
                <span className="text-[10px] font-mono font-medium text-slate-400 uppercase tracking-wider">
                    CHAIN VERIFY: ANALYST ONLY
                </span>
            </div>
        )
    }

    return (
        <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className={`flex items-center gap-3 px-4 py-2 rounded-lg border backdrop-blur-md transition-colors duration-500 ${
                status === 'verified' 
                    ? 'bg-emerald-500/5 border-emerald-500/20 shadow-[0_0_15px_rgba(16,185,129,0.1)]' 
                    : 'bg-red-500/10 border-red-500/30 shadow-[0_0_20px_rgba(239,68,68,0.2)] animate-pulse'
            }`}
        >
            <div className={`p-1.5 rounded-full ${
                status === 'verified' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/20 text-red-500'
            }`}>
                {status === 'verified' ? (
                    <ShieldCheck className="w-4 h-4" />
                ) : (
                    <ShieldAlert className="w-4 h-4" />
                )}
            </div>
            
            <div className="flex flex-col">
                <div className="flex items-center gap-2">
                    <span className={`text-xs font-black uppercase tracking-wider ${
                        status === 'verified' ? 'text-emerald-400' : 'text-red-500'
                    }`}>
                        {status === 'verified' ? 'EVIDENCE VERIFIED' : 'CHAIN TAMPERED'}
                    </span>
                    {status === 'verified' && (
                        <div className="flex items-center gap-1 text-[9px] text-emerald-500/60 font-mono">
                            <Lock className="w-2.5 h-2.5" />
                            <span>SHA-256</span>
                        </div>
                    )}
                </div>
                {status === 'verified' && stats && (
                    <span className="text-[9px] text-emerald-500/50 font-mono">
                        {stats.total_verified.toLocaleString()} records sealed
                    </span>
                )}
                {status === 'tampered' && (
                    <span className="text-[9px] text-red-400 font-bold font-mono">
                        SYSTEM DEFCON ESCALATED
                    </span>
                )}
            </div>
        </motion.div>
    )
}
