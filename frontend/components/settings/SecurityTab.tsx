'use client'

import React from 'react'
import { ShieldCheck, BellRing, Timer, KeyRound, Loader2 } from 'lucide-react'
import { Toggle } from '@/components/ui/Toggle'

interface SecurityState {
    twoFactorEnabled: boolean
    sessionTimeout: string
    loginAlerts: boolean
}

interface PasswordFields {
    currentPassword: string
    newPassword: string
    confirmPassword: string
}

interface SecurityTabProps {
    security: SecurityState
    setSecurity: React.Dispatch<React.SetStateAction<SecurityState>>
    passwordFields: PasswordFields
    setPasswordFields: React.Dispatch<React.SetStateAction<PasswordFields>>
    saving: boolean
    onSaveSecurity: () => void
    onChangePassword: () => void
}

const inputClass = "w-full bg-void/60 border border-line rounded-lg px-3.5 py-2.5 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"

function SettingRow({ icon: Icon, title, desc, children }: {
    icon: React.ElementType
    title: string
    desc: string
    children: React.ReactNode
}) {
    return (
        <div className="flex items-center justify-between gap-4 px-4 py-4 rounded-xl bg-void/50 border border-line-subtle">
            <div className="flex items-center gap-3.5 min-w-0">
                <div className="w-9 h-9 rounded-lg bg-white/[0.04] border border-line flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4 text-ink-400" strokeWidth={1.8} />
                </div>
                <div className="min-w-0">
                    <div className="text-[13px] font-semibold text-ink-100">{title}</div>
                    <div className="text-[11px] text-ink-500 mt-0.5">{desc}</div>
                </div>
            </div>
            {children}
        </div>
    )
}

export function SecurityTab({
    security,
    setSecurity,
    passwordFields,
    setPasswordFields,
    saving,
    onSaveSecurity,
    onChangePassword,
}: SecurityTabProps) {
    return (
        <div className="flex flex-col gap-5">
            <div className="panel p-6">
                <h3 className="text-[15px] font-semibold text-white mb-4">Security posture</h3>

                <div className="flex flex-col gap-2.5">
                    <SettingRow
                        icon={ShieldCheck}
                        title="Two-factor authentication"
                        desc="Add an extra verification layer to sign-in"
                    >
                        <span className="px-2 py-0.5 rounded border border-line text-[10px] font-mono font-bold uppercase tracking-wider text-ink-500">
                            Coming soon
                        </span>
                    </SettingRow>

                    <SettingRow
                        icon={BellRing}
                        title="Login alerts"
                        desc="Notify me of new sign-in events"
                    >
                        <Toggle
                            checked={security.loginAlerts}
                            onChange={(v) => setSecurity({ ...security, loginAlerts: v })}
                            label="Login alerts"
                        />
                    </SettingRow>

                    <SettingRow
                        icon={Timer}
                        title="Session timeout"
                        desc="Auto sign-out after inactivity"
                    >
                        <select
                            value={security.sessionTimeout}
                            onChange={(e) => setSecurity({ ...security, sessionTimeout: e.target.value })}
                            className={`${inputClass} w-[140px] cursor-pointer`}
                        >
                            <option value="15">15 minutes</option>
                            <option value="30">30 minutes</option>
                            <option value="60">1 hour</option>
                            <option value="240">4 hours</option>
                        </select>
                    </SettingRow>
                </div>

                <button
                    onClick={onSaveSecurity}
                    disabled={saving}
                    className="mt-5 inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-accent text-void text-[13px] font-bold hover:bg-accent-strong transition-all disabled:opacity-50 shadow-[0_0_16px_rgba(34,211,238,0.15)]"
                >
                    {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                    {saving ? 'Saving…' : 'Save security settings'}
                </button>
            </div>

            <div className="panel p-6">
                <h3 className="flex items-center gap-2 text-[15px] font-semibold text-white mb-1">
                    <KeyRound className="w-4 h-4 text-accent" /> Change password
                </h3>
                <p className="text-[12px] text-ink-500 mb-5">Requires your current password for re-authentication.</p>

                <div className="flex flex-col gap-3 max-w-md">
                    <input
                        type="password"
                        placeholder="Current password"
                        className={inputClass}
                        value={passwordFields.currentPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, currentPassword: e.target.value })}
                    />
                    <input
                        type="password"
                        placeholder="New password (min. 8 characters)"
                        className={inputClass}
                        value={passwordFields.newPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, newPassword: e.target.value })}
                    />
                    <input
                        type="password"
                        placeholder="Confirm new password"
                        className={inputClass}
                        value={passwordFields.confirmPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, confirmPassword: e.target.value })}
                    />
                    <button
                        onClick={onChangePassword}
                        disabled={saving || !passwordFields.newPassword}
                        className="mt-1 inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-white/[0.05] border border-line-strong text-ink-200 text-[13px] font-semibold hover:bg-white/[0.08] hover:text-white transition-all disabled:opacity-40 w-fit"
                    >
                        {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                        {saving ? 'Updating…' : 'Update password'}
                    </button>
                </div>
            </div>
        </div>
    )
}
