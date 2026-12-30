import { useState } from 'react'
import { motion } from 'framer-motion'
import { CheckCircle, XCircle, User, GitCommit } from 'lucide-react'
import { apiGet, apiPost } from '@/lib/api'
import { cn } from '@/lib/utils'

interface DecisionTimelineProps {
    eventId: string | number
    recommendation: string
    threatScore: number
    eventTimestamp?: string | null
    onDecision?: (decision: string) => void
}

export function DecisionTimeline({ eventId, recommendation, threatScore, eventTimestamp, onDecision }: DecisionTimelineProps) {
    const [attesting, setAttesting] = useState(false)
    const [finalDecision, setFinalDecision] = useState<string | null>(null)
    const [signature, setSignature] = useState<string | null>(null)
    const [verified, setVerified] = useState<boolean | null>(null)

    const handleDecision = async (decision: 'APPROVE_BLOCK' | 'FALSE_POSITIVE') => {
        setAttesting(true)
        try {
            const data = await apiPost<any>(`/api/decision/${eventId}/attest`, {
                decision,
                notes: "Analyst manual override"
            })

            // Never display VERIFIED on the strength of the attest response
            // alone — independently verify the stored HMAC signature.
            let isValid = false
            try {
                const v = await apiGet<any>(`/api/decision/${eventId}/attestation/verify`)
                isValid = v?.valid === true
            } catch {
                isValid = false
            }

            setFinalDecision(decision)
            setSignature(data.signature)
            setVerified(isValid)
            if (onDecision) onDecision(decision)
        } catch (e) {
            console.error(e)
        } finally {
            setAttesting(false)
        }
    }

    return (
        <div className="rounded-xl border border-line-subtle bg-void/40 p-6 relative overflow-hidden">
            {/* Connector line */}
            <div className="absolute left-[27px] top-14 bottom-14 w-px bg-gradient-to-b from-accent/30 via-line to-line" />

            <div className="space-y-7 relative z-10">
                {/* 1. AI Recommendation */}
                <div className="flex gap-4">
                    <div className="w-10 h-10 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center shrink-0 shadow-[0_0_15px_rgba(34,211,238,0.15)]">
                        <svg className="w-5 h-5 text-accent" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                    </div>
                    <div className="min-w-0">
                        <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                            <span className="text-[13px] font-semibold text-ink-100">AI recommendation</span>
                            <span className="text-[10px] font-mono text-ink-600 bg-white/[0.04] border border-line px-1.5 py-0.5 rounded">
                                {eventTimestamp ? new Date(eventTimestamp).toLocaleTimeString() : 'timestamp unavailable'}
                            </span>
                        </div>
                        <div className="p-3 rounded-lg bg-void/60 border border-line-subtle text-[13px] text-ink-200 font-medium font-mono">
                            {recommendation.replace(/_/g, " ")} · score {threatScore}
                        </div>
                    </div>
                </div>

                {/* 2. Policy gate */}
                <div className="flex gap-4 opacity-80">
                    <div className="w-10 h-10 rounded-full bg-violet/10 border border-violet/25 flex items-center justify-center shrink-0 scale-90 ml-0.5">
                        <GitCommit className="w-4 h-4 text-violet" />
                    </div>
                    <div>
                        <div className="text-[11px] font-bold text-violet uppercase tracking-[0.14em] mb-1">Policy gate</div>
                        <p className="text-[11px] text-violet/70 font-mono">
                            auto_block_allowed: FALSE → <span className="text-amber-300">APPROVAL_REQUIRED</span>
                        </p>
                    </div>
                </div>

                {/* 3. Human decision */}
                <div className="flex gap-4">
                    <div className={cn(
                        'w-10 h-10 rounded-full border flex items-center justify-center shrink-0 transition-all duration-300',
                        finalDecision
                            ? (finalDecision === 'APPROVE_BLOCK' ? 'bg-emerald-400/10 border-emerald-400/40 text-emerald-300' : 'bg-white/[0.05] border-line text-ink-500')
                            : 'bg-amber-400/10 border-amber-400/40 text-amber-300 animate-pulse'
                    )}>
                        <User className="w-4.5 h-4.5 w-5 h-5" />
                    </div>

                    <div className="flex-1 min-w-0">
                        {!finalDecision ? (
                            <div className="flex flex-wrap items-center gap-2.5 mt-1">
                                <motion.button
                                    whileHover={{ scale: 1.03 }}
                                    whileTap={{ scale: 0.97 }}
                                    onClick={() => handleDecision('APPROVE_BLOCK')}
                                    disabled={attesting}
                                    className="bg-red-400/15 hover:bg-red-400/25 text-red-300 border border-red-400/30 px-4 py-2 rounded-lg text-[12px] font-bold flex items-center gap-2 transition-colors disabled:opacity-50"
                                >
                                    {attesting ? 'Signing…' : 'Approve block'}
                                    <CheckCircle className="w-3.5 h-3.5" />
                                </motion.button>

                                <motion.button
                                    whileHover={{ scale: 1.03 }}
                                    whileTap={{ scale: 0.97 }}
                                    onClick={() => handleDecision('FALSE_POSITIVE')}
                                    disabled={attesting}
                                    className="bg-white/[0.04] hover:bg-white/[0.07] text-ink-300 px-4 py-2 rounded-lg text-[12px] font-bold border border-line flex items-center gap-2 transition-colors disabled:opacity-50"
                                >
                                    Mark false positive
                                    <XCircle className="w-3.5 h-3.5" />
                                </motion.button>
                            </div>
                        ) : (
                            <div>
                                <div className="text-[13px] font-semibold text-ink-100 mb-2 flex items-center gap-2">
                                    Decision attested
                                    <span className={cn(
                                        'text-[9px] px-1.5 py-0.5 rounded border font-mono font-bold uppercase tracking-wider',
                                        verified === true
                                            ? 'text-emerald-300 bg-emerald-400/10 border-emerald-400/25'
                                            : 'text-amber-300 bg-amber-400/10 border-amber-400/25'
                                    )}>
                                        {verified === true ? 'Verified' : 'Unverified'}
                                    </span>
                                </div>
                                <div className="p-3 rounded-lg bg-void/60 border border-line-subtle">
                                    <div className="flex justify-between items-center gap-3">
                                        <span className={cn('text-[11px] font-mono font-bold uppercase tracking-wider', finalDecision === 'APPROVE_BLOCK' ? 'text-red-300' : 'text-ink-400')}>
                                            {finalDecision.replace('_', ' ')}
                                        </span>
                                        <span className="text-[9px] font-mono text-ink-600 truncate">
                                            Sig: {signature?.substring(0, 16)}…
                                        </span>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}
