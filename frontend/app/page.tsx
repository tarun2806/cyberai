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
    Key
} from 'lucide-react'
import { loginWithEmail, registerWithEmail, loginWithGoogle } from '@/lib/firebase'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/contexts/ToastContext'

// --- Visual Components ---
const GridBackground = () => (
    <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(17,24,39,1),rgba(0,0,0,1))]" />
        <div className="absolute inset-0 opacity-[0.03]" 
             style={{ 
                 backgroundImage: 'linear-gradient(#00f2ff 1px, transparent 1px), linear-gradient(90deg, #00f2ff 1px, transparent 1px)', 
                 backgroundSize: '40px 40px' 
             }} 
        />
        <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-b from-transparent via-slate-950/50 to-slate-950" />
    </div>
)

const GlowingOrb = ({ className }: { className?: string }) => (
    <div className={`absolute rounded-full blur-[100px] opacity-20 pointer-events-none mix-blend-screen ${className}`} />
)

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
                    success("Identity Verification Complete. Initializing Dashboard...")
                    router.push('/dashboard')
                }
            } else {
                const { user, error } = await loginWithEmail(email, password)
                if (error) {
                    showToastError(error)
                } else if (user) {
                    success("Access Granted. Welcome back, Officer.")
                    router.push('/dashboard')
                }
            }
        } catch (err: unknown) {
            showToastError("Authentication Protocol Failed.")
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
            success("Federated Identity Verified.")
            router.push('/dashboard')
        }
    }

    const features = [
        { icon: ShieldAlert, title: 'Threat Detection', desc: 'Real-time neural monitoring' },
        { icon: BrainCircuit, title: 'AI Autopilot', desc: 'Autonomous defense protocols' },
        { icon: Activity, title: 'Network Pulse', desc: 'Packet-level anomaly scanning' },
    ]

    return (
        <div className="min-h-screen bg-slate-950 flex relative overflow-hidden text-white font-sans selection:bg-cyan-500/30 selection:text-cyan-200">
            <GridBackground />
            
            {/* Ambient Lighting */}
            <GlowingOrb className="w-[500px] h-[500px] bg-cyan-500/20 -top-20 -left-20 animate-pulse" />
            <GlowingOrb className="w-[600px] h-[600px] bg-indigo-500/20 -bottom-32 -right-32 animate-pulse delay-700" />

            {/* --- LEFT SECTOR: VISUAL & MARKETING --- */}
            <div className="hidden lg:flex w-7/12 relative flex-col justify-between p-16 z-10 border-r border-cyan-900/10 bg-slate-950/30 backdrop-blur-[2px]">
                {/* Header */}
                <motion.div 
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.8 }}
                    className="flex items-center gap-4"
                >
                    <div className="relative group">
                        <div className="absolute inset-0 bg-cyan-500 blur-lg opacity-20 group-hover:opacity-40 transition-opacity duration-500" />
                        <div className="w-14 h-14 bg-gradient-to-br from-slate-900 to-slate-800 border border-slate-700 rounded-xl flex items-center justify-center relative shadow-2xl">
                            <ShieldCheck className="w-8 h-8 text-cyan-400" />
                        </div>
                    </div>
                    <div>
                        <h1 className="text-3xl font-black tracking-tighter text-white">
                            CYBER<span className="text-cyan-400">AI</span>
                        </h1>
                        <div className="flex items-center gap-2 text-[10px] font-mono text-cyan-600 uppercase tracking-widest">
                            <span className="w-2 h-2 rounded-full bg-cyan-500 animate-ping" />
                            System Online
                        </div>
                    </div>
                </motion.div>

                {/* Hero Content */}
                <div className="space-y-12 max-w-2xl">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, delay: 0.2 }}
                    >
                        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-950/30 border border-cyan-900/30 text-cyan-400 text-xs font-mono mb-6">
                            <Terminal className="w-3 h-3" />
                            <span>v3.0.4 BUILD_STABLE</span>
                        </div>
                        <h2 className="text-6xl font-black tracking-tight leading-[1.1] mb-6">
                            Autonomous <br />
                            <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400 animate-gradient-x">
                                Security Intelligence
                            </span>
                        </h2>
                        <p className="text-lg text-slate-400 leading-relaxed max-w-lg border-l-2 border-cyan-500/30 pl-6">
                            Next-generation SOC platform powered by neural networks. Detect, analyze, and neutralize threats at machine speed.
                        </p>
                    </motion.div>

                    {/* Features Grid */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {features.map((feature, i) => (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, scale: 0.95 }}
                                animate={{ opacity: 1, scale: 1 }}
                                transition={{ delay: 0.4 + (i * 0.1) }}
                                className="group relative p-4 rounded-xl border border-slate-800 bg-slate-900/40 hover:bg-slate-800/60 transition-all duration-300 overflow-hidden"
                            >
                                <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/0 via-cyan-500/5 to-cyan-500/0 translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700" />
                                <div className="flex items-start gap-4">
                                    <div className="p-2 rounded-lg bg-cyan-950/30 text-cyan-400 group-hover:text-cyan-300 group-hover:scale-110 transition-all">
                                        <feature.icon className="w-6 h-6" />
                                    </div>
                                    <div>
                                        <h3 className="text-sm font-bold text-slate-200">{feature.title}</h3>
                                        <p className="text-xs text-slate-500 mt-1">{feature.desc}</p>
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </div>

                {/* Footer Metrics */}
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 1 }}
                    className="flex items-center gap-8 pt-8 border-t border-slate-800/50"
                >
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase text-slate-500 font-bold tracking-wider">Active Nodes</span>
                        <span className="text-xl font-mono text-cyan-400 font-bold">14,203</span>
                    </div>
                    <div className="w-px h-8 bg-slate-800" />
                    <div className="flex flex-col">
                        <span className="text-[10px] uppercase text-slate-500 font-bold tracking-wider">Threats Blocked</span>
                        <span className="text-xl font-mono text-emerald-400 font-bold">99.9%</span>
                    </div>
                    <div className="w-px h-8 bg-slate-800" />
                    <div className="flex items-center gap-2">
                         <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                         <span className="text-xs font-mono text-emerald-500">OPERATIONAL</span>
                    </div>
                </motion.div>
            </div>

            {/* --- RIGHT SECTOR: AUTHENTICATION PORTAL --- */}
            <div className="w-full lg:w-5/12 flex items-center justify-center p-8 relative z-20">
                {/* Mobile Background Helper (only visible on small screens) */}
                <div className="absolute inset-0 bg-slate-950/90 lg:hidden z-[-1]" />

                <motion.div
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.6, delay: 0.2 }}
                    className="w-full max-w-md"
                >   
                    {/* Mobile Logo */}
                    <div className="lg:hidden text-center mb-8">
                         <ShieldCheck className="w-12 h-12 text-cyan-400 mx-auto mb-4" />
                         <h1 className="text-2xl font-black text-white">CYBER<span className="text-cyan-400">AI</span></h1>
                    </div>

                    {/* Auth Card */}
                    <div className="relative group">
                        {/* Glowing Border Effect */}
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-cyan-500 to-indigo-500 rounded-2xl opacity-50 blur group-hover:opacity-75 transition duration-1000 group-hover:duration-200" />
                        
                        <div className="relative bg-slate-950 border border-slate-800 rounded-2xl p-8 overflow-hidden">
                            {/* Decorative Top Bar */}
                            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-cyan-500 to-indigo-600" />
                            
                            <div className="mb-8 relative">
                                <h2 className="text-3xl font-bold text-white mb-2">
                                    {isRegister ? 'Initialize Protocol' : 'Access Terminal'}
                                </h2>
                                <p className="text-slate-400 text-sm">
                                    {isRegister ? 'Create new clearance identity' : 'Enter credentials to proceed'}
                                </p>
                                <div className="absolute -right-4 -top-4 opacity-10">
                                    <Key className="w-24 h-24 text-white rotate-12" />
                                </div>
                            </div>

                            <form onSubmit={handleSubmit} className="space-y-5">
                                <AnimatePresence mode="popLayout">
                                    {isRegister && (
                                        <motion.div
                                            initial={{ opacity: 0, height: 0, marginBottom: 0 }}
                                            animate={{ opacity: 1, height: 'auto', marginBottom: 20 }}
                                            exit={{ opacity: 0, height: 0, marginBottom: 0 }}
                                            className="overflow-hidden"
                                        >
                                            <div className="relative group/input">
                                                <Fingerprint className="absolute left-4 top-3.5 w-5 h-5 text-slate-500 group-focus-within/input:text-cyan-400 transition-colors" />
                                                <input
                                                    type="text"
                                                    placeholder="Operator Alias"
                                                    value={username}
                                                    onChange={(e) => setUsername(e.target.value)}
                                                    className="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-3 pl-12 pr-4 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all font-mono"
                                                    required
                                                />
                                            </div>
                                        </motion.div>
                                    )}
                                </AnimatePresence>

                                <div className="space-y-4">
                                    <div className="relative group/input">
                                        <Mail className="absolute left-4 top-3.5 w-5 h-5 text-slate-500 group-focus-within/input:text-cyan-400 transition-colors" />
                                        <input
                                            type="email"
                                            placeholder="Corporate Email"
                                            value={email}
                                            onChange={(e) => setEmail(e.target.value)}
                                            className="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-3 pl-12 pr-4 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all font-mono"
                                            required
                                        />
                                    </div>

                                    <div className="relative group/input">
                                        <Lock className="absolute left-4 top-3.5 w-5 h-5 text-slate-500 group-focus-within/input:text-cyan-400 transition-colors" />
                                        <input
                                            type="password"
                                            placeholder="Secure Passkey"
                                            value={password}
                                            onChange={(e) => setPassword(e.target.value)}
                                            className="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-3 pl-12 pr-4 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all font-mono"
                                            required
                                        />
                                    </div>
                                </div>

                                <button
                                    type="submit"
                                    disabled={isLoading}
                                    className="w-full relative overflow-hidden bg-white text-slate-950 hover:bg-cyan-50 font-bold py-3.5 rounded-xl flex items-center justify-center gap-2 transition-all transform hover:scale-[1.02] active:scale-[0.98] disabled:opacity-70 disabled:cursor-not-allowed group/btn shadow-[0_0_20px_rgba(255,255,255,0.3)] hover:shadow-[0_0_25px_rgba(255,255,255,0.5)]"
                                >
                                    {isLoading ? (
                                        <>
                                            <Loader2 className="w-5 h-5 animate-spin" />
                                            <span>Processing Request...</span>
                                        </>
                                    ) : (
                                        <>
                                            <span>{isRegister ? 'Confirm Identity' : 'Authenticate'}</span>
                                            <ChevronRight className="w-5 h-5 group-hover/btn:translate-x-1 transition-transform" />
                                        </>
                                    )}
                                </button>
                            </form>

                            <div className="my-8 flex items-center gap-4">
                                <div className="h-px bg-slate-800 flex-1" />
                                <span className="text-[10px] font-bold uppercase text-slate-600 tracking-wider">Federated Access</span>
                                <div className="h-px bg-slate-800 flex-1" />
                            </div>

                            <button
                                onClick={handleGoogle}
                                disabled={isLoading}
                                className="w-full bg-slate-900 border border-slate-700 hover:border-slate-500 hover:bg-slate-800 text-slate-300 font-medium py-3 rounded-xl flex items-center justify-center gap-3 transition-all duration-300 group/google"
                            >
                                <Chrome className="w-5 h-5 group-hover/google:text-white transition-colors" />
                                <span>Sign in with Google</span>
                            </button>

                            <div className="text-center mt-6">
                                <button
                                    onClick={() => setIsRegister(!isRegister)}
                                    className="text-sm text-slate-500 hover:text-cyan-400 transition-colors font-medium"
                                >
                                    {isRegister 
                                        ? 'Existing User? Return to Login' 
                                        : 'New Agent? Request Clearance'}
                                </button>
                            </div>
                        </div>
                    </div>
                    
                    {/* Disclaimer */}
                    <div className="mt-8 text-center">
                        <p className="text-[10px] text-slate-600 font-mono">
                            UNAUTHORIZED ACCESS TO THIS SYSTEM IS STRICTLY PROHIBITED.<br/>
                            ALL IP ADDRESSES ARE LOGGED AND MONITORED.
                        </p>
                    </div>
                </motion.div>
            </div>
        </div>
    )
}
