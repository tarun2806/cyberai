"use client"

import React, { useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { 
    Eye, 
    Lock, 
    Mail, 
    ShieldCheck, 
    ChevronRight, 
    Loader2,
    Database,
    Fingerprint,
    Chrome
} from 'lucide-react'
import { loginWithEmail, registerWithEmail, loginWithGoogle } from '@/lib/firebase'
import { useToast } from '@/contexts/ToastContext'

export default function SOCLoginPortal() {
    const router = useRouter()

    React.useEffect(() => {
        router.replace('/dashboard')
    }, [router])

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
            const { user, error } = isRegister 
                ? await registerWithEmail(email, password, username)
                : await loginWithEmail(email, password)

            if (error) {
                showToastError(error)
            } else if (user) {
                success("AUTHORIZATION_SUCCESS // ESTABLISHING_NEURAL_LINK")
                router.push('/dashboard')
            }
        } catch (err: any) {
            showToastError("AUTHENTICATION_FAILED // TERMINATING_REQUEST")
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
            success("SSO_FEDERATION_ESTABLISHED")
            router.push('/dashboard')
        }
    }

    return (
        <div className="min-h-screen bg-background-primary flex items-center justify-center p-6 relative overflow-hidden">
            {/* Structural Grid Background */}
            <div className="absolute inset-0 opacity-[0.03] pointer-events-none" 
                 style={{ backgroundImage: 'linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)', backgroundSize: '60px 60px' }} />
            
            <div className="w-full max-w-sm relative z-10">
                {/* Brand Identifier */}
                <div className="text-center mb-12">
                    <div className="w-14 h-14 bg-primary rounded border border-primary/30 flex items-center justify-center mx-auto mb-6 shadow-2xl shadow-primary/20">
                        <ShieldCheck className="w-8 h-8 text-white" />
                    </div>
                    <h1 className="text-3xl font-black tracking-tighter text-white uppercase italic">
                        Cyber<span className="text-primary italic-none">AI</span>
                    </h1>
                    <p className="text-[10px] font-black tracking-[0.3em] text-text-muted mt-3 uppercase">
                        Enterprise Access Control
                    </p>
                </div>

                {/* Authentication Matrix */}
                <div className="bg-background-surface border border-border p-8 rounded shadow-2xl relative">
                    <div className="mb-8">
                        <h2 className="text-lg font-bold text-white uppercase tracking-tight">{isRegister ? 'Registry Identity' : 'Portal Authorization'}</h2>
                        <div className="h-0.5 w-10 bg-primary mt-2" />
                    </div>

                    <form onSubmit={handleSubmit} className="space-y-4">
                        <AnimatePresence mode="popLayout" initial={false}>
                            {isRegister && (
                                <motion.div 
                                    initial={{ opacity: 0, y: -10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, y: -10 }}
                                    className="relative"
                                >
                                    <Fingerprint className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
                                    <input 
                                        type="text" 
                                        placeholder="OPERATOR_ALIAS"
                                        value={username}
                                        onChange={(e) => setUsername(e.target.value)}
                                        className="w-full bg-background-elevated border border-border rounded py-3 pl-10 pr-4 text-xs focus:outline-none focus:border-primary/50 text-white font-bold"
                                        required
                                    />
                                </motion.div>
                            )}
                        </AnimatePresence>

                        <div className="relative">
                            <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
                            <input 
                                type="email" 
                                placeholder="CORPORATE_EMAIL"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                className="w-full bg-background-elevated border border-border rounded py-3 pl-10 pr-4 text-xs focus:outline-none focus:border-primary/50 text-white font-bold"
                                required
                            />
                        </div>

                        <div className="relative">
                            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
                            <input 
                                type="password" 
                                placeholder="SECURE_KEY"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                className="w-full bg-background-elevated border border-border rounded py-3 pl-10 pr-4 text-xs focus:outline-none focus:border-primary/50 text-white font-bold"
                                required
                            />
                        </div>

                        <button 
                            type="submit" 
                            disabled={isLoading}
                            className="w-full bg-primary hover:bg-primary/90 text-white font-black py-4 rounded flex items-center justify-center gap-2 transition-all disabled:opacity-50 uppercase tracking-widest text-[11px]"
                        >
                            {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : (
                                <>Authenticate Access <ChevronRight className="w-4 h-4" /></>
                            )}
                        </button>
                    </form>

                    <div className="relative my-8">
                        <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-border" /></div>
                        <div className="relative flex justify-center text-[9px] uppercase font-black tracking-widest"><span className="bg-background-surface px-4 text-text-muted">SSO Federation</span></div>
                    </div>

                    <button 
                        onClick={handleGoogle}
                        disabled={isLoading}
                        className="w-full bg-background-elevated border border-border hover:border-text-muted text-text-primary font-bold py-3 rounded flex items-center justify-center gap-3 transition-all text-xs mb-4 disabled:opacity-50"
                    >
                        <Chrome className="w-4 h-4" />
                        Google Corporate Login
                    </button>

                    <div className="text-center pt-4">
                        <button 
                            onClick={() => setIsRegister(!isRegister)}
                            className="text-[10px] font-black text-text-muted hover:text-primary transition-colors uppercase tracking-widest"
                        >
                            {isRegister ? '← Return to Portal' : 'Request Registry Access'}
                        </button>
                    </div>
                </div>

                <div className="mt-12 flex flex-col items-center gap-2 opacity-30">
                    <div className="flex gap-6 text-[9px] font-black text-white uppercase tracking-[0.2em]">
                        <span>Secure Node: 0x882F</span>
                        <span>Protocol: v4.1-LTS</span>
                    </div>
                    <p className="text-[8px] font-bold text-text-muted text-center max-w-[200px] leading-relaxed">
                        UNAUTHORIZED ACCESS IS STRICTLY PROHIBITED. ALL SESSION TELEMETRY IS RECORDED.
                    </p>
                </div>
            </div>
        </div>
    )
}
