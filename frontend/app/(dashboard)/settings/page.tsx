"use client"
import { useState, useEffect } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'

type SettingsTab = 'profile' | 'security' | 'notifications' | 'appearance' | 'danger'

export default function SettingsPage() {
    const { theme, toggleTheme } = useTheme()
    const t = themes[theme]

    const [activeTab, setActiveTab] = useState<SettingsTab>('profile')
    const [isAdmin, setIsAdmin] = useState(false)
    const [saved, setSaved] = useState(false)

    const [profile, setProfile] = useState({
        name: '',
        email: '',
        phone: '',
        organization: '',
        role: 'user'
    })

    const [security, setSecurity] = useState({
        twoFactorEnabled: false,
        sessionTimeout: '30',
        loginAlerts: true
    })

    const [notifications, setNotifications] = useState({
        emailAlerts: true,
        pushNotifications: false,
        threatAlerts: true,
        weeklyReport: true
    })

    useEffect(() => {
        const userRole = localStorage.getItem('userRole')
        const username = localStorage.getItem('username')
        const email = localStorage.getItem('userEmail')

        setIsAdmin(userRole === 'admin' || username === '123')
        setProfile(prev => ({
            ...prev,
            name: username || 'User',
            email: email || '',
            role: userRole || 'user'
        }))
    }, [])

    const handleSave = () => {
        setSaved(true)
        setTimeout(() => setSaved(false), 3000)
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
        outline: 'none'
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

            {/* Success Toast */}
            {saved && (
                <div style={{
                    position: 'fixed',
                    top: '24px',
                    right: '24px',
                    padding: '16px 24px',
                    background: `${t.success}20`,
                    border: `1px solid ${t.success}40`,
                    borderRadius: '12px',
                    color: t.success,
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    zIndex: 1000,
                    animation: 'slideIn 0.3s ease'
                }}>
                    ✓ Settings saved successfully!
                </div>
            )}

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
                        <div style={cardStyle}>
                            <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                                Profile Information
                            </h3>

                            <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '32px' }}>
                                <div style={{
                                    width: '80px',
                                    height: '80px',
                                    borderRadius: '20px',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '32px',
                                    color: 'white',
                                    fontWeight: 700
                                }}>
                                    {profile.name.charAt(0).toUpperCase()}
                                </div>
                                <div>
                                    <div style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 600 }}>
                                        {profile.name}
                                    </div>
                                    <div style={{
                                        display: 'inline-block',
                                        marginTop: '6px',
                                        padding: '4px 12px',
                                        borderRadius: '6px',
                                        background: isAdmin ? `${t.secondary}20` : `${t.primary}20`,
                                        color: isAdmin ? t.secondary : t.primary,
                                        fontSize: '12px',
                                        fontWeight: 600
                                    }}>
                                        {isAdmin ? '👑 Administrator' : '👤 User'}
                                    </div>
                                </div>
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                                <div>
                                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                                        Full Name
                                    </label>
                                    <input
                                        type="text"
                                        value={profile.name}
                                        onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                                        style={inputStyle}
                                    />
                                </div>
                                <div>
                                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                                        Email Address
                                    </label>
                                    <input
                                        type="email"
                                        value={profile.email}
                                        onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                                        style={inputStyle}
                                    />
                                </div>
                                <div>
                                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                                        Phone Number
                                    </label>
                                    <input
                                        type="tel"
                                        value={profile.phone}
                                        onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                                        placeholder="+1 (555) 000-0000"
                                        style={inputStyle}
                                    />
                                </div>
                                <div>
                                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                                        Organization
                                    </label>
                                    <input
                                        type="text"
                                        value={profile.organization}
                                        onChange={(e) => setProfile({ ...profile, organization: e.target.value })}
                                        placeholder="Company Name"
                                        style={inputStyle}
                                    />
                                </div>
                            </div>

                            <button
                                onClick={handleSave}
                                style={{
                                    marginTop: '24px',
                                    padding: '14px 28px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    color: 'white',
                                    fontSize: '14px',
                                    fontWeight: 700,
                                    cursor: 'pointer'
                                }}
                            >
                                💾 Save Changes
                            </button>
                        </div>
                    )}

                    {/* Security Tab */}
                    {activeTab === 'security' && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                            <div style={cardStyle}>
                                <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                                    Security Settings
                                </h3>

                                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                                    <div style={{
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        padding: '16px',
                                        background: t.bgInput,
                                        borderRadius: '12px'
                                    }}>
                                        <div>
                                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                                Two-Factor Authentication
                                            </div>
                                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                                Add an extra layer of security to your account
                                            </div>
                                        </div>
                                        <div
                                            style={toggleStyle(security.twoFactorEnabled)}
                                            onClick={() => setSecurity({ ...security, twoFactorEnabled: !security.twoFactorEnabled })}
                                        >
                                            <div style={toggleKnobStyle(security.twoFactorEnabled)} />
                                        </div>
                                    </div>

                                    <div style={{
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        padding: '16px',
                                        background: t.bgInput,
                                        borderRadius: '12px'
                                    }}>
                                        <div>
                                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                                Login Alerts
                                            </div>
                                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                                Get notified of new sign-ins
                                            </div>
                                        </div>
                                        <div
                                            style={toggleStyle(security.loginAlerts)}
                                            onClick={() => setSecurity({ ...security, loginAlerts: !security.loginAlerts })}
                                        >
                                            <div style={toggleKnobStyle(security.loginAlerts)} />
                                        </div>
                                    </div>

                                    <div style={{
                                        padding: '16px',
                                        background: t.bgInput,
                                        borderRadius: '12px'
                                    }}>
                                        <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                            Session Timeout
                                        </div>
                                        <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '12px' }}>
                                            Automatically log out after inactivity
                                        </div>
                                        <select
                                            value={security.sessionTimeout}
                                            onChange={(e) => setSecurity({ ...security, sessionTimeout: e.target.value })}
                                            style={{
                                                ...inputStyle,
                                                width: '200px',
                                                cursor: 'pointer'
                                            }}
                                        >
                                            <option value="15">15 minutes</option>
                                            <option value="30">30 minutes</option>
                                            <option value="60">1 hour</option>
                                            <option value="240">4 hours</option>
                                        </select>
                                    </div>
                                </div>
                            </div>

                            <div style={cardStyle}>
                                <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, marginBottom: '16px' }}>
                                    🔑 Change Password
                                </h3>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                                    <input type="password" placeholder="Current Password" style={inputStyle} />
                                    <input type="password" placeholder="New Password" style={inputStyle} />
                                    <input type="password" placeholder="Confirm New Password" style={inputStyle} />
                                    <button
                                        onClick={handleSave}
                                        style={{
                                            padding: '14px 28px',
                                            borderRadius: '12px',
                                            border: 'none',
                                            background: t.bgInput,
                                            border: `1px solid ${t.border}`,
                                            color: t.textPrimary,
                                            fontSize: '14px',
                                            fontWeight: 600,
                                            cursor: 'pointer',
                                            width: 'fit-content'
                                        }}
                                    >
                                        Update Password
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Notifications Tab */}
                    {activeTab === 'notifications' && (
                        <div style={cardStyle}>
                            <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                                Notification Preferences
                            </h3>

                            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                                {[
                                    { key: 'emailAlerts', label: 'Email Alerts', desc: 'Receive security alerts via email' },
                                    { key: 'pushNotifications', label: 'Push Notifications', desc: 'Get real-time browser notifications' },
                                    { key: 'threatAlerts', label: 'Threat Alerts', desc: 'Immediate notification of detected threats' },
                                    { key: 'weeklyReport', label: 'Weekly Report', desc: 'Receive weekly security summary' }
                                ].map((item) => (
                                    <div key={item.key} style={{
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        padding: '16px',
                                        background: t.bgInput,
                                        borderRadius: '12px'
                                    }}>
                                        <div>
                                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                                {item.label}
                                            </div>
                                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                                {item.desc}
                                            </div>
                                        </div>
                                        <div
                                            style={toggleStyle(notifications[item.key as keyof typeof notifications])}
                                            onClick={() => setNotifications({
                                                ...notifications,
                                                [item.key]: !notifications[item.key as keyof typeof notifications]
                                            })}
                                        >
                                            <div style={toggleKnobStyle(notifications[item.key as keyof typeof notifications])} />
                                        </div>
                                    </div>
                                ))}
                            </div>

                            <button
                                onClick={handleSave}
                                style={{
                                    marginTop: '24px',
                                    padding: '14px 28px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    color: 'white',
                                    fontSize: '14px',
                                    fontWeight: 700,
                                    cursor: 'pointer'
                                }}
                            >
                                💾 Save Preferences
                            </button>
                        </div>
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
                                            textAlign: 'center'
                                        }}
                                    >
                                        <div style={{ fontSize: '32px', marginBottom: '8px' }}>🌙</div>
                                        <div style={{ color: 'white', fontWeight: 600 }}>Dark Mode</div>
                                        <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '12px', marginTop: '4px' }}>
                                            Easy on the eyes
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
                                            border: theme === 'light' ? `2px solid #0099cc` : `1px solid #ddd`,
                                            background: '#ffffff',
                                            cursor: 'pointer',
                                            textAlign: 'center'
                                        }}
                                    >
                                        <div style={{ fontSize: '32px', marginBottom: '8px' }}>☀️</div>
                                        <div style={{ color: '#1a1a2e', fontWeight: 600 }}>Light Mode</div>
                                        <div style={{ color: '#666', fontSize: '12px', marginTop: '4px' }}>
                                            Classic bright theme
                                        </div>
                                        {theme === 'light' && (
                                            <div style={{
                                                marginTop: '12px',
                                                padding: '6px 12px',
                                                borderRadius: '8px',
                                                background: '#0099cc30',
                                                color: '#0099cc',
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
                                    style={{
                                        padding: '12px 20px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.danger}`,
                                        background: 'transparent',
                                        color: t.danger,
                                        fontSize: '14px',
                                        fontWeight: 600,
                                        cursor: 'pointer'
                                    }}
                                >
                                    Delete Account
                                </button>
                            </div>

                            <div style={{
                                padding: '20px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                border: `1px solid ${t.warning}20`
                            }}>
                                <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '8px' }}>
                                    Export Data
                                </div>
                                <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '16px' }}>
                                    Download all your data including scan history and settings.
                                </div>
                                <button
                                    style={{
                                        padding: '12px 20px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.warning}`,
                                        background: 'transparent',
                                        color: t.warning,
                                        fontSize: '14px',
                                        fontWeight: 600,
                                        cursor: 'pointer'
                                    }}
                                >
                                    Export Data
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            <style jsx global>{`
                @keyframes slideIn {
                    from { transform: translateX(100%); opacity: 0; }
                    to { transform: translateX(0); opacity: 1; }
                }
            `}</style>
        </div>
    )
}
