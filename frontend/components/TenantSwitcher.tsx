"use client"

import React, { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Building2, ChevronDown, Check, User } from 'lucide-react'
import { useTenant } from '@/contexts/TenantContext'

export default function TenantSwitcher() {
    const { memberships, activeTenant, loading, error, switchTenant } = useTenant()
    const [open, setOpen] = useState(false)
    const ref = useRef<HTMLDivElement>(null)

    useEffect(() => {
        if (!open) return
        const onClick = (e: MouseEvent) => {
            if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
        }
        const onKey = (e: KeyboardEvent) => {
            if (e.key === 'Escape') setOpen(false)
        }
        document.addEventListener('mousedown', onClick)
        document.addEventListener('keydown', onKey)
        return () => {
            document.removeEventListener('mousedown', onClick)
            document.removeEventListener('keydown', onKey)
        }
    }, [open])

    if (loading) {
        return (
            <div className="px-3 py-1.5 rounded-lg border border-line bg-white/[0.03] text-xs text-ink-500 animate-pulse font-mono">
                Loading workspace…
            </div>
        )
    }

    if (!activeTenant) {
        return (
            <div
                className="px-3 py-1.5 rounded-lg border border-line bg-white/[0.03] text-xs text-ink-500 flex items-center gap-2"
                title={error || 'No active tenant workspace assigned'}
            >
                <Building2 className="w-3.5 h-3.5 text-ink-600" />
                <span className="font-mono">No Workspace</span>
            </div>
        )
    }

    return (
        <div className="relative" ref={ref}>
            <button
                type="button"
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-label="Switch tenant workspace"
                onClick={() => setOpen((v) => !v)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-line bg-white/[0.03] hover:border-accent/40 hover:bg-accent/[0.05] text-xs text-ink-100 transition-all"
            >
                {activeTenant.tenant_type === 'personal' ? (
                    <User className="w-3.5 h-3.5 text-accent" />
                ) : (
                    <Building2 className="w-3.5 h-3.5 text-accent" />
                )}
                <span className="font-semibold max-w-[140px] truncate">{activeTenant.name}</span>
                <span className="uppercase font-mono text-[9px] px-1.5 py-0.5 rounded border border-accent/25 bg-accent/10 text-accent tracking-wider">
                    {activeTenant.role}
                </span>
                <ChevronDown className={`w-3.5 h-3.5 text-ink-500 transition-transform ${open ? 'rotate-180' : ''}`} />
            </button>

            <AnimatePresence>
                {open && (
                    <motion.div
                        initial={{ opacity: 0, y: 6, scale: 0.98 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 6, scale: 0.98 }}
                        transition={{ duration: 0.15, ease: [0.16, 1, 0.3, 1] }}
                        role="listbox"
                        aria-label="Authorized workspaces"
                        className="absolute left-0 top-[calc(100%+8px)] w-64 overlay-surface overflow-hidden z-[100]"
                    >
                        <div className="px-3.5 py-2.5 border-b border-line-subtle eyebrow">
                            Authorized workspaces
                        </div>
                        <div className="max-h-[320px] overflow-y-auto scrollbar-thin py-1">
                            {memberships.map((m) => {
                                const isActive = m.tenant_id === activeTenant.tenant_id
                                return (
                                    <button
                                        key={m.tenant_id}
                                        type="button"
                                        role="option"
                                        aria-selected={isActive}
                                        onClick={() => {
                                            switchTenant(m.tenant_id)
                                            setOpen(false)
                                        }}
                                        className={`w-full px-3.5 py-2.5 text-left flex items-center justify-between transition-colors ${
                                            isActive ? 'bg-accent/[0.07]' : 'hover:bg-white/[0.04]'
                                        }`}
                                    >
                                        <div className="min-w-0">
                                            <div className="text-xs font-semibold text-ink-100 truncate">{m.name}</div>
                                            <div className="text-[10px] font-mono text-ink-500 uppercase tracking-wider mt-0.5">
                                                {m.tenant_type} · {m.role}
                                            </div>
                                        </div>
                                        {isActive && <Check className="w-4 h-4 text-accent shrink-0" />}
                                    </button>
                                )
                            })}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
