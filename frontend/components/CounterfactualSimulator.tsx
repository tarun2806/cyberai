import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { GitCompare, ArrowRight, Zap, RefreshCw, AlertCircle } from 'lucide-react'
import { apiPost } from '@/lib/api'
import { cn } from '@/lib/utils'

interface SimulationResult {
    status: string
    original: {
        score: number
        action: string
        confidence: number
        timestamp: string
    }
    counterfactual: {
        score: number
        action: string
        confidence: number
        timestamp: string
    }
    delta: {
        score_change: number
        action_changed: boolean
        change_type: string
        explanation: string
    }
}

interface CounterfactualSimulatorProps {
    eventId: number
    visible: boolean
}

export function CounterfactualSimulator({ eventId, visible }: CounterfactualSimulatorProps) {
    const [loading, setLoading] = useState(false)
    const [result, setResult] = useState<SimulationResult | null>(null)
    const [error, setError] = useState<string | null>(null)

    const runSimulation = async () => {
        setLoading(true)
        setError(null)
        try {
            const data = await apiPost<SimulationResult>(`/api/scenarios/simulate/${eventId}`)
            setResult(data)
        } catch (e: any) {
            setError(e.message || "Simulation failed")
        } finally {
            setLoading(false)
        }
    }

    if (!visible) return null

    return (
        <div className="border-t border-line-subtle pt-5 mt-5">
            <div className="flex items-center justify-between mb-3.5 gap-3 flex-wrap">
                <h3 className="text-[13px] font-semibold text-ink-200 flex items-center gap-2">
                    <GitCompare className="w-4 h-4 text-violet" />
                    Counterfactual analysis
                </h3>
                {!result && (
                    <button
                        onClick={runSimulation}
                        disabled={loading}
                        className="text-[11px] font-mono font-semibold bg-violet/10 text-violet border border-violet/25 px-3 py-1.5 rounded-lg hover:bg-violet/20 transition-colors flex items-center gap-1.5 disabled:opacity-50"
                    >
                        {loading ? <RefreshCw className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3" />}
                        {loading ? 'Running shadow models…' : 'Run what-if simulation'}
                    </button>
                )}
            </div>

            {error && (
                <div className="p-3 bg-red-400/10 border border-red-400/25 rounded-lg text-[12px] text-red-300 flex items-center gap-2">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                    {error}
                </div>
            )}

            <AnimatePresence>
                {result && (
                    <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        className="rounded-xl border border-dashed border-line bg-void/50 p-4 relative overflow-hidden"
                    >
                        <div className="grid grid-cols-1 sm:grid-cols-[1fr_auto_1fr] gap-4 items-center relative z-10">
                            {/* THEN */}
                            <div>
                                <div className="eyebrow mb-2">Original state</div>
                                <div className="flex justify-between items-center bg-panel px-3 py-2.5 rounded-lg border border-line-subtle">
                                    <span className="text-[11px] font-mono font-bold text-ink-300 uppercase">{result.original.action}</span>
                                    <span className="kpi-value text-[13px] font-bold text-ink-100">{result.original.score}</span>
                                </div>
                            </div>

                            <div className="hidden sm:flex justify-center">
                                <ArrowRight className="w-4 h-4 text-ink-600" />
                            </div>

                            {/* NOW */}
                            <div>
                                <div className="eyebrow mb-2 !text-violet">Hypothetical · today</div>
                                <div className={cn(
                                    'flex justify-between items-center px-3 py-2.5 rounded-lg border',
                                    result.delta.action_changed ? 'bg-violet/10 border-violet/30' : 'bg-panel border-line-subtle'
                                )}>
                                    <span className={cn('text-[11px] font-mono font-bold uppercase', result.delta.action_changed ? 'text-violet' : 'text-ink-500')}>
                                        {result.counterfactual.action}
                                    </span>
                                    <span className="kpi-value text-[13px] font-bold text-ink-100">
                                        {result.counterfactual.score}
                                        {result.delta.score_change !== 0 && (
                                            <span className={cn('ml-1.5 text-[10px]', result.delta.score_change > 0 ? 'text-red-300' : 'text-emerald-300')}>
                                                ({result.delta.score_change > 0 ? '+' : ''}{result.delta.score_change})
                                            </span>
                                        )}
                                    </span>
                                </div>
                            </div>
                        </div>

                        {/* Explanation */}
                        <div className="mt-4 pt-3 border-t border-line-subtle text-[11px] text-ink-500 font-mono flex items-center gap-2">
                            <span className={cn('w-1.5 h-1.5 rounded-full shrink-0', result.delta.action_changed ? 'bg-violet' : 'bg-ink-700')} />
                            {result.delta.explanation}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
