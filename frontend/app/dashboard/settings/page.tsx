"use client"
import React, { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useTheme } from '@/contexts/ThemeContext'
import { useAuth } from '@/contexts/AuthContext'
import { auth, EmailAuthProvider, reauthenticateWithCredential } from '@/lib/firebase'
import { useToast } from '@/contexts/ToastContext'
import { apiGet, apiPost, apiPut } from '@/lib/api'
import { ProfileTab } from '@/components/settings/ProfileTab'
import { SecurityTab } from '@/components/settings/SecurityTab'
import { NotificationsTab } from '@/components/settings/NotificationsTab'
import { User, ShieldCheck, Bell, Moon, AlertTriangle, Loader2, Settings2 } from 'lucide-react'
import { cn } from '@/lib/utils'

type SettingsTab = 'profile' | 'security' | 'notifications' | 'appearance' | 'danger'

export const dynamic = 'force-dynamic'

export default function SettingsPage() {
    const { theme, toggleTheme } = useTheme()
    const { profile, logout, isAdmin } = useAuth()
    const { success, error: showError } = useToast()
    const router = useRouter()

    const [activeTab, setActiveTab] = useState<SettingsTab>('profile')
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)

    // Form states
    const [profileData, setProfileData] = useState({
        name: profile?.displayName || '',
        email: profile?.email || '',
        phone: '',
        organization: ''
    })

    const [security, setSecurity] = useState({
        twoFactorEnabled: false,
        sessionTimeout: '30',
        loginAlerts: true
    })

    const [passwordFields, setPasswordFields] = useState({
        currentPassword: '',
        newPassword: '',
        confirmPassword: ''
    })

    const [notifications, setNotifications] = useState({
        emailAlerts: true,
        pushNotifications: false,
        threatAlerts: true,
        weeklyReport: true
    })

    useEffect(() => {
        const loadSettings = async () => {
            try {
                setLoading(true)
                // Load profile
                try {
                    const profileRes = await apiGet<any>('/api/settings/profile')
                    setProfileData({
                        name: profileRes.displayName || profile?.displayName || '',
                        email: profileRes.email || profile?.email || '',
                        phone: profileRes.phone || '',
                        organization: profileRes.organization || ''
                    })
                } catch {
                    setProfileData({
                        name: profile?.displayName || '',
                        email: profile?.email || '',
                        phone: '',
                        organization: ''
                    })
                }

                // Load security
                try {
                    const secRes = await apiGet<any>('/api/settings/security')
                    setSecurity({
                        twoFactorEnabled: secRes.twoFactorEnabled || false,
                        sessionTimeout: secRes.sessionTimeout?.toString() || '30',
                        loginAlerts: secRes.loginAlerts ?? true
                    })
                } catch { }

                // Load notifications
                try {
                    const notifRes = await apiGet<any>('/api/settings/notifications')
                    setNotifications(notifRes)
                } catch { }
            } catch {
                showError('Failed to load settings')
            } finally {
                setLoading(false)
            }
        }

        loadSettings()
    }, [profile, showError])

    const handleSaveProfile = async () => {
        try {
            setSaving(true)
            await apiPut('/api/settings/profile', {
                displayName: profileData.name,
                phone: profileData.phone,
                organization: profileData.organization
            })
            success('Profile updated successfully')
        } catch (err: any) {
            showError(err.message || 'Failed to save profile')
        } finally {
            setSaving(false)
        }
    }

    const handleSaveSecurity = async () => {
        try {
            setSaving(true)
            await apiPut('/api/settings/security', {
                twoFactorEnabled: security.twoFactorEnabled,
                sessionTimeout: parseInt(security.sessionTimeout),
                loginAlerts: security.loginAlerts
            })
            success('Security settings updated')
        } catch (err: any) {
            showError(err.message || 'Failed to save security settings')
        } finally {
            setSaving(false)
        }
    }

    const handleChangePassword = async () => {
        if (passwordFields.newPassword !== passwordFields.confirmPassword) {
            showError('New passwords do not match')
            return
        }
        if (passwordFields.newPassword.length < 8) {
            showError('Password must be at least 8 characters')
            return
        }

        try {
            setSaving(true)

            // Re-authenticate user with current password
            const user = auth.currentUser
            if (!user || !user.email) {
                showError('User not authenticated')
                return
            }
            const credential = EmailAuthProvider.credential(user.email, passwordFields.currentPassword)
            await reauthenticateWithCredential(user, credential)

            await apiPost('/api/settings/password/change', {
                currentPassword: passwordFields.currentPassword,
                newPassword: passwordFields.newPassword
            })
            success('Password changed successfully')
            setPasswordFields({
                currentPassword: '',
                newPassword: '',
                confirmPassword: ''
            })
        } catch (err: any) {
            if (err.code === 'auth/invalid-credential' || err.code === 'auth/wrong-password') {
                showError('Incorrect current password')
            } else {
                showError(err.message || 'Failed to change password')
            }
        } finally {
            setSaving(false)
        }
    }

    const handleSaveNotifications = async () => {
        try {
            setSaving(true)
            await apiPut('/api/settings/notifications', notifications)
            success('Notification preferences updated')
        } catch (err: any) {
            showError(err.message || 'Failed to save notification preferences')
        } finally {
            setSaving(false)
        }
    }

    const handleLogout = async () => {
        await logout()
        router.push('/')
    }

    const tabs: { id: SettingsTab; label: string; icon: React.ElementType }[] = [
        { id: 'profile', label: 'Profile', icon: User },
        { id: 'security', label: 'Security', icon: ShieldCheck },
        { id: 'notifications', label: 'Notifications', icon: Bell },
        { id: 'appearance', label: 'Appearance', icon: Moon },
        { id: 'danger', label: 'Danger Zone', icon: AlertTriangle },
    ]

    if (loading) {
        return (
            <div className="flex items-center justify-center py-24">
                <Loader2 className="w-6 h-6 text-accent animate-spin" />
            </div>
        )
    }

    return (
        <div className="space-y-5 pb-8">
            {/* Header */}
            <div>
                <p className="eyebrow mb-2">Configuration</p>
                <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                    <span className="w-10 h-10 rounded-xl bg-accent/[0.08] border border-accent/20 flex items-center justify-center">
                        <Settings2 className="w-5 h-5 text-accent" strokeWidth={1.8} />
                    </span>
                    Settings
                </h1>
                <p className="text-[13px] text-ink-500 mt-2.5">
                    Manage account preferences, security posture, and notifications.
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-[220px_1fr] gap-5 items-start">
                {/* Tabs */}
                <div className="flex lg:flex-col gap-1 p-1.5 rounded-xl border border-line bg-white/[0.02] lg:sticky lg:top-24">
                    {tabs.map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={cn(
                                'flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg text-[13px] font-medium transition-all text-left',
                                activeTab === tab.id
                                    ? 'bg-accent/12 text-accent border border-accent/25'
                                    : tab.id === 'danger'
                                        ? 'text-red-300/70 hover:text-red-300 hover:bg-red-400/[0.06] border border-transparent'
                                        : 'text-ink-400 hover:text-ink-100 hover:bg-white/[0.04] border border-transparent'
                            )}
                        >
                            <tab.icon className="w-4 h-4 shrink-0" strokeWidth={1.8} />
                            {tab.label}
                        </button>
                    ))}
                </div>

                {/* Content */}
                <div className="min-w-0">
                    {activeTab === 'profile' && (
                        <ProfileTab
                            profileData={profileData}
                            setProfileData={setProfileData}
                            isAdmin={isAdmin}
                            saving={saving}
                            onSave={handleSaveProfile}
                        />
                    )}

                    {activeTab === 'security' && (
                        <SecurityTab
                            security={security}
                            setSecurity={setSecurity}
                            passwordFields={passwordFields}
                            setPasswordFields={setPasswordFields}
                            saving={saving}
                            onSaveSecurity={handleSaveSecurity}
                            onChangePassword={handleChangePassword}
                        />
                    )}

                    {activeTab === 'notifications' && (
                        <NotificationsTab
                            notifications={notifications}
                            setNotifications={setNotifications}
                            saving={saving}
                            onSave={handleSaveNotifications}
                        />
                    )}

                    {activeTab === 'appearance' && (
                        <div className="panel p-6">
                            <p className="eyebrow mb-2">Display</p>
                            <h3 className="text-[16px] font-semibold text-white mb-5">Theme</h3>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                                <button
                                    onClick={() => theme !== 'dark' && toggleTheme()}
                                    className={cn(
                                        'p-5 rounded-xl border text-center transition-all',
                                        theme === 'dark'
                                            ? 'border-accent/50 bg-accent/[0.05]'
                                            : 'border-line bg-white/[0.02] hover:border-line-strong'
                                    )}
                                >
                                    <Moon className={cn('w-6 h-6 mx-auto mb-3', theme === 'dark' ? 'text-accent' : 'text-ink-500')} />
                                    <div className="text-[14px] font-semibold text-ink-100">Dark mode</div>
                                    <div className="text-[11px] text-ink-500 mt-1">Optimised for SOC environments</div>
                                    {theme === 'dark' && (
                                        <div className="mt-3 inline-block px-2.5 py-1 rounded-md bg-accent/15 border border-accent/30 text-accent text-[10px] font-mono font-bold uppercase tracking-wider">
                                            Active
                                        </div>
                                    )}
                                </button>
                                <button
                                    onClick={() => theme !== 'light' && toggleTheme()}
                                    className={cn(
                                        'p-5 rounded-xl border text-center transition-all',
                                        theme === 'light'
                                            ? 'border-accent/50 bg-accent/[0.05]'
                                            : 'border-line bg-white/[0.02] hover:border-line-strong'
                                    )}
                                >
                                    <Moon className={cn('w-6 h-6 mx-auto mb-3 rotate-180', theme === 'light' ? 'text-amber-300' : 'text-ink-500')} />
                                    <div className="text-[14px] font-semibold text-ink-100">Light mode</div>
                                    <div className="text-[11px] text-ink-500 mt-1">High-visibility classic theme</div>
                                    {theme === 'light' && (
                                        <div className="mt-3 inline-block px-2.5 py-1 rounded-md bg-accent/15 border border-accent/30 text-accent text-[10px] font-mono font-bold uppercase tracking-wider">
                                            Active
                                        </div>
                                    )}
                                </button>
                            </div>
                        </div>
                    )}

                    {activeTab === 'danger' && (
                        <div className="space-y-4">
                            <div className="rounded-xl border border-red-400/25 bg-red-400/[0.04] p-5">
                                <h3 className="text-[15px] font-semibold text-red-300 mb-1">Danger zone</h3>
                                <p className="text-[12px] text-ink-500 mb-5">Irreversible account operations. Proceed with caution.</p>

                                <div className="space-y-3">
                                    <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5 rounded-lg bg-void/50 border border-line-subtle">
                                        <div>
                                            <div className="text-[13px] font-semibold text-ink-100">Delete account</div>
                                            <div className="text-[11px] text-ink-500 mt-0.5">Permanently remove your account and all associated data.</div>
                                        </div>
                                        <button
                                            disabled
                                            title="Account deletion is not available in this deployment. Contact your administrator."
                                            className="px-4 py-2 rounded-lg border border-red-400/40 text-red-300 text-[12px] font-semibold opacity-50 cursor-not-allowed"
                                        >
                                            Unavailable
                                        </button>
                                    </div>

                                    <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5 rounded-lg bg-void/50 border border-line-subtle">
                                        <div>
                                            <div className="text-[13px] font-semibold text-ink-100">Export data</div>
                                            <div className="text-[11px] text-ink-500 mt-0.5">Download scan history, incidents, and preferences.</div>
                                        </div>
                                        <button
                                            disabled
                                            title="Data export is not available in this deployment. Contact your administrator."
                                            className="px-4 py-2 rounded-lg border border-amber-400/40 text-amber-300 text-[12px] font-semibold opacity-50 cursor-not-allowed"
                                        >
                                            Unavailable
                                        </button>
                                    </div>

                                    <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5 rounded-lg bg-void/50 border border-line-subtle">
                                        <div>
                                            <div className="text-[13px] font-semibold text-ink-100">Sign out</div>
                                            <div className="text-[11px] text-ink-500 mt-0.5">End this session on this device.</div>
                                        </div>
                                        <button
                                            onClick={handleLogout}
                                            className="px-4 py-2 rounded-lg border border-line text-ink-200 text-[12px] font-semibold hover:bg-white/[0.06] hover:text-white transition-all"
                                        >
                                            Sign out
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}
