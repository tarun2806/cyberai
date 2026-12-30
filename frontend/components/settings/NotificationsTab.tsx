'use client'

import React from 'react'
import { Mail, Bell, Siren, FileBarChart, Loader2, Save } from 'lucide-react'
import { Toggle } from '@/components/ui/Toggle'

interface NotificationsState {
    emailAlerts: boolean
    pushNotifications: boolean
    threatAlerts: boolean
    weeklyReport: boolean
}

interface NotificationsTabProps {
    notifications: NotificationsState
    setNotifications: React.Dispatch<React.SetStateAction<NotificationsState>>
    saving: boolean
    onSave: () => void
}

const items: { key: keyof NotificationsState; label: string; desc: string; icon: React.ElementType }[] = [
    { key: 'emailAlerts', label: 'Email alerts', desc: 'Receive security alerts via email', icon: Mail },
    { key: 'pushNotifications', label: 'Push notifications', desc: 'Real-time browser notifications', icon: Bell },
    { key: 'threatAlerts', label: 'Threat alerts', desc: 'Immediate notification of detected threats', icon: Siren },
    { key: 'weeklyReport', label: 'Weekly report', desc: 'Weekly security posture summary', icon: FileBarChart },
]

export function NotificationsTab({
    notifications,
    setNotifications,
    saving,
    onSave,
}: NotificationsTabProps) {
    return (
        <div className="panel p-6">
            <h3 className="text-[15px] font-semibold text-white mb-1">Notification preferences</h3>
            <p className="text-[12px] text-ink-500 mb-5">Control how and when the SOC reaches you.</p>

            <div className="flex flex-col gap-2.5">
                {items.map((item) => (
                    <div key={item.key} className="flex items-center justify-between gap-4 px-4 py-3.5 rounded-xl bg-void/50 border border-line-subtle">
                        <div className="flex items-center gap-3.5 min-w-0">
                            <div className="w-9 h-9 rounded-lg bg-white/[0.04] border border-line flex items-center justify-center shrink-0">
                                <item.icon className="w-4 h-4 text-ink-400" strokeWidth={1.8} />
                            </div>
                            <div className="min-w-0">
                                <div className="text-[13px] font-semibold text-ink-100">{item.label}</div>
                                <div className="text-[11px] text-ink-500 mt-0.5">{item.desc}</div>
                            </div>
                        </div>
                        <Toggle
                            checked={notifications[item.key]}
                            onChange={(v) => setNotifications({ ...notifications, [item.key]: v })}
                            label={item.label}
                        />
                    </div>
                ))}
            </div>

            <button
                onClick={onSave}
                disabled={saving}
                className="mt-5 inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-accent text-void text-[13px] font-bold hover:bg-accent-strong transition-all disabled:opacity-50 shadow-[0_0_16px_rgba(34,211,238,0.15)]"
            >
                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                {saving ? 'Saving…' : 'Save preferences'}
            </button>
        </div>
    )
}
