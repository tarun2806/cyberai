"use client"
import { useState, useEffect } from 'react'
import { createPortal } from 'react-dom'
import { Siren, Ban, ShieldAlert, BellRing, Play, Bot } from 'lucide-react'
import { cn } from '@/lib/utils'

export type ThreatAction = 'block' | 'quarantine' | 'notify' | 'continue'

interface OrchestratorProps {
    isOpen: boolean
    threatType: string // 'Malware', 'Phishing', 'Network'
    threatDetails: string
    riskScore: number
    onAction: (action: ThreatAction) => void
}

export default function OrchestratorModal({ isOpen, threatType, threatDetails, riskScore, onAction }: OrchestratorProps) {
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        setMounted(true)
        return () => setMounted(false)
    }, [])

    if (!mounted || !isOpen) return null

    // Determine AI recommendation based on score
    const recommendation = riskScore > 80 ? 'block' : riskScore > 50 ? 'quarantine' : 'notify'

    const actions: { id: ThreatAction; label: string; icon: React.ElementType; desc: string; recommended?: boolean }[] = [
        { id: 'block', label: 'Block', icon: Ban, desc: 'Terminate the threat immediately', recommended: recommendation === 'block' },
        { id: 'quarantine', label: 'Quarantine', icon: ShieldAlert, desc: 'Isolate for forensic analysis', recommended: recommendation === 'quarantine' },
        { id: 'notify', label: 'Notify admin', icon: BellRing, desc: 'Alert the on-call analyst', recommended: recommendation === 'notify' },
        { id: 'continue', label: 'Ignore & continue', icon: Play, desc: 'Allow execution to proceed' },
    ]

    const modalContent = (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-[9999] flex items-center justify-center p-4 animate-fadeIn">
            <div className="w-full max-w-[560px] panel overflow-hidden animate-scale-in relative">
                {/* Header */}
                <div className="px-6 py-5 border-b border-red-400/20 bg-gradient-to-r from-red-400/[0.07] to-transparent flex items-center gap-4">
                    <div className="relative">
                        <div className="absolute inset-0 bg-red-400/30 blur-xl rounded-full" />
                        <div className="relative w-12 h-12 rounded-full bg-red-400/15 border border-red-400/40 flex items-center justify-center">
                            <Siren className="w-6 h-6 text-red-300" />
                        </div>
                    </div>
                    <div>
                        <h2 className="text-[18px] font-bold text-red-200 tracking-wide uppercase">
                            Threat intervention
                        </h2>
                        <p className="text-[12px] text-ink-500 mt-0.5">
                            Orchestrator agent paused execution pending operator decision
                        </p>
                    </div>
                </div>

                {/* Body */}
                <div className="p-6">
                    {/* Detection summary */}
                    <div className="mb-5">
                        <p className="eyebrow mb-2">Detected threat</p>
                        <div className="flex items-center gap-3 flex-wrap">
                            <span className="px-2.5 py-1 rounded-md bg-red-400/10 border border-red-400/25 text-red-300 text-[11px] font-mono font-bold uppercase tracking-wider">
                                {threatType}
                            </span>
                            <span className="text-[13px] text-ink-300 font-mono">
                                Risk score <span className="kpi-value font-bold text-red-300">{riskScore}</span>/100
                            </span>
                        </div>
                    </div>

                    <div className="px-4 py-3.5 rounded-xl bg-void/60 border border-line-subtle border-l-2 border-l-red-400/60 mb-6">
                        <p className="text-[13px] text-ink-300 leading-relaxed">{threatDetails}</p>
                    </div>

                    {/* AI recommendation */}
                    <div className="flex items-center gap-2 mb-3.5 text-[12px] text-violet font-mono">
                        <Bot className="w-3.5 h-3.5" />
                        <span>AI recommendation:</span>
                        <strong className="uppercase tracking-wider">{recommendation}</strong>
                    </div>

                    {/* Actions */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {actions.map((action) => (
                            <button
                                key={action.id}
                                onClick={() => onAction(action.id)}
                                className={cn(
                                    'group flex items-center gap-3 px-4 py-3.5 rounded-xl border text-left transition-all duration-200',
                                    action.id === 'block' && 'bg-red-400/[0.08] border-red-400/30 hover:bg-red-400/[0.14]',
                                    action.id === 'quarantine' && 'bg-amber-400/[0.06] border-amber-400/25 hover:bg-amber-400/[0.12]',
                                    action.id === 'notify' && 'bg-violet/[0.06] border-violet/25 hover:bg-violet/[0.12]',
                                    action.id === 'continue' && 'bg-white/[0.02] border-line hover:bg-white/[0.05] hover:border-line-strong',
                                    action.recommended && 'ring-1 ring-accent/30'
                                )}
                            >
                                <action.icon className={cn(
                                    'w-4.5 h-4.5 w-5 h-5 shrink-0',
                                    action.id === 'block' && 'text-red-300',
                                    action.id === 'quarantine' && 'text-amber-300',
                                    action.id === 'notify' && 'text-violet',
                                    action.id === 'continue' && 'text-ink-500'
                                )} />
                                <div className="min-w-0">
                                    <div className={cn(
                                        'text-[13px] font-bold flex items-center gap-1.5',
                                        action.id === 'block' && 'text-red-200',
                                        action.id === 'quarantine' && 'text-amber-200',
                                        action.id === 'notify' && 'text-violet',
                                        action.id === 'continue' && 'text-ink-300'
                                    )}>
                                        {action.label.toUpperCase()}
                                        {action.recommended && (
                                            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-accent/15 border border-accent/30 text-accent">REC</span>
                                        )}
                                    </div>
                                    <div className="text-[11px] text-ink-500 mt-0.5">{action.desc}</div>
                                </div>
                            </button>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    )

    return createPortal(modalContent, document.body)
}
