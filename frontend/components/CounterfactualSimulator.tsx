import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { GitCompare, ArrowRight, Zap, RefreshCw, AlertCircle } from 'lucide-react'
import { apiPost } from '@/lib/api'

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
        <div className="border-t border-slate-800 pt-6 mt-6">
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-bold text-slate-300 flex items-center gap-2">
                    <GitCompare className="w-4 h-4 text-indigo-400" />
                    Counterfactual Analysis
                </h3>
                {!result && (
                    <button 
                        onClick={runSimulation}
                        disabled={loading}
                        className="text-xs bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-3 py-1.5 rounded-lg hover:bg-indigo-500/20 transition-colors flex items-center gap-2"
                    >
                        {loading ? <RefreshCw className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3" />}
                        {loading ? 'Running Shadow Models...' : 'Run "What-If" Simulation'}
                    </button>
                )}
            </div>

            {error && (
                <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-xs text-red-400 flex items-center gap-2">
                    <AlertCircle className="w-3.5 h-3.5" />
                    {error}
                </div>
            )}

            <AnimatePresence>
                {result && (
                    <motion.div 
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        className="bg-slate-950/50 rounded-xl border border-dashed border-slate-700 p-4 relative overflow-hidden"
                    >
                        <div className="grid grid-cols-7 gap-4 items-center relative z-10">
                            {/* THEN */}
                            <div className="col-span-3">
                                <div className="text-[10px] text-slate-500 uppercase font-bold tracking-wider mb-2">Original State</div>
                                <div className="flex justify-between items-center bg-slate-900 p-2 rounded border border-slate-800">
                                    <span className="text-xs font-mono font-bold text-slate-300">{result.original.action}</span>
                                    <span className="text-xs font-bold text-white">{result.original.score}</span>
                                </div>
                            </div>

                            {/* ARROW */}
                            <div className="col-span-1 flex justify-center">
                                <ArrowRight className="w-4 h-4 text-slate-600" />
                            </div>

                            {/* NOW */}
                            <div className="col-span-3">
                                <div className="text-[10px] text-indigo-400 uppercase font-bold tracking-wider mb-2">Hypothetical (Today)</div>
                                <div className={`flex justify-between items-center p-2 rounded border ${
                                    result.delta.action_changed ? 'bg-indigo-500/10 border-indigo-500/30' : 'bg-slate-900 border-slate-800'
                                }`}>
                                    <span className={`text-xs font-mono font-bold ${result.delta.action_changed ? 'text-indigo-300' : 'text-slate-500'}`}>
                                        {result.counterfactual.action}
                                    </span>
                                    <span className="text-xs font-bold text-white">
                                        {result.counterfactual.score} 
                                        {result.delta.score_change !== 0 && (
                                            <span className={`ml-1 text-[9px] ${result.delta.score_change > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                                                ({result.delta.score_change > 0 ? '+' : ''}{result.delta.score_change})
                                            </span>
                                        )}
                                    </span>
                                </div>
                            </div>
                        </div>

                        {/* Explanation */}
                        <div className="mt-4 pt-3 border-t border-slate-800/50 text-xs text-slate-400 font-mono flex items-center gap-2">
                             <div className={`w-1.5 h-1.5 rounded-full ${result.delta.action_changed ? 'bg-indigo-500' : 'bg-slate-600'}`}></div>
                             {result.delta.explanation}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
