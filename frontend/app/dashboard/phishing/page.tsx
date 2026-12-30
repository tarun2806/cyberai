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
    Activity,
    Radar
} from 'lucide-react'
import { apiPost } from '@/lib/api'
import { DecisionTimeline } from '@/components/DecisionTimeline'
import { CounterfactualSimulator } from '@/components/CounterfactualSimulator'
import { cn } from '@/lib/utils'

type ScanMode = 'url' | 'email' | 'sms'

interface ScanResult {
    risk_score: number | null
    event_id?: number | null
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

const ease = [0.16, 1, 0.3, 1] as const

export default function PhishingPage() {
    const [mounted, setMounted] = useState(false)
    const [mode, setMode] = useState<ScanMode>('url')
    const [input, setInput] = useState('')
    const [result, setResult] = useState<ScanResult | null>(null)
    const [error, setError] = useState<string | null>(null)
    const [loading, setLoading] = useState(false)
    const [history, setHistory] = useState<{ input: string; score: number | null; time: string }[]>([])

    useEffect(() => {
        const mountTimer = setTimeout(() => setMounted(true), 0)
        return () => clearTimeout(mountTimer)
    }, [])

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
                risk_score: data.threat_score ?? null,
                event_id: data.event_id ?? null,
                checks: data.checks || [],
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
                score: data.threat_score ?? null,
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
        { id: 'url' as ScanMode, icon: LinkIcon, label: 'URL Scanner', desc: 'Lexical LightGBM', disabled: false },
        { id: 'email' as ScanMode, icon: Mail, label: 'Email Analysis', desc: 'Legacy TF-IDF', disabled: false },
        { id: 'sms' as ScanMode, icon: MessageSquare, label: 'SMS Detection', desc: 'Unavailable', disabled: true }
    ]

    if (!mounted) return null

    const isUnavailable = !result || result.verdict === 'UNAVAILABLE' || result.risk_score === null
    const isPhishingVerdict = !isUnavailable && String(result.verdict).toUpperCase().includes('PHISHING')
    const risk = result?.risk_score ?? 0
    const riskColor = isUnavailable ? 'text-amber-300' : isPhishingVerdict ? 'text-red-300' : risk > 40 ? 'text-amber-300' : 'text-emerald-300'
    const riskBar = isUnavailable ? 'bg-amber-400' : isPhishingVerdict ? 'bg-red-400' : risk > 40 ? 'bg-amber-400' : 'bg-emerald-400'
    const verdictBorder = isUnavailable
        ? 'border-amber-400/25 bg-amber-400/[0.04]'
        : isPhishingVerdict
        ? 'border-red-400/25 bg-red-400/[0.04]'
        : 'border-emerald-400/25 bg-emerald-400/[0.04]'

    return (
        <div className="space-y-6 pb-8">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-5">
                <div>
                    <p className="eyebrow mb-2">Detection · social engineering</p>
                    <h1 className="text-[26px] font-bold text-white tracking-tight leading-none">
                        Phishing Intelligence
                    </h1>
                    <p className="text-[13px] text-ink-500 mt-2 max-w-2xl">
                        Lexical LightGBM URL scoring and legacy 41-token TF-IDF email analysis. SMS detection is not deployed.
                    </p>
                </div>
                <div className="flex items-center gap-2 px-3.5 py-2 rounded-lg border border-line bg-white/[0.03]">
                    <Radar className="w-3.5 h-3.5 text-ink-400" />
                    <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-ink-300">
                        {mode === 'url' ? 'LightGBM URL' : 'TF-IDF email'}
                    </span>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-5">
                {/* Main */}
                <div className="lg:col-span-3 space-y-5">
                    {/* Scanner card */}
                    <motion.div
                        initial={{ opacity: 0, y: 16 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5, ease }}
                        className="panel p-6 md:p-7"
                    >
                        {/* Mode selection */}
                        <div className="grid grid-cols-3 gap-3 mb-7">
                            {modes.map((m) => {
                                const Icon = m.icon
                                const isActive = mode === m.id
                                return (
                                    <button
                                        key={m.id}
                                        disabled={m.disabled}
                                        title={m.disabled ? 'SMS detection model is not deployed' : undefined}
                                        onClick={() => { if (!m.disabled) { setMode(m.id); setResult(null); setInput('') } }}
                                        className={cn(
                                            'flex flex-col items-center justify-center gap-2 p-4 rounded-xl border transition-all duration-200',
                                            m.disabled
                                                ? 'border-line bg-white/[0.01] text-ink-600 opacity-50 cursor-not-allowed'
                                                : isActive
                                                ? 'border-accent/40 bg-accent/[0.07] text-accent shadow-[0_0_20px_rgba(34,211,238,0.08)]'
                                                : 'border-line bg-white/[0.02] text-ink-500 hover:border-line-strong hover:bg-white/[0.04] hover:text-ink-200'
                                        )}
                                    >
                                        <Icon className="w-5 h-5" strokeWidth={1.8} />
                                        <span className="text-[13px] font-semibold">{m.label}</span>
                                        <span className="text-[10px] font-mono text-ink-600 uppercase tracking-wider">{m.desc}</span>
                                    </button>
                                )
                            })}
                        </div>

                        {/* Input */}
                        <div className="mb-5">
                            {mode === 'url' ? (
                                <div className="relative">
                                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600" />
                                    <input
                                        type="text"
                                        value={input}
                                        onChange={(e) => setInput(e.target.value)}
                                        placeholder="Paste suspicious URL (e.g. https://secure-bank-verify.net)…"
                                        className="w-full bg-void/70 border border-line rounded-xl py-3.5 pl-11 pr-4 text-[13px] text-ink-100 placeholder:text-ink-700 font-mono focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
                                    />
                                </div>
                            ) : (
                                <textarea
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder={mode === 'email' ? 'Paste full email body or headers…' : 'Paste message content…'}
                                    rows={7}
                                    className="w-full bg-void/70 border border-line rounded-xl p-4 text-[13px] text-ink-100 placeholder:text-ink-700 font-mono focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all resize-none leading-relaxed"
                                />
                            )}
                        </div>

                        <button
                            onClick={handleScan}
                            disabled={loading || !input.trim()}
                            className={cn(
                                'w-full py-3.5 rounded-xl font-bold text-sm tracking-wide transition-all duration-200 flex items-center justify-center gap-2.5',
                                loading || !input.trim()
                                    ? 'bg-white/[0.04] text-ink-600 border border-line cursor-not-allowed'
                                    : 'bg-accent text-void hover:bg-accent-strong shadow-[0_0_24px_rgba(34,211,238,0.2)] hover:shadow-[0_0_32px_rgba(34,211,238,0.35)]'
                            )}
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                    <span>Analysing threat vectors…</span>
                                </>
                            ) : (
                                <>
                                    <span>Run analysis</span>
                                    <ArrowRight className="w-4 h-4" />
                                </>
                            )}
                        </button>
                    </motion.div>

                    {error && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="rounded-xl border border-red-400/25 bg-red-400/[0.06] p-4 flex items-center gap-3 text-red-300 text-[13px]"
                        >
                            <AlertTriangle className="w-4 h-4 shrink-0" />
                            <span className="font-medium">{error}</span>
                        </motion.div>
                    )}

                    {/* Results */}
                    <AnimatePresence>
                        {result && (
                            <motion.div
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -20 }}
                                transition={{ duration: 0.4, ease }}
                                className="space-y-5"
                            >
                                {/* Verdict */}
                                <div className={cn('relative overflow-hidden rounded-2xl border p-7', verdictBorder)}>
                                    <div className="flex items-start justify-between relative z-10">
                                        <div>
                                            <p className="eyebrow mb-2">Final verdict</p>
                                            <h2 className={cn('text-3xl md:text-4xl font-bold tracking-tight mb-1', isUnavailable ? 'text-amber-300' : isPhishingVerdict ? 'text-red-300' : 'text-emerald-300')}>
                                                {result.verdict}
                                            </h2>
                                            <p className="text-[12px] text-ink-500 font-mono">Composite risk assessment</p>
                                        </div>
                                        <div className="text-right">
                                            <div className={cn('kpi-value text-6xl font-bold leading-none', riskColor)}>
                                                {result.risk_score ?? '—'}
                                            </div>
                                            <span className="eyebrow mt-2 block">Risk score</span>
                                        </div>
                                    </div>

                                    <div className="mt-7">
                                        <div className="h-2 w-full bg-void/80 rounded-full overflow-hidden border border-line-subtle">
                                            <motion.div
                                                initial={{ width: 0 }}
                                                animate={{ width: `${result.risk_score ?? 0}%` }}
                                                transition={{ duration: 1, ease: "easeOut" }}
                                                className={cn('h-full rounded-full', riskBar)}
                                            />
                                        </div>
                                        <div className="flex justify-between mt-2 text-[9px] font-mono font-semibold text-ink-600 uppercase tracking-[0.16em]">
                                            <span>Safe</span>
                                            <span>Suspicious</span>
                                            <span>Critical</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                    {/* Security checks */}
                                    <div className="panel p-6">
                                        <h3 className="flex items-center gap-2 text-[15px] font-semibold text-white mb-5">
                                            <ShieldAlert className="w-4 h-4 text-accent" />
                                            Security checks
                                        </h3>
                                        <div className="space-y-2.5 mb-6">
                                            {result.checks.length === 0 && (
                                                <p className="text-[12px] text-ink-600 font-mono">No detailed check data returned by the analysis engine.</p>
                                            )}
                                            {result.checks.map((check, i) => (
                                                <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-void/50 border border-line-subtle">
                                                    <div className={cn('mt-0.5 w-5 h-5 rounded-md flex items-center justify-center shrink-0',
                                                        check.status === 'pass' ? 'bg-emerald-400/10 text-emerald-300' :
                                                        check.status === 'fail' ? 'bg-red-400/10 text-red-300' :
                                                        'bg-amber-400/10 text-amber-300'
                                                    )}>
                                                        {check.status === 'pass' ? <CheckCircle className="w-3.5 h-3.5" /> :
                                                         check.status === 'fail' ? <AlertTriangle className="w-3.5 h-3.5" /> :
                                                         <Info className="w-3.5 h-3.5" />}
                                                    </div>
                                                    <div className="min-w-0">
                                                        <div className="text-[13px] font-semibold text-ink-100">{check.name}</div>
                                                        <div className="text-[12px] text-ink-500 leading-relaxed mt-0.5">{check.detail}</div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>

                                        {(result.risk_score ?? 0) > 50 && result.event_id != null && (
                                            <DecisionTimeline
                                                eventId={result.event_id}
                                                recommendation={(result.risk_score ?? 0) > 80 ? "BLOCK_ACCESS" : "QUARANTINE_URL"}
                                                threatScore={result.risk_score ?? 0}
                                            />
                                        )}

                                        <CounterfactualSimulator
                                            eventId={result.event_id ?? 0}
                                            visible={result.event_id != null}
                                        />
                                    </div>

                                    {/* AI factors */}
                                    <div className="panel p-6">
                                        <div className="flex items-center justify-between mb-5">
                                            <h3 className="flex items-center gap-2 text-[15px] font-semibold text-white">
                                                <Activity className="w-4 h-4 text-violet" />
                                                AI analysis factors
                                            </h3>
                                            {result.deep_explanation ? (
                                                <div className="flex items-center gap-2">
                                                    <span className="text-[9px] font-mono font-bold px-2 py-0.5 rounded border border-violet/25 bg-violet/[0.08] text-violet tracking-wider uppercase">
                                                        Forensic · SHAP
                                                    </span>
                                                    <span className="text-[10px] text-ink-600 font-mono">
                                                        n={result.deep_explanation.sample_size_info}
                                                    </span>
                                                </div>
                                            ) : (
                                                <div className="flex items-center gap-2">
                                                    <span className="text-[9px] font-mono font-bold px-2 py-0.5 rounded border border-line text-ink-500 tracking-wider uppercase">
                                                        Fast · heuristic
                                                    </span>
                                                    <span className="text-[10px] text-ink-600 font-mono">O(1)</span>
                                                </div>
                                            )}
                                        </div>
                                        <div className="space-y-4">
                                            {result.features.map((f, i) => (
                                                <div key={i}>
                                                    <div className="flex justify-between text-[11px] font-mono mb-1.5">
                                                        <span className="text-ink-400">{f.name}</span>
                                                        <span className={f.impact === 'positive' ? 'text-emerald-300' : 'text-red-300'}>
                                                            {f.value > 0 ? '+' : ''}{(f.value * 100).toFixed(0)}%
                                                        </span>
                                                    </div>
                                                    <div className="h-1.5 w-full bg-void/70 rounded-full overflow-hidden border border-line-subtle">
                                                        <div
                                                            className={cn('h-full rounded-full', f.impact === 'positive' ? 'bg-emerald-400' : 'bg-red-400')}
                                                            style={{ width: `${Math.min(Math.abs(f.value) * 100, 100)}%` }}
                                                        />
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                        <div className="mt-6 p-3.5 rounded-lg bg-violet/[0.05] border border-violet/15 text-[11px] text-ink-400 leading-relaxed">
                                            Feature weights represent each vector&apos;s influence on the classifier&apos;s final confidence score.
                                        </div>
                                    </div>
                                </div>

                                {/* Attack chain */}
                                {result.attack_chain && result.attack_chain.status !== "NO_CHAIN" && (
                                    <motion.div
                                        initial={{ opacity: 0, scale: 0.98 }}
                                        animate={{ opacity: 1, scale: 1 }}
                                        transition={{ duration: 0.4, ease }}
                                        className="panel overflow-hidden"
                                    >
                                        <div className="px-6 py-5 border-b border-line-subtle flex items-center justify-between bg-gradient-to-r from-violet/[0.06] to-transparent">
                                            <div className="flex items-center gap-3">
                                                <div className="p-2 rounded-lg bg-violet/10 border border-violet/20 text-violet">
                                                    <History className="w-5 h-5" />
                                                </div>
                                                <div>
                                                    <h3 className="text-[15px] font-semibold text-white tracking-tight">Attack chain reconstruction</h3>
                                                    <p className="eyebrow mt-0.5">Forensic kill-chain mapping</p>
                                                </div>
                                            </div>
                                            <div className="text-right">
                                                <div className={cn('kpi-value text-lg font-bold', (result.attack_chain.confidence || 0) > 0.7 ? 'text-violet' : 'text-ink-500')}>
                                                    {(result.attack_chain.confidence * 100).toFixed(0)}%
                                                </div>
                                                <div className="eyebrow mt-0.5">Confidence</div>
                                            </div>
                                        </div>

                                        <div className="p-6">
                                            <div className="rounded-xl bg-void/50 border border-line-subtle p-5 mb-8">
                                                <p className="text-ink-300 text-[13px] leading-relaxed whitespace-pre-wrap font-medium">
                                                    {result.attack_chain.narrative}
                                                </p>
                                            </div>

                                            <div className="relative pl-8 border-l border-line space-y-8 ml-3">
                                                {result.attack_chain.chain.map((step, idx) => (
                                                    <motion.div
                                                        key={idx}
                                                        initial={{ opacity: 0, x: -16 }}
                                                        animate={{ opacity: 1, x: 0 }}
                                                        transition={{ delay: 0.15 + (idx * 0.08), duration: 0.4, ease }}
                                                        className="relative"
                                                    >
                                                        <div className={cn(
                                                            'absolute -left-[41px] top-0 px-2.5 py-1 rounded-md text-[10px] font-mono font-bold border z-10',
                                                            idx === 0
                                                                ? 'bg-accent text-void border-accent'
                                                                : 'bg-panel text-ink-500 border-line'
                                                        )}>
                                                            {idx + 1}
                                                        </div>

                                                        <div className="group bg-white/[0.02] border border-line-subtle hover:border-accent/30 rounded-xl p-4 transition-all duration-200">
                                                            <div className="flex justify-between items-start gap-3 mb-2">
                                                                <div className="min-w-0">
                                                                    <div className="text-[10px] text-ink-600 font-mono uppercase tracking-wider mb-1 truncate">
                                                                        {new Date(step.timestamp).toLocaleString()}
                                                                    </div>
                                                                    <h4 className="text-[14px] font-semibold text-white group-hover:text-accent transition-colors uppercase tracking-wide">
                                                                        {step.stage.replace('_', ' ')}
                                                                    </h4>
                                                                </div>
                                                                <div className={cn('px-2 py-1 rounded border text-[10px] font-mono font-bold shrink-0',
                                                                    step.threat_score > 70 ? 'bg-red-400/10 text-red-300 border-red-400/20' : 'bg-accent/10 text-accent border-accent/20'
                                                                )}>
                                                                    T:{step.threat_score}
                                                                </div>
                                                            </div>
                                                            <p className="text-[12px] text-ink-400 leading-relaxed">{step.reason}</p>
                                                        </div>
                                                    </motion.div>
                                                ))}
                                            </div>
                                        </div>
                                        <div className="px-6 py-3 border-t border-line-subtle text-center">
                                            <span className="text-[9px] font-mono text-ink-700 tracking-[0.2em] uppercase">
                                                Heuristic time-series linking · logs pivot · source IP
                                            </span>
                                        </div>
                                    </motion.div>
                                )}
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>

                {/* Sidebar */}
                <div className="space-y-5">
                    {/* History */}
                    <div className="panel p-5">
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="text-[14px] font-semibold text-white flex items-center gap-2">
                                <History className="w-4 h-4 text-ink-500" />
                                Recent scans
                            </h3>
                            {history.length > 0 && (
                                <button
                                    onClick={() => setHistory([])}
                                    className="p-1.5 rounded-md text-ink-600 hover:text-red-300 hover:bg-red-400/10 transition-colors"
                                    title="Clear history"
                                >
                                    <Trash2 className="w-3.5 h-3.5" />
                                </button>
                            )}
                        </div>

                        {history.length === 0 ? (
                            <div className="text-center py-8 text-[12px] text-ink-600">
                                No recent scans
                            </div>
                        ) : (
                            <div className="space-y-2.5">
                                {history.map((h, i) => (
                                    <div key={i} className="p-3 rounded-lg bg-void/50 border border-line-subtle hover:border-line-strong transition-colors">
                                        <div className="flex justify-between items-start mb-1.5">
                                            <span className={cn('text-[9px] font-mono font-bold px-1.5 py-0.5 rounded border uppercase tracking-wider',
                                                (h.score ?? 0) > 50
                                                    ? 'bg-red-400/10 text-red-300 border-red-400/20'
                                                    : 'bg-emerald-400/10 text-emerald-300 border-emerald-400/20'
                                            )}>
                                                Score {h.score ?? 'N/A'}
                                            </span>
                                            <span className="text-[10px] text-ink-600 font-mono">{h.time}</span>
                                        </div>
                                        <div className="text-[11px] text-ink-300 font-mono truncate">
                                            {h.input}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Insights */}
                    <div className="panel p-5 relative overflow-hidden">
                        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-violet/40 to-transparent" />
                        <h3 className="text-[14px] font-semibold text-white flex items-center gap-2 mb-4">
                            <Info className="w-4 h-4 text-violet" />
                            Analyst guidance
                        </h3>
                        <ul className="space-y-3">
                            {[
                                "Hover over links to reveal the true destination URL before clicking.",
                                "Verify sender addresses — display names are trivially spoofed.",
                                "Urgency is the attacker's favourite lever. Slow down.",
                                "HTTPS does not imply safety; phishing sites commonly use valid TLS."
                            ].map((tip, i) => (
                                <li key={i} className="text-[12px] text-ink-400 leading-relaxed pl-3 border-l-2 border-violet/30">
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
