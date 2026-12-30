import { useState } from 'react'
import { motion } from 'framer-motion'
import { CheckCircle, XCircle, AlertTriangle, User, GitCommit } from 'lucide-react'
import { apiPost } from '@/lib/api'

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

    const handleDecision = async (decision: 'APPROVE_BLOCK' | 'FALSE_POSITIVE') => {
        setAttesting(true)
        try {
            const data = await apiPost<any>(`/api/decision/${eventId}/attest`, {
                decision, 
                notes: "Analyst manual override" 
            })
            
            setFinalDecision(decision)
            setSignature(data.signature)
            if (onDecision) onDecision(decision)
        } catch (e) {
            console.error(e)
        } finally {
            setAttesting(false)
        }
    }

    return (
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
             {/* Background Connector Line */}
            <div className="absolute left-8 top-12 bottom-12 w-0.5 bg-slate-800 border-l border-dashed border-slate-700"></div>

            <div className="space-y-8 relative z-10">
                {/* 1. AI Recommendation */}
                <div className="flex gap-4">
                    <div className="bg-cyan-500/10 p-2 rounded-full border border-cyan-500/30 h-10 w-10 flex items-center justify-center shrink-0 shadow-[0_0_15px_rgba(6,182,212,0.2)]">
                        <AlertTriangle className="w-5 h-5 text-cyan-400" />
                    </div>
                    <div>
                        <div className="flex items-center gap-2 mb-1">
                            <span className="text-sm font-bold text-white">AI Recommendation</span>
                            <span className="text-[10px] font-mono bg-cyan-950 text-cyan-400 px-1.5 py-0.5 rounded border border-cyan-500/20">
                                {eventTimestamp ? new Date(eventTimestamp).toLocaleTimeString() : 'timestamp unavailable'}
                            </span>
                        </div>
                        <div className="p-3 bg-slate-950/50 rounded-lg border border-slate-800/50 text-sm text-slate-300 font-medium">
                            {recommendation.replace(/_/g, " ")} (Score: {threatScore})
                        </div>
                    </div>
                </div>

                {/* 2. Policy Check Barrier */}
                <div className="flex gap-4 opacity-75">
                    <div className="bg-indigo-500/10 p-2 rounded-full border border-indigo-500/30 h-10 w-10 flex items-center justify-center shrink-0 ml-0.5 scale-90">
                        <GitCommit className="w-5 h-5 text-indigo-400" />
                    </div>
                    <div>
                         <div className="flex items-center gap-2 mb-1">
                            <span className="text-xs font-bold text-indigo-300 uppercase tracking-widest">Policy Gate</span>
                        </div>
                        <p className="text-xs text-indigo-400/60 font-mono">
                            auto_block_allowed: FALSE → <span className="text-amber-500">APPROVAL_REQUIRED</span>
                        </p>
                    </div>
                </div>

                {/* 3. Human Decision */}
                <div className="flex gap-4">
                    <div className={`p-2 rounded-full border h-10 w-10 flex items-center justify-center shrink-0 transition-all duration-300 ${
                        finalDecision 
                            ? (finalDecision === 'APPROVE_BLOCK' ? 'bg-emerald-500/10 border-emerald-500 text-emerald-400' : 'bg-slate-700 border-slate-600 text-slate-400')
                            : 'bg-amber-500/10 border-amber-500 text-amber-500 animate-pulse'
                    }`}>
                        <User className="w-5 h-5" />
                    </div>
                    
                    <div className="flex-1">
                        {!finalDecision ? (
                            <div className="flex items-center gap-3 mt-1">
                                <motion.button
                                    whileHover={{ scale: 1.05 }}
                                    whileTap={{ scale: 0.95 }}
                                    onClick={() => handleDecision('APPROVE_BLOCK')}
                                    disabled={attesting}
                                    className="bg-red-500 hover:bg-red-600 text-white px-4 py-2 rounded-lg text-xs font-bold shadow-lg shadow-red-500/20 flex items-center gap-2"
                                >
                                    {attesting ? 'Signing...' : 'Approve Block'}
                                    <CheckCircle className="w-3.5 h-3.5" />
                                </motion.button>
                                
                                <motion.button
                                    whileHover={{ scale: 1.05 }}
                                    whileTap={{ scale: 0.95 }}
                                    onClick={() => handleDecision('FALSE_POSITIVE')}
                                    disabled={attesting}
                                    className="bg-slate-800 hover:bg-slate-700 text-slate-300 px-4 py-2 rounded-lg text-xs font-bold border border-slate-700 flex items-center gap-2"
                                >
                                    Mark False Positive
                                    <XCircle className="w-3.5 h-3.5" />
                                </motion.button>
                            </div>
                        ) : (
                            <div>
                                <div className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                                    Decision Attested
                                    <span className="text-[10px] text-emerald-500 bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20 font-mono">
                                        VERIFIED
                                    </span>
                                </div>
                                <div className="p-3 bg-slate-900 border border-emerald-900/40 rounded bg-gradient-to-r from-emerald-500/5 to-transparent">
                                    <div className="flex justify-between items-center">
                                         <span className={`text-xs font-black uppercase ${finalDecision === 'APPROVE_BLOCK' ? 'text-red-400' : 'text-slate-400'}`}>
                                            {finalDecision.replace('_', ' ')}
                                         </span>
                                         <div className="text-[9px] font-mono text-slate-500">
                                            Sig: {signature?.substring(0, 16)}...
                                         </div>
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
