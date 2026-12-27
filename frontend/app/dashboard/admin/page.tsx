"use client"
import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { useAuth } from '@/contexts/AuthContext'
import { getAllUsers, updateUserRole, updateUserStatus, UserProfile } from '@/lib/firebase'

export const dynamic = 'force-dynamic'

export default function AdminPage() {
    const { theme } = useTheme()
    const t = themes[theme]
    const router = useRouter()
    const { isAdmin, profile: currentUser, loading: authLoading } = useAuth()

    const [users, setUsers] = useState<UserProfile[]>([])
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState<string | null>(null)
    const [activeTab, setActiveTab] = useState<'users' | 'system' | 'config'>('users')
    const [searchQuery, setSearchQuery] = useState('')
    const [notification, setNotification] = useState<{ type: 'success' | 'error', message: string } | null>(null)

    const loadUsers = async () => {
        setLoading(true)
        const allUsers = await getAllUsers()
        setUsers(allUsers)
        setLoading(false)
    }

    useEffect(() => {
        if (!authLoading && isAdmin) {
            loadUsers()
        } else if (!authLoading && !isAdmin) {
            setLoading(false)
        }
    }, [authLoading, isAdmin])

    const handleRoleChange = async (uid: string, newRole: 'admin' | 'user') => {
        if (uid === currentUser?.uid) {
            showNotification('error', "You cannot change your own role")
            return
        }

        setSaving(uid)
        const success = await updateUserRole(uid, newRole)
        setSaving(null)

        if (success) {
            setUsers(prev => prev.map(u => u.uid === uid ? { ...u, role: newRole } : u))
            showNotification('success', `Role updated to ${newRole}`)
        } else {
            showNotification('error', 'Failed to update role')
        }
    }

    const handleStatusChange = async (uid: string, newStatus: 'active' | 'inactive') => {
        if (uid === currentUser?.uid) {
            showNotification('error', "You cannot deactivate yourself")
            return
        }

        setSaving(uid)
        const success = await updateUserStatus(uid, newStatus)
        setSaving(null)

        if (success) {
            setUsers(prev => prev.map(u => u.uid === uid ? { ...u, status: newStatus } : u))
            showNotification('success', `User ${newStatus === 'active' ? 'activated' : 'deactivated'}`)
        } else {
            showNotification('error', 'Failed to update status')
        }
    }

    const showNotification = (type: 'success' | 'error', message: string) => {
        setNotification({ type, message })
        setTimeout(() => setNotification(null), 3000)
    }

    const filteredUsers = users.filter(u =>
        u.displayName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.email.toLowerCase().includes(searchQuery.toLowerCase())
    )

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '20px',
        border: `1px solid ${t.border}`,
        padding: '24px'
    }

    if (authLoading || loading) {
        return (
            <div style={{
                height: '100%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
            }}>
                <div style={{
                    width: '48px',
                    height: '48px',
                    border: `3px solid ${t.border}`,
                    borderTopColor: t.primary,
                    borderRadius: '50%',
                    animation: 'spin 1s linear infinite'
                }} />
            </div>
        )
    }

    if (!isAdmin) {
        return (
            <div style={{
                height: '100%',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                textAlign: 'center',
                maxWidth: '450px',
                margin: '0 auto'
            }}>
                <div style={{
                    width: '100px',
                    height: '100px',
                    borderRadius: '24px',
                    background: `${t.danger}15`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '48px',
                    marginBottom: '24px'
                }}>
                    🔒
                </div>
                <h2 style={{
                    color: t.textPrimary,
                    fontSize: '28px',
                    fontWeight: 800,
                    marginBottom: '12px'
                }}>
                    Access Denied
                </h2>
                <p style={{
                    color: t.textMuted,
                    marginBottom: '24px',
                    fontSize: '16px',
                    lineHeight: 1.6
                }}>
                    You don&apos;t have administrator privileges to access this panel.
                </p>
                <div style={{
                    padding: '20px',
                    background: `${t.secondary}10`,
                    border: `1px solid ${t.secondary}20`,
                    borderRadius: '16px',
                    marginBottom: '24px',
                    width: '100%'
                }}>
                    <h4 style={{ color: t.textPrimary, fontSize: '14px', marginBottom: '8px' }}>
                        ℹ️ How to get admin access:
                    </h4>
                    <p style={{ color: t.textSecondary, fontSize: '13px', margin: 0, lineHeight: 1.8 }}>
                        Admin roles can only be assigned by existing administrators from the Admin Panel,
                        or directly in Firebase Firestore by setting <code style={{
                            background: t.bgInput,
                            padding: '2px 6px',
                            borderRadius: '4px',
                            color: t.primary
                        }}>role: &quot;admin&quot;</code> in your user document.
                    </p>
                </div>
                <button
                    onClick={() => router.push('/')}
                    style={{
                        padding: '14px 28px',
                        borderRadius: '12px',
                        border: `1px solid ${t.border}`,
                        background: t.bgInput,
                        color: t.textPrimary,
                        fontSize: '15px',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '10px'
                    }}
                >
                    ← Back to Dashboard
                </button>
            </div>
        )
    }

    const systemStats = [
        { label: 'Total Users', value: users.length, icon: '👥', color: t.primary },
        { label: 'Admins', value: users.filter(u => u.role === 'admin').length, icon: '👑', color: t.secondary },
        { label: 'Active', value: users.filter(u => u.status === 'active').length, icon: '✅', color: t.success },
        { label: 'Inactive', value: users.filter(u => u.status === 'inactive').length, icon: '⏸️', color: t.warning }
    ]

    return (
        <div style={{ minHeight: '100%' }}>
            {/* Notification */}
            {notification && (
                <div style={{
                    position: 'fixed',
                    top: '24px',
                    right: '24px',
                    padding: '16px 24px',
                    borderRadius: '14px',
                    background: notification.type === 'success' ? `${t.success}15` : `${t.danger}15`,
                    border: `1px solid ${notification.type === 'success' ? t.success : t.danger}40`,
                    color: notification.type === 'success' ? t.success : t.danger,
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    zIndex: 1000,
                    animation: 'slideIn 0.3s ease'
                }}>
                    {notification.type === 'success' ? '✓' : '✕'} {notification.message}
                </div>
            )}

            {/* Header */}
            <div style={{ marginBottom: '32px' }}>
                <h1 style={{
                    fontSize: '32px',
                    fontWeight: 800,
                    margin: 0,
                    backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.secondary})`,
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    backgroundClip: 'text',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px'
                }}>
                    👑 Admin Panel
                </h1>
                <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                    Manage Firebase users, roles, and system configuration
                </p>
            </div>

            {/* Stats Cards */}
            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(4, 1fr)',
                gap: '16px',
                marginBottom: '28px'
            }}>
                {systemStats.map((stat, i) => (
                    <div key={i} style={{
                        ...cardStyle,
                        padding: '20px',
                        borderLeft: `4px solid ${stat.color}`,
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center'
                    }}>
                        <div>
                            <div style={{ fontSize: '28px', fontWeight: 800, color: t.textPrimary }}>{stat.value}</div>
                            <div style={{ fontSize: '13px', color: t.textMuted }}>{stat.label}</div>
                        </div>
                        <div style={{ fontSize: '32px' }}>{stat.icon}</div>
                    </div>
                ))}
            </div>

            {/* Tabs */}
            <div style={{
                display: 'flex',
                gap: '8px',
                marginBottom: '24px',
                background: t.bgInput,
                padding: '6px',
                borderRadius: '14px',
                width: 'fit-content'
            }}>
                {[
                    { id: 'users' as const, label: '👥 User Management' },
                    { id: 'system' as const, label: '⚙️ System Info' },
                    { id: 'config' as const, label: '🔧 Configuration' }
                ].map((tab) => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        style={{
                            padding: '12px 20px',
                            borderRadius: '10px',
                            border: 'none',
                            background: activeTab === tab.id
                                ? `linear-gradient(135deg, ${t.secondary}20, ${t.accent}10)`
                                : 'transparent',
                            color: activeTab === tab.id ? t.secondary : t.textMuted,
                            fontSize: '14px',
                            fontWeight: 600,
                            cursor: 'pointer'
                        }}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Users Tab */}
            {activeTab === 'users' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                    {/* Search & Refresh */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '10px',
                            padding: '12px 18px',
                            background: t.bgInput,
                            borderRadius: '12px',
                            border: `1px solid ${t.border}`,
                            width: '350px'
                        }}>
                            <span style={{ color: t.textMuted }}>🔍</span>
                            <input
                                type="text"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                placeholder="Search users by name or email..."
                                style={{
                                    flex: 1,
                                    background: 'transparent',
                                    border: 'none',
                                    color: t.textPrimary,
                                    fontSize: '14px',
                                    outline: 'none'
                                }}
                            />
                        </div>
                        <button
                            onClick={loadUsers}
                            style={{
                                padding: '12px 20px',
                                borderRadius: '12px',
                                border: `1px solid ${t.border}`,
                                background: t.bgInput,
                                color: t.textPrimary,
                                fontSize: '14px',
                                fontWeight: 600,
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px'
                            }}
                        >
                            🔄 Refresh
                        </button>
                    </div>

                    {/* Users Table */}
                    <div style={cardStyle}>
                        <div style={{
                            display: 'grid',
                            gridTemplateColumns: '1.5fr 2fr 100px 100px 130px 140px',
                            gap: '16px',
                            padding: '14px 20px',
                            background: t.bgInput,
                            borderRadius: '12px',
                            marginBottom: '12px',
                            fontSize: '11px',
                            fontWeight: 700,
                            color: t.textMuted,
                            textTransform: 'uppercase',
                            letterSpacing: '0.5px'
                        }}>
                            <span>Name</span>
                            <span>Email</span>
                            <span>Role</span>
                            <span>Status</span>
                            <span>Last Login</span>
                            <span>Actions</span>
                        </div>

                        {filteredUsers.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '40px', color: t.textMuted }}>
                                <div style={{ fontSize: '40px', marginBottom: '12px' }}>👥</div>
                                No users found
                            </div>
                        ) : (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                {filteredUsers.map((user) => (
                                    <div
                                        key={user.uid}
                                        style={{
                                            display: 'grid',
                                            gridTemplateColumns: '1.5fr 2fr 100px 100px 130px 140px',
                                            gap: '16px',
                                            padding: '16px 20px',
                                            background: t.bgInput,
                                            borderRadius: '14px',
                                            alignItems: 'center',
                                            border: user.uid === currentUser?.uid
                                                ? `2px solid ${t.secondary}40`
                                                : `1px solid ${t.border}`,
                                            opacity: saving === user.uid ? 0.6 : 1
                                        }}
                                    >
                                        {/* Name */}
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                            <div style={{
                                                width: '40px',
                                                height: '40px',
                                                borderRadius: '12px',
                                                background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center',
                                                color: 'white',
                                                fontWeight: 700,
                                                fontSize: '16px'
                                            }}>
                                                {user.displayName?.charAt(0).toUpperCase() || 'U'}
                                            </div>
                                            <div>
                                                <div style={{ color: t.textPrimary, fontWeight: 600, fontSize: '14px' }}>
                                                    {user.displayName}
                                                    {user.uid === currentUser?.uid && (
                                                        <span style={{
                                                            marginLeft: '8px',
                                                            fontSize: '11px',
                                                            color: t.secondary,
                                                            background: `${t.secondary}15`,
                                                            padding: '2px 8px',
                                                            borderRadius: '4px'
                                                        }}>You</span>
                                                    )}
                                                </div>
                                                <div style={{ fontSize: '11px', color: t.textMuted }}>
                                                    {user.emailVerified ? '✓ Verified' : '⏳ Pending'}
                                                </div>
                                            </div>
                                        </div>

                                        {/* Email */}
                                        <span style={{ color: t.textSecondary, fontSize: '13px' }}>{user.email}</span>

                                        {/* Role */}
                                        <span style={{
                                            padding: '5px 10px',
                                            borderRadius: '8px',
                                            background: user.role === 'admin' ? `${t.secondary}15` : `${t.primary}15`,
                                            color: user.role === 'admin' ? t.secondary : t.primary,
                                            fontSize: '12px',
                                            fontWeight: 700,
                                            textTransform: 'uppercase',
                                            textAlign: 'center'
                                        }}>
                                            {user.role === 'admin' ? '👑' : '👤'} {user.role}
                                        </span>

                                        {/* Status */}
                                        <span style={{
                                            display: 'flex',
                                            alignItems: 'center',
                                            gap: '6px',
                                            color: user.status === 'active' ? t.success : t.textMuted,
                                            fontSize: '12px'
                                        }}>
                                            <span style={{
                                                width: '8px',
                                                height: '8px',
                                                borderRadius: '50%',
                                                background: user.status === 'active' ? t.success : t.textMuted
                                            }} />
                                            {user.status}
                                        </span>

                                        {/* Last Login */}
                                        <span style={{ color: t.textMuted, fontSize: '12px' }}>
                                            {user.lastLogin
                                                ? new Date(user.lastLogin).toLocaleDateString()
                                                : 'Never'}
                                        </span>

                                        {/* Actions */}
                                        <div style={{ display: 'flex', gap: '8px' }}>
                                            <button
                                                onClick={() => handleRoleChange(
                                                    user.uid,
                                                    user.role === 'admin' ? 'user' : 'admin'
                                                )}
                                                disabled={user.uid === currentUser?.uid || saving === user.uid}
                                                style={{
                                                    padding: '6px 12px',
                                                    borderRadius: '8px',
                                                    border: `1px solid ${user.role === 'admin' ? t.warning : t.secondary}50`,
                                                    background: user.role === 'admin' ? `${t.warning}10` : `${t.secondary}10`,
                                                    color: user.role === 'admin' ? t.warning : t.secondary,
                                                    fontSize: '11px',
                                                    fontWeight: 600,
                                                    cursor: user.uid === currentUser?.uid ? 'not-allowed' : 'pointer',
                                                    opacity: user.uid === currentUser?.uid ? 0.5 : 1
                                                }}
                                            >
                                                {user.role === 'admin' ? '↓ Demote' : '↑ Promote'}
                                            </button>
                                            <button
                                                onClick={() => handleStatusChange(
                                                    user.uid,
                                                    user.status === 'active' ? 'inactive' : 'active'
                                                )}
                                                disabled={user.uid === currentUser?.uid || saving === user.uid}
                                                style={{
                                                    padding: '6px 12px',
                                                    borderRadius: '8px',
                                                    border: `1px solid ${t.border}`,
                                                    background: t.bgInput,
                                                    color: user.status === 'active' ? t.danger : t.success,
                                                    fontSize: '11px',
                                                    fontWeight: 600,
                                                    cursor: user.uid === currentUser?.uid ? 'not-allowed' : 'pointer',
                                                    opacity: user.uid === currentUser?.uid ? 0.5 : 1
                                                }}
                                            >
                                                {user.status === 'active' ? '⏸ Disable' : '✓ Enable'}
                                            </button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* System Tab */}
            {activeTab === 'system' && (
                <div style={cardStyle}>
                    <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                        🔥 Firebase Status
                    </h3>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
                        {[
                            { label: 'Project ID', value: 'threatforgeai-448d7', icon: '📦' },
                            { label: 'Auth Provider', value: 'Email/Password', icon: '🔐' },
                            { label: 'Database', value: 'Cloud Firestore', icon: '💾' },
                            { label: 'Status', value: 'Connected', icon: '✅' }
                        ].map((item, i) => (
                            <div key={i} style={{
                                padding: '20px',
                                background: t.bgInput,
                                borderRadius: '14px',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '16px'
                            }}>
                                <div style={{ fontSize: '28px' }}>{item.icon}</div>
                                <div>
                                    <div style={{ color: t.textMuted, fontSize: '12px', marginBottom: '4px' }}>{item.label}</div>
                                    <div style={{ color: t.textPrimary, fontWeight: 600 }}>{item.value}</div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Config Tab */}
            {activeTab === 'config' && (
                <div style={cardStyle}>
                    <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                        System Configuration
                    </h3>
                    <div style={{
                        padding: '20px',
                        background: `${t.warning}10`,
                        border: `1px solid ${t.warning}30`,
                        borderRadius: '14px'
                    }}>
                        <p style={{ color: t.textSecondary, margin: 0, fontSize: '14px' }}>
                            ℹ️ System configuration is managed through Firebase Console.
                            Visit <a href="https://console.firebase.google.com" target="_blank" style={{ color: t.primary }}>
                                console.firebase.google.com
                            </a> to manage Firestore rules, authentication settings, and more.
                        </p>
                    </div>
                </div>
            )}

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
