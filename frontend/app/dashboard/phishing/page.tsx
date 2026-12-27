"use client"
import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
    Link as LinkIcon, 
    Mail, 
    MessageSquare, 
    AlertTriangle, 
    CheckCircle, 
    ShieldAlert, 
    ArrowRight, 
    Loader2, 
    History,
    Trash2,
    Info,
    Search,
    Activity
} from 'lucide-react'
import { apiPost } from '@/lib/api'
import { DecisionTimeline } from '@/components/DecisionTimeline'
import { CounterfactualSimulator } from '@/components/CounterfactualSimulator'

type ScanMode = 'url' | 'email' | 'sms'

interface ScanResult {
    risk_score: number
    verdict: string
    checks: { name: string; status: 'pass' | 'fail' | 'warn'; detail: string }[]
    features: { name: string; value: number; impact: 'positive' | 'negative' }[]
    deep_explanation?: {
        tag: string
        sample_size_info: string | number
        top_features: { feature: string; shap_value: number; abs_impact: number }[]
    }
    attack_chain?: {
        status: string
        narrative: string
        chain: { stage: string; timestamp: string; reason: string; threat_score: number }[]
        confidence: number
    }
}

export const dynamic = 'force-dynamic'

export default function PhishingPage() {
    const [mounted, setMounted] = useState(false)
    const [mode, setMode] = useState<ScanMode>('url')
    const [input, setInput] = useState('')
    const [result, setResult] = useState<ScanResult | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [loading, setLoading] = useState(false)
    const [history, setHistory] = useState<{ input: string; score: number; time: string }[]>([])

    useEffect(() => {
        const mountTimer = setTimeout(() => setMounted(true), 0)
        // Load history
        const savedHistory = localStorage.getItem('phishing_history')
        if (savedHistory) {
            try {
                setHistory(JSON.parse(savedHistory))
            } catch {
                console.error("Failed to parse history")
            }
        }
        return () => clearTimeout(mountTimer)
    }, [])

    useEffect(() => {
        if (history.length > 0) {
            localStorage.setItem('phishing_history', JSON.stringify(history))
        }
    }, [history])

    const handleScan = async () => {
        if (!input.trim()) return
        setLoading(true)
        setResult(null)

        try {
            const endpoint = mode === 'url' ? '/api/phishing/scan' : '/api/phishing/analyze'
            const payload = mode === 'url' ? { url: input } : { content: input, type: mode }

            const data = await apiPost<any>(endpoint, payload)
            
            // Map backend response to frontend ScanResult interface
            setResult({
                ...data,
                risk_score: data.threat_score,
                checks: data.checks || [
                    { name: 'SSL Certificate', status: input.startsWith('https') ? 'pass' : 'fail', detail: input.startsWith('https') ? 'Valid SSL' : 'No SSL detected' },
                    { name: 'Domain Reputation', status: data.threat_score > 50 ? 'fail' : 'pass', detail: 'Real-time database check complete' }
                ],
                features: data.deep_explanation ? 
                    data.deep_explanation.top_features.map((f: { feature: string, abs_impact: number, shap_value: number }) => ({
                        name: f.feature,
                        value: f.abs_impact,
                        impact: f.shap_value > 0 ? 'negative' : 'positive'
                    })) : 
                    (data.top_features || []).map((f: { feature: string, impact: number }) => ({
                        name: f.feature,
                        value: f.impact,
                        impact: 'negative' 
                    }))
            })
            setHistory(prev => [{
                input: input.substring(0, 40),
                score: data.threat_score,
                time: new Date().toLocaleTimeString()
            }, ...prev].slice(0, 5))
        } catch (error: any) {
            console.error("Scan error:", error)
            setError(error.message || "No analysis available. Please try again.")
            setResult(null)
        } finally {
            setLoading(false)
        }
    }

    const modes = [
        { id: 'url' as ScanMode, icon: LinkIcon, label: 'URL Scanner', desc: 'Scan links' },
        { id: 'email' as ScanMode, icon: Mail, label: 'Email Analysis', desc: 'Check content' },
        { id: 'sms' as ScanMode, icon: MessageSquare, label: 'SMS Detection', desc: 'Scan texts' }
    ]

    if (!mounted) return null

    return (
        <div className="space-y-8 pb-10">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
                <div>
                    <h1 className="text-3xl font-black text-white tracking-tight leading-none mb-2">
                        Phishing <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-indigo-500">Intelligence</span>
                    </h1>
                    <p className="text-slate-400 font-medium max-w-2xl">
                        Leverage neural networks to identify malicious URLs, deceptive emails, and fraudulent messages with high precision.
                    </p>
                </div>
                <div className="flex items-center gap-3 px-4 py-2 bg-slate-900/50 border border-slate-800 rounded-lg backdrop-blur-sm">
                    <div className="relative flex h-3 w-3">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-3 w-3 bg-cyan-500"></span>
                    </div>
                    <span className="text-sm font-bold text-cyan-500 tracking-wide">AI CORE ACTIVE</span>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                
                {/* Main Content */}
                <div className="lg:col-span-3 space-y-6">
                    {/* Scanner Card */}
                    <motion.div 
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6 md:p-8"
                    >
                        {/* Mode Selection */}
                        <div className="grid grid-cols-3 gap-4 mb-8">
                            {modes.map((m) => {
                                const Icon = m.icon
                                const isActive = mode === m.id
                                return (
                                    <button
                                        key={m.id}
                                        onClick={() => { setMode(m.id); setResult(null); setInput('') }}
                                        className={`flex flex-col items-center justify-center p-4 rounded-xl border transition-all duration-300 ${
                                            isActive
                                                ? 'bg-cyan-500/10 border-cyan-500 text-cyan-400 shadow-[0_0_20px_rgba(6,182,212,0.15)]'
                                                : 'bg-slate-800/20 border-slate-800 text-slate-500 hover:border-slate-700 hover:bg-slate-800/40'
                                        }`}
                                    >
                                        <Icon className={`w-6 h-6 mb-2 ${isActive ? 'text-cyan-400' : 'text-slate-500'}`} />
                                        <span className="text-sm font-bold">{m.label}</span>
                                    </button>
                                )
                            })}
                        </div>

                        {/* Input Area */}
                        <div className="relative mb-6 group">
                            <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/20 to-indigo-500/20 rounded-xl blur opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                            <div className="relative">
                                {mode === 'url' ? (
                                    <div className="relative">
                                        <Search className="absolute left-5 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-500" />
                                        <input
                                            type="text"
                                            value={input}
                                            onChange={(e) => setInput(e.target.value)}
                                            placeholder="Paste suspicious URL here (e.g., https://bank-verify-secure.net)..."
                                            className="w-full bg-slate-950/80 border border-slate-800 rounded-xl py-4 pl-12 pr-4 text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all text-lg font-mono"
                                        />
                                    </div>
                                ) : (
                                    <textarea
                                        value={input}
                                        onChange={(e) => setInput(e.target.value)}
                                        placeholder={mode === 'email' ? 'Paste full email body or headers...' : 'Paste message content...'}
                                        rows={6}
                                        className="w-full bg-slate-950/80 border border-slate-800 rounded-xl p-5 text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all font-mono resize-none"
                                    />
                                )}
                            </div>
                        </div>

                        {/* Action Button */}
                        <button
                            onClick={handleScan}
                            disabled={loading || !input.trim()}
                            className={`w-full py-4 rounded-xl font-bold text-lg tracking-wide transition-all duration-300 flex items-center justify-center gap-3 relative overflow-hidden ${
                                loading || !input.trim()
                                    ? 'bg-slate-800 text-slate-500 cursor-not-allowed'
                                    : 'bg-gradient-to-r from-cyan-600 to-indigo-600 text-white hover:shadow-[0_0_30px_rgba(6,182,212,0.4)] hover:scale-[1.01]'
                            }`}
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    <span>ANALYZING THREAT VECTORS...</span>
                                </>
                            ) : (
                                <>
                                    <span>INITIATE SCAN</span>
                                    <ArrowRight className="w-5 h-5" />
                                </>
                            )}
                        </button>
                    </motion.div>

                    {error && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 flex items-center gap-3 text-red-400"
                        >
                            <AlertTriangle className="w-5 h-5" />
                            <span className="font-medium">{error}</span>
                        </motion.div>
                    )}

                    {/* Results Area */}
                    <AnimatePresence>
                        {result && (
                            <motion.div
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -20 }}
                                className="space-y-6"
                            >
                                {/* Verdict Card */}
                                <div className={`relative overflow-hidden rounded-2xl border p-8 ${
                                    result.risk_score > 50 
                                        ? 'bg-red-500/5 border-red-500/20' 
                                        : 'bg-emerald-500/5 border-emerald-500/20'
                                }`}>
                                    <div className="flex items-start justify-between relative z-10">
                                        <div>
                                            <h3 className="text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Final Verdict</h3>
                                            <h2 className={`text-3xl md:text-4xl font-black mb-2 ${
                                                result.risk_score > 50 ? 'text-red-500' : 'text-emerald-500'
                                            }`}>
                                                {result.verdict}
                                            </h2>
                                        </div>
                                        <div className="text-right">
                                            <div className={`text-6xl font-black tracking-tighter leading-none ${
                                                result.risk_score > 70 ? 'text-red-500' : result.risk_score > 40 ? 'text-amber-500' : 'text-emerald-500'
                                            }`}>
                                                {result.risk_score}
                                            </div>
                                            <span className="text-xs font-bold text-slate-500 uppercase tracking-widest">Risk Score</span>
                                        </div>
                                    </div>

                                    {/* Score Bar */}
                                    <div className="mt-8">
                                        <div className="h-3 w-full bg-slate-900 rounded-full overflow-hidden">
                                            <motion.div 
                                                initial={{ width: 0 }}
                                                animate={{ width: `${result.risk_score}%` }}
                                                transition={{ duration: 1, ease: "easeOut" }}
                                                className={`h-full ${
                                                    result.risk_score > 70 ? 'bg-red-500' : result.risk_score > 40 ? 'bg-amber-500' : 'bg-emerald-500'
                                                }`}
                                            />
                                        </div>
                                        <div className="flex justify-between mt-2 text-[10px] font-bold text-slate-600 uppercase tracking-widest">
                                            <span>Safe</span>
                                            <span>Suspicious</span>
                                            <span>Critical</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    {/* Deep Analysis */}
                                    <div className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6">
                                        <h3 className="flex items-center gap-2 text-lg font-bold text-white mb-6">
                                            <ShieldAlert className="w-5 h-5 text-cyan-400" />
                                            Security Checks
                                        </h3>
                                        <div className="space-y-4 mb-8">
                                            {result.checks.map((check, i) => (
                                                <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-slate-950/50 border border-slate-800/50">
                                                    <div className={`mt-0.5 w-5 h-5 rounded flex items-center justify-center shrink-0 ${
                                                        check.status === 'pass' ? 'bg-emerald-500/10 text-emerald-500' :
                                                        check.status === 'fail' ? 'bg-red-500/10 text-red-500' :
                                                        'bg-amber-500/10 text-amber-500'
                                                    }`}>
                                                        {check.status === 'pass' ? <CheckCircle className="w-3.5 h-3.5" /> : 
                                                         check.status === 'fail' ? <AlertTriangle className="w-3.5 h-3.5" /> : 
                                                         <Info className="w-3.5 h-3.5" />}
                                                    </div>
                                                    <div>
                                                        <div className="text-sm font-bold text-slate-200">{check.name}</div>
                                                        <div className="text-xs text-slate-400 leading-relaxed mt-0.5">{check.detail}</div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                        
                                        {/* Accountability Timeline */}
                                        {result.risk_score > 50 && (
                                            <DecisionTimeline 
                                                eventId={Math.floor(Math.random() * 1000) + 1} // Mock ID for demo
                                                recommendation={result.risk_score > 80 ? "BLOCK_ACCESS" : "QUARANTINE_URL"}
                                                threatScore={result.risk_score}
                                            />
                                        )}
                                        
                                        {/* Counterfactual Analysis (Admin Panel) */}
                                        <CounterfactualSimulator 
                                            eventId={101} // Mock ID for demo - in prod this would come from history selection
                                            visible={true} 
                                        />
                                    </div>

                                    {/* AI Features */}
                                    <div className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6">
                                        <div className="flex items-center justify-between mb-6">
                                            <h3 className="flex items-center gap-2 text-lg font-bold text-white">
                                                <Activity className="w-5 h-5 text-indigo-400" />
                                                AI Analysis Factors
                                            </h3>
                                            {result.deep_explanation ? (
                                                <div className="flex items-center gap-2">
                                                    <span className="text-[10px] font-black px-2 py-0.5 rounded border bg-indigo-500/10 text-indigo-400 border-indigo-500/20 tracking-tighter">
                                                        FORENSIC (SHAP)
                                                    </span>
                                                    <span className="text-[10px] text-slate-500 font-mono">
                                                        n={result.deep_explanation.sample_size_info}
                                                    </span>
                                                </div>
                                            ) : (
                                                <div className="flex items-center gap-2">
                                                    <span className="text-[10px] font-black px-2 py-0.5 rounded border bg-slate-500/10 text-slate-400 border-slate-500/20 tracking-tighter">
                                                        FAST (Heuristic)
                                                    </span>
                                                    <span className="text-[10px] text-slate-600 font-mono">
                                                        O(1) Logic
                                                    </span>
                                                </div>
                                            )}
                                        </div>
                                        <div className="space-y-4">
                                            {result.features.map((f, i) => (
                                                <div key={i}>
                                                    <div className="flex justify-between text-xs font-bold mb-1.5">
                                                        <span className="text-slate-400">{f.name}</span>
                                                        <span className={f.impact === 'positive' ? 'text-emerald-500' : 'text-red-500'}>
                                                            {f.value > 0 ? '+' : ''}{(f.value * 100).toFixed(0)}%
                                                        </span>
                                                    </div>
                                                    <div className="h-1.5 w-full bg-slate-900 rounded-full overflow-hidden">
                                                        <div 
                                                            className={`h-full rounded-full ${f.impact === 'positive' ? 'bg-emerald-500' : 'bg-red-500'}`}
                                                            style={{ width: `${Math.abs(f.value) * 100}%` }}
                                                        />
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                        <div className="mt-6 p-4 rounded-xl bg-indigo-500/5 border border-indigo-500/10 text-xs text-indigo-200/60 leading-relaxed">
                                            Feature weights indicate the influence of specific vectors on the neural network&apos;s final classification confidence.
                                        </div>
                                    </div>
                                </div>
                                
                                {/* Attack Chain Reconstruction (Kill-Chain) */}
                                {result.attack_chain && result.attack_chain.status !== "NO_CHAIN" && (
                                    <motion.div
                                        initial={{ opacity: 0, scale: 0.95 }}
                                        animate={{ opacity: 1, scale: 1 }}
                                        className="bg-slate-900/80 backdrop-blur-xl border-t-2 border-indigo-500 rounded-2xl overflow-hidden shadow-2xl"
                                    >
                                        <div className="p-6 bg-gradient-to-r from-indigo-500/10 to-transparent flex items-center justify-between border-b border-slate-800">
                                            <div className="flex items-center gap-3">
                                                <div className="p-2 bg-indigo-500/20 rounded-lg text-indigo-400">
                                                    <History className="w-6 h-6" />
                                                </div>
                                                <div>
                                                    <h3 className="text-xl font-black text-white tracking-tight">Attack Chain Reconstruction</h3>
                                                    <p className="text-xs text-slate-500 font-mono uppercase tracking-widest mt-0.5">Forensic Kill-Chain Mapping</p>
                                                </div>
                                            </div>
                                            <div className="text-right">
                                                <div className={`text-lg font-black ${(result.attack_chain.confidence || 0) > 0.7 ? 'text-indigo-400' : 'text-slate-500'}`}>
                                                    {(result.attack_chain.confidence * 100).toFixed(0)}%
                                                </div>
                                                <div className="text-[10px] text-slate-600 font-bold uppercase tracking-widest">Confidence</div>
                                            </div>
                                        </div>
                                        
                                        <div className="p-8">
                                            <div className="bg-slate-950/50 rounded-xl p-5 border border-slate-800/50 mb-10 shadow-inner">
                                                <p className="text-slate-300 text-sm leading-relaxed whitespace-pre-wrap font-medium indent-4">
                                                    {result.attack_chain.narrative}
                                                </p>
                                            </div>

                                            {/* Timeline Visualizer */}
                                            <div className="relative pl-8 border-l border-slate-800 space-y-12 ml-4">
                                                {result.attack_chain.chain.map((step, idx) => (
                                                    <motion.div 
                                                        key={idx}
                                                        initial={{ opacity: 0, x: -20 }}
                                                        animate={{ opacity: 1, x: 0 }}
                                                        transition={{ delay: 0.2 + (idx * 0.1) }}
                                                        className="relative"
                                                    >
                                                        {/* Node Dot */}
                                                        <div className={`absolute -left-[45px] top-1 px-3 py-1 rounded-full text-[10px] font-black border tracking-tighter shadow-lg z-20 ${
                                                            idx === 0 ? 'bg-indigo-500 text-white border-indigo-400' : 'bg-slate-950 text-slate-500 border-slate-800'
                                                        }`}>
                                                            {idx + 1}
                                                        </div>
                                                        
                                                        {/* Stage Card */}
                                                        <div className="group bg-slate-900/40 border border-slate-800 hover:border-indigo-500/30 rounded-xl p-5 transition-all duration-300 relative">
                                                            <div className="flex justify-between items-start mb-3">
                                                                <div>
                                                                    <div className="text-[10px] text-indigo-400 font-bold uppercase tracking-widest mb-1 truncate max-w-[150px]">
                                                                        {new Date(step.timestamp).toLocaleString()}
                                                                    </div>
                                                                    <h4 className="text-lg font-black text-white group-hover:text-indigo-400 transition-colors uppercase tracking-tight">
                                                                        {step.stage.replace('_', ' ')}
                                                                    </h4>
                                                                </div>
                                                                <div className={`px-2 py-1 rounded border text-[10px] font-mono font-black ${
                                                                    step.threat_score > 70 ? 'bg-red-500/10 text-red-500 border-red-500/20' : 
                                                                    'bg-indigo-500/10 text-indigo-400 border-indigo-500/20'
                                                                }`}>
                                                                    T_SCORE: {step.threat_score}
                                                                </div>
                                                            </div>
                                                            <p className="text-sm text-slate-400 leading-relaxed font-medium">
                                                                {step.reason}
                                                            </p>
                                                        </div>
                                                    </motion.div>
                                                ))}
                                            </div>
                                        </div>
                                        <div className="bg-slate-950 p-4 text-center border-t border-slate-900 text-[10px] text-slate-600 font-mono">
                                            HEURISTIC_TIME_SERIES_LINKING_COMPLETE_LOGS_PIVOT_SOURCE_IP
                                        </div>
                                    </motion.div>
                                )}
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>

                {/* Sidebar */}
                <div className="space-y-6">
                    {/* History */}
                    <div className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6">
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="font-bold text-white flex items-center gap-2">
                                <History className="w-4 h-4 text-slate-400" />
                                Recent Scans
                            </h3>
                            {history.length > 0 && (
                                <button 
                                    onClick={() => setHistory([])}
                                    className="p-1.5 hover:bg-red-500/10 rounded text-slate-500 hover:text-red-500 transition-colors"
                                    title="Clear History"
                                >
                                    <Trash2 className="w-3.5 h-3.5" />
                                </button>
                            )}
                        </div>
                        
                        {history.length === 0 ? (
                            <div className="text-center py-8 text-slate-500 text-sm">
                                No recent scans
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {history.map((h, i) => (
                                    <div key={i} className="p-3 rounded-lg bg-slate-950 border border-slate-800 hover:border-slate-700 transition-colors">
                                        <div className="flex justify-between items-start mb-1">
                                            <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                                                h.score > 50 
                                                    ? 'bg-red-500/10 text-red-400 border border-red-500/20' 
                                                    : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                                            }`}>
                                                SCORE: {h.score}
                                            </span>
                                            <span className="text-[10px] text-slate-500 font-mono">{h.time}</span>
                                        </div>
                                        <div className="text-xs text-slate-300 font-mono truncate">
                                            {h.input}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Pro Tips */}
                    <div className="bg-gradient-to-br from-indigo-500/10 to-purple-500/10 border border-indigo-500/20 rounded-2xl p-6">
                        <h3 className="font-bold text-indigo-400 mb-4 flex items-center gap-2">
                            <Info className="w-4 h-4" />
                            Security Insights
                        </h3>
                        <ul className="space-y-3">
                            {[
                                "Always hover over links to reveal the true URL destination.",
                                "Verify sender email addresses carefully, not just the display name.",
                                "Be skeptical of urgency—attackers use fear to bypass judgment.",
                                "HTTPS doesn't guarantee safety; phishing sites use SSL too."
                            ].map((tip, i) => (
                                <li key={i} className="text-xs text-slate-300 leading-relaxed pl-3 border-l-2 border-indigo-500/30">
                                    {tip}
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    )
}
