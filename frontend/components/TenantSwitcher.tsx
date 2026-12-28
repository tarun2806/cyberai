"use client"

import React, { useState } from 'react'
import { Building2, ChevronDown, Check, User } from 'lucide-react'
import { useTenant } from '@/contexts/TenantContext'

export default function TenantSwitcher() {
    const { memberships, activeTenant, loading, error, switchTenant } = useTenant()
    const [open, setOpen] = useState(false)

    if (loading) {
        return (
            <div className="px-3 py-1.5 rounded-lg bg-slate-900/50 border border-slate-800 text-xs text-slate-400 animate-pulse">
                Loading workspace...
            </div>
        )
    }

    if (!activeTenant) {
        return (
            <div
                className="px-3 py-1.5 rounded-lg bg-slate-900/50 border border-slate-800 text-xs text-slate-400 flex items-center gap-2"
                title={error || 'No active tenant workspace assigned'}
            >
                <Building2 className="w-3.5 h-3.5 text-slate-500" />
                <span>No Workspace</span>
            </div>
        )
    }

    return (
        <div className="relative">
            <button
                type="button"
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-label="Switch tenant workspace"
                onClick={() => setOpen((v) => !v)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900/70 border border-slate-700/80 hover:border-cyan-500/50 text-xs text-slate-100 transition-colors"
            >
                {activeTenant.tenant_type === 'personal' ? (
                    <User className="w-3.5 h-3.5 text-cyan-400" />
                ) : (
                    <Building2 className="w-3.5 h-3.5 text-cyan-400" />
                )}
                <span className="font-semibold max-w-[140px] truncate">{activeTenant.name}</span>
                <span className="uppercase font-mono text-[10px] px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                    {activeTenant.role}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {open && (
                <div
                    role="listbox"
                    aria-label="Authorized workspaces"
                    className="absolute left-0 top-[115%] w-64 bg-slate-950 border border-slate-800 rounded-xl shadow-2xl overflow-hidden z-[100]"
                >
                    <div className="px-3 py-2 border-b border-slate-800 text-[10px] uppercase font-mono text-slate-500">
                        Authorized Workspaces
                    </div>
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
                                className={`w-full px-3 py-2.5 text-left flex items-center justify-between hover:bg-slate-900 transition-colors ${
                                    isActive ? 'bg-cyan-500/5' : ''
                                }`}
                            >
                                <div className="min-w-0">
                                    <div className="text-xs font-semibold text-slate-100 truncate">{m.name}</div>
                                    <div className="text-[10px] font-mono text-slate-500 uppercase">
                                        {m.tenant_type} · {m.role}
                                    </div>
                                </div>
                                {isActive && <Check className="w-4 h-4 text-cyan-400 shrink-0" />}
                            </button>
                        )
                    })}
                </div>
            )}
        </div>
    )
}
