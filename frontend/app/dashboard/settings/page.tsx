"use client"
import React, { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { useAuth } from '@/contexts/AuthContext'
import { auth, EmailAuthProvider, reauthenticateWithCredential } from '@/lib/firebase'
import { useToast } from '@/contexts/ToastContext'
import { apiGet, apiPost, apiPut } from '@/lib/api'
import { ProfileTab } from '@/components/settings/ProfileTab'
import { SecurityTab } from '@/components/settings/SecurityTab'
import { NotificationsTab } from '@/components/settings/NotificationsTab'

type SettingsTab = 'profile' | 'security' | 'notifications' | 'appearance' | 'danger'

export const dynamic = 'force-dynamic'

export default function SettingsPage() {
    const { theme, toggleTheme } = useTheme()
    const t = themes[theme]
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

    const tabs = [
        { id: 'profile' as SettingsTab, label: 'Profile', icon: '👤' },
        { id: 'security' as SettingsTab, label: 'Security', icon: '🔐' },
        { id: 'notifications' as SettingsTab, label: 'Notifications', icon: '🔔' },
        { id: 'appearance' as SettingsTab, label: 'Appearance', icon: '🎨' },
        { id: 'danger' as SettingsTab, label: 'Danger Zone', icon: '⚠️' }
    ]

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '20px',
        border: `1px solid ${t.border}`,
        padding: '24px'
    }

    const inputStyle = {
        width: '100%',
        padding: '14px 16px',
        background: t.bgInput,
        border: `1px solid ${t.border}`,
        borderRadius: '10px',
        color: t.textPrimary,
        fontSize: '14px',
        outline: 'none',
        transition: 'border 0.2s'
    }

    const toggleStyle = (enabled: boolean) => ({
        width: '52px',
        height: '28px',
        borderRadius: '14px',
        background: enabled ? t.success : t.bgInput,
        border: `1px solid ${enabled ? t.success : t.border}`,
        position: 'relative' as const,
        cursor: 'pointer',
        transition: 'all 0.3s'
    })

    const toggleKnobStyle = (enabled: boolean) => ({
        width: '22px',
        height: '22px',
        borderRadius: '50%',
        background: 'white',
        position: 'absolute' as const,
        top: '2px',
        left: enabled ? '26px' : '2px',
        transition: 'left 0.3s',
        boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
    })

    if (loading) {
        return (
            <div style={{
                height: '100%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
            }}>
                <div style={{
                    width: '40px',
                    height: '40px',
                    border: `3px solid ${t.border}`,
                    borderTopColor: t.primary,
                    borderRadius: '50%',
                    animation: 'spin 1s linear infinite'
                }} />
            </div>
        )
    }

    return (
        <div style={{ minHeight: '100%' }}>
            {/* Header */}
            <div style={{ marginBottom: '32px' }}>
                <h1 style={{
                    fontSize: '32px',
                    fontWeight: 800,
                    margin: 0,
                    backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary})`,
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    backgroundClip: 'text'
                }}>
                    ⚙️ Settings
                </h1>
                <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                    Manage your account preferences and security settings
                </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '240px 1fr', gap: '24px' }}>
                {/* Tabs Sidebar */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {tabs.map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '12px',
                                padding: '14px 18px',
                                borderRadius: '12px',
                                border: activeTab === tab.id ? `1px solid ${t.primary}30` : `1px solid transparent`,
                                background: activeTab === tab.id
                                    ? `linear-gradient(135deg, ${t.primary}15, ${t.secondary}10)`
                                    : 'transparent',
                                color: activeTab === tab.id ? t.primary : t.textSecondary,
                                fontSize: '14px',
                                fontWeight: activeTab === tab.id ? 600 : 500,
                                cursor: 'pointer',
                                textAlign: 'left',
                                transition: 'all 0.2s'
                            }}
                        >
                            <span style={{ fontSize: '18px' }}>{tab.icon}</span>
                            {tab.label}
                        </button>
                    ))}
                </div>

                {/* Content */}
                <div>
                    {/* Profile Tab */}
                    {activeTab === 'profile' && (
                        <ProfileTab
                            profileData={profileData}
                            setProfileData={setProfileData}
                            isAdmin={isAdmin}
                            saving={saving}
                            onSave={handleSaveProfile}
                            theme={t}
                            cardStyle={cardStyle}
                            inputStyle={inputStyle}
                        />
                    )}

                    {/* Security Tab */}
                    {activeTab === 'security' && (
                        <SecurityTab
                            security={security}
                            setSecurity={setSecurity}
                            passwordFields={passwordFields}
                            setPasswordFields={setPasswordFields}
                            saving={saving}
                            onSaveSecurity={handleSaveSecurity}
                            onChangePassword={handleChangePassword}
                            theme={t}
                            cardStyle={cardStyle}
                            inputStyle={inputStyle}
                            toggleStyle={toggleStyle}
                            toggleKnobStyle={toggleKnobStyle}
                        />
                    )}

                    {/* Notifications Tab */}
                    {activeTab === 'notifications' && (
                        <NotificationsTab
                            notifications={notifications}
                            setNotifications={setNotifications}
                            saving={saving}
                            onSave={handleSaveNotifications}
                            theme={t}
                            cardStyle={cardStyle}
                            toggleStyle={toggleStyle}
                            toggleKnobStyle={toggleKnobStyle}
                        />
                    )}

                    {/* Appearance Tab */}
                    {activeTab === 'appearance' && (
                        <div style={cardStyle}>
                            <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                                Appearance
                            </h3>

                            <div style={{ marginBottom: '32px' }}>
                                <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '16px' }}>
                                    Theme
                                </div>
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
                                    <button
                                        onClick={() => theme !== 'dark' && toggleTheme()}
                                        style={{
                                            padding: '24px',
                                            borderRadius: '16px',
                                            border: theme === 'dark' ? `2px solid ${t.primary}` : `1px solid ${t.border}`,
                                            background: '#0a0e17',
                                            cursor: 'pointer',
                                            textAlign: 'center',
                                            transition: 'all 0.2s'
                                        }}
                                    >
                                        <div style={{ fontSize: '32px', marginBottom: '8px' }}>🌙</div>
                                        <div style={{ color: 'white', fontWeight: 600 }}>Dark Mode</div>
                                        <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '12px', marginTop: '4px' }}>
                                            Optimized for low-light SOC environments
                                        </div>
                                        {theme === 'dark' && (
                                            <div style={{
                                                marginTop: '12px',
                                                padding: '6px 12px',
                                                borderRadius: '8px',
                                                background: `${t.primary}30`,
                                                color: t.primary,
                                                fontSize: '12px',
                                                fontWeight: 600
                                            }}>
                                                ✓ Active
                                            </div>
                                        )}
                                    </button>
                                    <button
                                        onClick={() => theme !== 'light' && toggleTheme()}
                                        style={{
                                            padding: '24px',
                                            borderRadius: '16px',
                                            border: theme === 'light' ? `2px solid ${t.primary}` : `1px solid ${t.border}`,
                                            background: '#ffffff',
                                            cursor: 'pointer',
                                            textAlign: 'center',
                                            transition: 'all 0.2s'
                                        }}
                                    >
                                        <div style={{ fontSize: '32px', marginBottom: '8px' }}>☀️</div>
                                        <div style={{ color: '#1a1a2e', fontWeight: 600 }}>Light Mode</div>
                                        <div style={{ color: '#666', fontSize: '12px', marginTop: '4px' }}>
                                            Classic high-visibility theme
                                        </div>
                                        {theme === 'light' && (
                                            <div style={{
                                                marginTop: '12px',
                                                padding: '6px 12px',
                                                borderRadius: '8px',
                                                background: `${t.primary}30`,
                                                color: t.primary,
                                                fontSize: '12px',
                                                fontWeight: 600
                                            }}>
                                                ✓ Active
                                            </div>
                                        )}
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Danger Zone Tab */}
                    {activeTab === 'danger' && (
                        <div style={{
                            ...cardStyle,
                            background: `${t.danger}05`,
                            border: `1px solid ${t.danger}30`
                        }}>
                            <h3 style={{ color: t.danger, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                                ⚠️ Danger Zone
                            </h3>

                            <div style={{
                                padding: '20px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                border: `1px solid ${t.danger}20`,
                                marginBottom: '16px'
                            }}>
                                <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '8px' }}>
                                    Delete Account
                                </div>
                                <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '16px' }}>
                                    Permanently delete your account and all associated data. This action cannot be undone.
                                </div>
                                <button
                                    disabled
                                    title="Account deletion is not available in this deployment. Contact your administrator."
                                    style={{
                                        padding: '12px 20px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.danger}`,
                                        background: 'transparent',
                                        color: t.danger,
                                        fontSize: '14px',
                                        fontWeight: 600,
                                        cursor: 'not-allowed',
                                        opacity: 0.5
                                    }}
                                >
                                    Delete Account (Unavailable)
                                </button>
                            </div>

                            <div style={{
                                padding: '20px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                border: `1px solid ${t.warning}20`,
                                marginBottom: '16px'
                            }}>
                                <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '8px' }}>
                                    Export Data
                                </div>
                                <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '16px' }}>
                                    Download all your data including scan history and settings.
                                </div>
                                <button
                                    disabled
                                    title="Data export is not available in this deployment. Contact your administrator."
                                    style={{
                                        padding: '12px 20px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.warning}`,
                                        background: 'transparent',
                                        color: t.warning,
                                        fontSize: '14px',
                                        fontWeight: 600,
                                        cursor: 'not-allowed',
                                        opacity: 0.5
                                    }}
                                >
                                    Export Data (Unavailable)
                                </button>
                            </div>

                            <div style={{
                                padding: '20px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                border: `1px solid ${t.border}`
                            }}>
                                <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '8px' }}>
                                    Logout
                                </div>
                                <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '16px' }}>
                                    Sign out from your account safely.
                                </div>
                                <button
                                    onClick={handleLogout}
                                    style={{
                                        padding: '12px 20px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.border}`,
                                        background: 'transparent',
                                        color: t.textPrimary,
                                        fontSize: '14px',
                                        fontWeight: 600,
                                        cursor: 'pointer'
                                    }}
                                >
                                    ⏻ Sign Out
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            <style jsx global>{`
                @keyframes spin {
                    to { transform: rotate(360deg); }
                }
                @keyframes slideIn {
                    from { transform: translateX(100%); opacity: 0; }
                    to { transform: translateX(0); opacity: 1; }
                }
            `}</style>
        </div>
    )
}
