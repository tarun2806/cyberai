"use client"
import React, { useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import {
    ShieldCheck,
    ChevronRight,
    Loader2,
    Mail,
    Lock,
    Fingerprint,
    Chrome,
    ShieldAlert,
    Activity,
    BrainCircuit,
    Terminal,
    Radar,
    Globe,
    Hexagon
} from 'lucide-react'
import { loginWithEmail, registerWithEmail, loginWithGoogle } from '@/lib/firebase'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/contexts/ToastContext'

const ease = [0.16, 1, 0.3, 1] as const

const features = [
    { icon: ShieldAlert, title: 'Threat Detection', desc: 'Real-time neural monitoring across endpoints, network and identity.' },
    { icon: BrainCircuit, title: 'AI Autopilot', desc: 'Autonomous containment policies executed at machine speed.' },
    { icon: Activity, title: 'Network Pulse', desc: 'Packet-level anomaly scoring with behavioral baselines.' },
    { icon: Radar, title: 'Attack Surface', desc: 'Continuous exposure mapping and prioritised remediation.' },
]

const tickerItems = [
    'PHISH · credential-harvest blocked',
    'MALWARE · entropy anomaly quarantined',
    'C2 · beacon interval deviation flagged',
    'IDENTITY · impossible travel suppressed',
    'NETFLOW · lateral movement chain mapped',
]

export default function LandingPage() {
    const router = useRouter()
    const { user: currentUser, loading: authLoading } = useAuth()

    React.useEffect(() => {
        if (!authLoading && currentUser) {
            router.replace('/dashboard')
        }
    }, [authLoading, currentUser, router])

    const [isRegister, setIsRegister] = useState(false)
    const [isLoading, setIsLoading] = useState(false)
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [username, setUsername] = useState('')

    const { success, error: showToastError } = useToast()

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setIsLoading(true)

        try {
            if (isRegister) {
                const { user, error } = await registerWithEmail(email, password, username)
                if (error) {
                    showToastError(error)
                } else if (user) {
                    success("Identity verification complete. Initializing console…")
                    router.push('/dashboard')
                }
            } else {
                const { user, error } = await loginWithEmail(email, password)
                if (error) {
                    showToastError(error)
                } else if (user) {
                    success("Access granted. Welcome back, operator.")
                    router.push('/dashboard')
                }
            }
        } catch {
            showToastError("Authentication protocol failed.")
        } finally {
            setIsLoading(false)
        }
    }

    const handleGoogle = async () => {
        setIsLoading(true)
        const { user, error } = await loginWithGoogle()
        if (error) {
            showToastError(error)
            setIsLoading(false)
        } else if (user) {
            success("Federated identity verified.")
            router.push('/dashboard')
        }
    }

    return (
        <div className="min-h-screen bg-void text-ink-100 flex relative overflow-hidden font-sans selection:bg-accent/25">
            {/* Ambient background */}
            <div className="absolute inset-0 pointer-events-none bg-noise">
                <div className="absolute inset-0 bg-grid bg-grid-fade opacity-70" />
                <div className="absolute -top-32 -left-32 w-[560px] h-[560px] rounded-full bg-accent/[0.07] blur-[130px]" />
                <div className="absolute top-1/3 -right-40 w-[520px] h-[520px] rounded-full bg-violet/[0.06] blur-[140px]" />
                <div className="absolute bottom-0 left-1/3 w-[420px] h-[420px] rounded-full bg-accent/[0.04] blur-[120px]" />
            </div>

            {/* --- LEFT: BRAND / VALUE PROPOSITION --- */}
            <div className="hidden lg:flex w-[58%] relative flex-col justify-between p-14 xl:p-20 z-10 border-r border-line-subtle">
                {/* Header */}
                <motion.div
                    initial={{ opacity: 0, y: -12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.7, ease }}
                    className="flex items-center gap-3"
                >
                    <div className="relative">
                        <div className="absolute inset-0 bg-accent/25 blur-xl rounded-xl opacity-60" />
                        <div className="relative w-11 h-11 rounded-xl bg-gradient-to-br from-panel to-overlay border border-line-strong flex items-center justify-center">
                            <Hexagon className="w-5 h-5 text-accent" strokeWidth={2.2} />
                            <ShieldCheck className="w-2.5 h-2.5 text-accent absolute" strokeWidth={3} />
                        </div>
                    </div>
                    <div>
                        <span className="text-[15px] font-bold tracking-tight text-white leading-none block">SENTINEL</span>
                        <span className="eyebrow mt-1 block">CyberAI · Security Operations</span>
                    </div>
                </motion.div>

                {/* Hero */}
                <div className="space-y-10 max-w-2xl">
                    <motion.div
                        initial={{ opacity: 0, y: 24 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, delay: 0.15, ease }}
                    >
                        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-accent/20 bg-accent/[0.06] text-accent text-[11px] font-mono mb-7">
                            <Terminal className="w-3 h-3" />
                            <span>v3.0 · SOC CONSOLE</span>
                            <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" />
                        </div>
                        <h1 className="text-[56px] xl:text-[68px] font-bold tracking-[-0.03em] leading-[1.02] text-white">
                            Autonomous<br />
                            <span className="text-gradient">security intelligence</span>
                        </h1>
                        <p className="mt-6 text-[15px] text-ink-400 leading-relaxed max-w-lg border-l-2 border-accent/30 pl-5">
                            Detect, analyse, and neutralise threats across endpoint, network, and identity — powered by neural detection pipelines and deterministic response playbooks.
                        </p>
                    </motion.div>

                    {/* Feature grid */}
                    <div className="grid grid-cols-2 gap-3">
                        {features.map((feature, i) => (
                            <motion.div
                                key={feature.title}
                                initial={{ opacity: 0, y: 16 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.6, delay: 0.35 + i * 0.08, ease }}
                                className="group relative p-4 rounded-xl border border-line-subtle bg-white/[0.02] hover:bg-white/[0.04] hover:border-line-strong transition-all duration-300"
                            >
                                <feature.icon className="w-5 h-5 text-accent/80 group-hover:text-accent transition-colors mb-3" strokeWidth={1.8} />
                                <h3 className="text-[13px] font-semibold text-ink-100">{feature.title}</h3>
                                <p className="text-[11px] text-ink-500 mt-1 leading-relaxed">{feature.desc}</p>
                            </motion.div>
                        ))}
                    </div>
                </div>

                {/* Illustrative signal preview ticker (static sample items — not live telemetry) */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.9, duration: 0.8 }}
                    className="relative overflow-hidden rounded-xl border border-line-subtle bg-void/60 backdrop-blur-sm"
                >
                    <div className="flex items-center gap-2 px-4 py-2.5 border-b border-line-subtle">
                        <span className="w-2 h-2 rounded-full bg-ink-500" />
                        <span className="eyebrow !text-ink-400">Sample signals</span>
                        <span className="ml-auto eyebrow text-ink-600">illustrative preview</span>
                    </div>
                    <div className="relative overflow-hidden py-2.5">
                        <div className="flex gap-10 whitespace-nowrap animate-[marquee_28s_linear_infinite]">
                            {[...tickerItems, ...tickerItems].map((item, i) => (
                                <span key={i} className="flex items-center gap-2 text-[11px] font-mono text-ink-400">
                                    <span className="w-1 h-1 rounded-full bg-accent/60" />
                                    {item}
                                </span>
                            ))}
                        </div>
                    </div>
                </motion.div>
            </div>

            {/* --- RIGHT: AUTH PANEL --- */}
            <div className="flex-1 flex items-center justify-center p-6 sm:p-10 relative z-20">
                <div className="absolute inset-0 bg-void/80 lg:hidden" />

                <motion.div
                    initial={{ opacity: 0, y: 24 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.7, delay: 0.2, ease }}
                    className="w-full max-w-[420px] relative"
                >
                    {/* Mobile brand */}
                    <div className="lg:hidden flex items-center justify-center gap-3 mb-10">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-panel to-overlay border border-line-strong flex items-center justify-center">
                            <Hexagon className="w-5 h-5 text-accent" strokeWidth={2.2} />
                        </div>
                        <span className="text-lg font-bold tracking-tight text-white">SENTINEL</span>
                    </div>

                    <div className="panel p-7 sm:p-8 relative overflow-hidden scanline">
                        {/* Header accent */}
                        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-accent/50 to-transparent" />

                        <div className="mb-7">
                            <p className="eyebrow mb-2">Secure access</p>
                            <h2 className="text-2xl font-bold text-white tracking-tight">
                                {isRegister ? 'Create operator account' : 'Sign in to console'}
                            </h2>
                            <p className="text-[13px] text-ink-500 mt-1.5">
                                {isRegister ? 'Provision a new analyst identity' : 'Authenticate to continue to your workspace'}
                            </p>
                        </div>

                        <form onSubmit={handleSubmit} className="space-y-4">
                            <AnimatePresence mode="popLayout">
                                {isRegister && (
                                    <motion.div
                                        initial={{ opacity: 0, height: 0 }}
                                        animate={{ opacity: 1, height: 'auto' }}
                                        exit={{ opacity: 0, height: 0 }}
                                        transition={{ duration: 0.3, ease }}
                                        className="overflow-hidden"
                                    >
                                        <div className="relative">
                                            <Fingerprint className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600" />
                                            <input
                                                type="text"
                                                placeholder="Operator alias"
                                                value={username}
                                                onChange={(e) => setUsername(e.target.value)}
                                                className="w-full bg-white/[0.03] border border-line rounded-lg py-2.5 pl-10 pr-4 text-sm text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all font-mono"
                                                required
                                            />
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            <div className="space-y-3.5">
                                <div className="relative">
                                    <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600" />
                                    <input
                                        type="email"
                                        id="login-email"
                                        name="email"
                                        autoComplete="email"
                                        placeholder="name@organization.com"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        className="w-full bg-white/[0.03] border border-line rounded-lg py-2.5 pl-10 pr-4 text-sm text-ink-100 placeholder:text-ink-700 hover:border-line-strong focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all font-mono"
                                        required
                                    />
                                </div>
                                <div className="relative">
                                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600" />
                                    <input
                                        type="password"
                                        id="login-password"
                                        name="password"
                                        autoComplete={isRegister ? 'new-password' : 'current-password'}
                                        placeholder="••••••••••••"
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        className="w-full bg-white/[0.03] border border-line rounded-lg py-2.5 pl-10 pr-4 text-sm text-ink-100 placeholder:text-ink-700 hover:border-line-strong focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all font-mono"
                                        required
                                    />
                                </div>
                            </div>

                            <button
                                type="submit"
                                disabled={isLoading}
                                className="w-full relative overflow-hidden bg-accent text-void hover:bg-accent-strong font-bold py-3 rounded-lg flex items-center justify-center gap-2 transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed shadow-[0_0_24px_rgba(34,211,238,0.2)] hover:shadow-[0_0_32px_rgba(34,211,238,0.35)] group/btn"
                            >
                                {isLoading ? (
                                    <>
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                        <span className="text-sm">Authenticating…</span>
                                    </>
                                ) : (
                                    <>
                                        <span className="text-sm">{isRegister ? 'Create account' : 'Sign in'}</span>
                                        <ChevronRight className="w-4 h-4 group-hover/btn:translate-x-0.5 transition-transform" />
                                    </>
                                )}
                            </button>
                        </form>

                        <div className="my-6 flex items-center gap-4">
                            <div className="h-px bg-line-subtle flex-1" />
                            <span className="eyebrow">or continue with</span>
                            <div className="h-px bg-line-subtle flex-1" />
                        </div>

                        <button
                            onClick={handleGoogle}
                            disabled={isLoading}
                            className="w-full bg-white/[0.03] border border-line hover:border-line-strong hover:bg-white/[0.05] text-ink-200 font-medium py-2.5 rounded-lg flex items-center justify-center gap-3 transition-all duration-200 text-sm"
                        >
                            <Chrome className="w-4 h-4" />
                            <span>Google</span>
                        </button>

                        <div className="text-center mt-6">
                            <button
                                onClick={() => setIsRegister(!isRegister)}
                                className="text-[13px] text-ink-500 hover:text-accent transition-colors font-medium"
                            >
                                {isRegister
                                    ? 'Already have an account? Sign in'
                                    : 'New operator? Create account'}
                            </button>
                        </div>
                    </div>

                    {/* Session metadata */}
                    <div className="mt-6 flex items-center justify-center gap-5 text-ink-600">
                        <span className="flex items-center gap-1.5 text-[10px] font-mono uppercase tracking-wider">
                            <Globe className="w-3 h-3" /> TLS 1.3
                        </span>
                        <span className="w-px h-3 bg-line" />
                        <span className="text-[10px] font-mono uppercase tracking-wider">SOC · US-EAST</span>
                        <span className="w-px h-3 bg-line" />
                        <span className="flex items-center gap-1.5 text-[10px] font-mono uppercase tracking-wider">
                            <ShieldCheck className="w-3 h-3" /> MFA ready
                        </span>
                    </div>
                </motion.div>
            </div>
        </div>
    )
}
