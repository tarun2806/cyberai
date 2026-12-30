'use client'

import React from 'react'
import { Crown, User as UserIcon, Loader2, Save } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ProfileData {
    name: string
    email: string
    phone: string
    organization: string
}

interface ProfileTabProps {
    profileData: ProfileData
    setProfileData: React.Dispatch<React.SetStateAction<ProfileData>>
    isAdmin: boolean
    saving: boolean
    onSave: () => void
}

const inputClass = "w-full bg-void/60 border border-line rounded-lg px-3.5 py-2.5 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all disabled:opacity-50 disabled:cursor-not-allowed"

function Field({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
    return (
        <div>
            <label className="eyebrow block mb-1.5">{label}</label>
            {children}
            {hint && <p className="text-[11px] text-ink-600 mt-1.5">{hint}</p>}
        </div>
    )
}

export function ProfileTab({
    profileData,
    setProfileData,
    isAdmin,
    saving,
    onSave,
}: ProfileTabProps) {
    return (
        <div className="panel p-6">
            <div className="flex items-center gap-4 mb-7 pb-6 border-b border-line-subtle">
                <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-accent/20 to-violet/20 border border-accent/25 flex items-center justify-center text-accent font-bold text-xl font-mono">
                    {(profileData.name || 'U').charAt(0).toUpperCase()}
                </div>
                <div>
                    <div className="text-[16px] font-semibold text-white">{profileData.name || 'Operator'}</div>
                    <span className={cn(
                        'inline-flex items-center gap-1.5 mt-1 px-2 py-0.5 rounded border text-[10px] font-mono font-bold uppercase tracking-wider',
                        isAdmin
                            ? 'border-violet/25 bg-violet/[0.08] text-violet'
                            : 'border-accent/25 bg-accent/[0.07] text-accent'
                    )}>
                        {isAdmin ? <Crown className="w-3 h-3" /> : <UserIcon className="w-3 h-3" />}
                        {isAdmin ? 'Administrator' : 'Analyst'}
                    </span>
                </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                <Field label="Full name">
                    <input
                        type="text"
                        value={profileData.name}
                        onChange={(e) => setProfileData({ ...profileData, name: e.target.value })}
                        className={inputClass}
                        placeholder="Your full name"
                    />
                </Field>
                <Field label="Email address" hint="Email cannot be changed">
                    <input
                        type="email"
                        value={profileData.email}
                        disabled
                        className={inputClass}
                    />
                </Field>
                <Field label="Phone number">
                    <input
                        type="tel"
                        value={profileData.phone}
                        onChange={(e) => setProfileData({ ...profileData, phone: e.target.value })}
                        placeholder="+1 (555) 000-0000"
                        className={inputClass}
                    />
                </Field>
                <Field label="Organization">
                    <input
                        type="text"
                        value={profileData.organization}
                        onChange={(e) => setProfileData({ ...profileData, organization: e.target.value })}
                        placeholder="Company name"
                        className={inputClass}
                    />
                </Field>
            </div>

            <button
                onClick={onSave}
                disabled={saving}
                className="mt-6 inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-accent text-void text-[13px] font-bold hover:bg-accent-strong transition-all disabled:opacity-50 shadow-[0_0_16px_rgba(34,211,238,0.15)]"
            >
                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                {saving ? 'Saving…' : 'Save changes'}
            </button>
        </div>
    )
}
