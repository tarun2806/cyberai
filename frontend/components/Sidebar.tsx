"use client"
import Link from 'next/link'
import { useRouter, usePathname } from 'next/navigation'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { useAuth } from '@/contexts/AuthContext'
import { useState, useEffect } from 'react'

const navItems = [
    { href: '/', icon: '📊', label: 'Dashboard' },
    { href: '/phishing', icon: '🎣', label: 'Phishing Detection' },
    { href: '/malware', icon: '🦠', label: 'Malware Analysis' },
    { href: '/network', icon: '🌐', label: 'Network Monitor' },
    { href: '/ai-autopilot', icon: '🤖', label: 'AI Copilot' },
    { href: '/logs', icon: '📋', label: 'Logs & Activity' },
]

export default function Sidebar() {
    const router = useRouter()
    const pathname = usePathname()
    const { theme, toggleTheme } = useTheme()
    const { profile, isAdmin, logout } = useAuth()
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        setMounted(true)
    }, [])

    // We render the container consistently to prevent layout shifts ("jumping")
    // but we only render content that relies on client-state (theme, auth) after mount
    // to avoid hydration mismatches.

    // Default to dark theme styles for initial server render to match likely preference or avoid white flash
    const initialBg = 'linear-gradient(135deg, #0f1423 0%, #0a0e17 100%)'
    const currentBg = mounted && theme === 'light'
        ? 'linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)'
        : 'linear-gradient(180deg, rgba(15, 20, 35, 0.98) 0%, rgba(10, 14, 23, 0.99) 100%)'

    if (!mounted) {
        return (
            <aside style={{
                width: '280px',
                height: '100vh',
                borderRight: '1px solid rgba(255,255,255,0.1)',
                padding: '20px',
                position: 'relative',
                background: initialBg
            }}>
                {/* Render a skeleton or empty state that matches the dimensions */}
            </aside>
        )
    }

    const t = themes[theme]

    const handleLogout = async () => {
        await logout()
        router.push('/')
    }

    const username = profile?.displayName || 'User'

    return (
        <aside style={{
            width: '280px',
            height: '100vh',
            display: 'flex',
            flexDirection: 'column',
            background: currentBg,
            borderRight: `1px solid ${t.border}`,
            padding: '20px',
            position: 'relative',
            overflow: 'hidden',
            transition: 'background 0.3s ease'
        }}>
            {/* Background Glow - Only in dark mode */}
            {theme === 'dark' && (
                <div style={{
                    position: 'absolute',
                    top: '-50%',
                    left: '-50%',
                    width: '100%',
                    height: '100%',
                    background: 'radial-gradient(circle, rgba(0, 242, 255, 0.03) 0%, transparent 70%)',
                    pointerEvents: 'none'
                }} />
            )}

            {/* Logo */}
            <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '14px',
                padding: '8px 12px',
                marginBottom: '32px',
                position: 'relative'
            }}>
                <div style={{
                    minWidth: '44px',
                    width: '44px',
                    height: '44px',
                    borderRadius: '14px',
                    background: 'linear-gradient(135deg, #00f2ff 0%, #7000ff 50%, #ff0080 100%)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    boxShadow: theme === 'dark' ? '0 8px 24px rgba(0, 242, 255, 0.3)' : '0 4px 12px rgba(0, 0, 0, 0.15)',
                    fontSize: '20px'
                }}>
                    🛡️
                </div>
                <div>
                    <h1 style={{
                        fontSize: '20px',
                        fontWeight: 800,
                        margin: 0,
                        letterSpacing: '2px',
                        backgroundImage: theme === 'dark'
                            ? 'linear-gradient(90deg, #ffffff, #00f2ff)'
                            : 'linear-gradient(90deg, #1a1a2e, #0099cc)',
                        WebkitBackgroundClip: 'text',
                        WebkitTextFillColor: 'transparent',
                        backgroundClip: 'text',
                        width: 'fit-content',
                        display: 'block'
                    }}>
                        THREATFORGE
                    </h1>
                    <p style={{
                        fontSize: '10px',
                        color: t.textMuted,
                        margin: 0,
                        letterSpacing: '3px',
                        textTransform: 'uppercase'
                    }}>
                        AI Security
                    </p>
                </div>
            </div>

            {/* Theme Toggle */}
            <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '12px 16px',
                marginBottom: '20px',
                background: t.bgInput,
                borderRadius: '12px',
                border: `1px solid ${t.border}`
            }}>
                <span style={{ fontSize: '14px', color: t.textSecondary }}>
                    {theme === 'dark' ? '🌙 Dark' : '☀️ Light'}
                </span>
                <button
                    onClick={toggleTheme}
                    style={{
                        width: '48px',
                        height: '26px',
                        borderRadius: '13px',
                        background: theme === 'dark'
                            ? 'linear-gradient(135deg, #00f2ff, #7000ff)'
                            : 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                        border: 'none',
                        cursor: 'pointer',
                        position: 'relative',
                        transition: 'all 0.3s'
                    }}
                >
                    <div style={{
                        width: '20px',
                        height: '20px',
                        borderRadius: '50%',
                        background: 'white',
                        position: 'absolute',
                        top: '3px',
                        left: theme === 'dark' ? '25px' : '3px',
                        transition: 'left 0.3s',
                        boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
                    }} />
                </button>
            </div>

            {/* Navigation */}
            <nav style={{ flex: 1 }}>
                <div style={{ marginBottom: '24px' }}>
                    <p style={{
                        fontSize: '11px',
                        color: t.textMuted,
                        textTransform: 'uppercase',
                        letterSpacing: '2px',
                        padding: '0 12px',
                        marginBottom: '12px'
                    }}>
                        Main Menu
                    </p>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        {navItems.map((item) => {
                            const isActive = pathname === item.href
                            return (
                                <Link
                                    key={item.href}
                                    href={item.href}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '14px',
                                        padding: '14px 16px',
                                        borderRadius: '12px',
                                        textDecoration: 'none',
                                        transition: 'all 0.2s',
                                        background: isActive
                                            ? `linear-gradient(135deg, ${t.primary}15, ${t.secondary}10)`
                                            : 'transparent',
                                        border: isActive
                                            ? `1px solid ${t.primary}20`
                                            : '1px solid transparent',
                                        boxShadow: isActive && theme === 'dark'
                                            ? '0 4px 20px rgba(0, 242, 255, 0.15)'
                                            : 'none'
                                    }}
                                >
                                    <span style={{
                                        fontSize: '20px',
                                        filter: isActive ? 'none' : 'grayscale(0.3)',
                                        transition: 'filter 0.2s'
                                    }}>
                                        {item.icon}
                                    </span>
                                    <span style={{
                                        fontSize: '14px',
                                        fontWeight: isActive ? 600 : 500,
                                        color: isActive ? t.primary : t.textSecondary
                                    }}>
                                        {item.label}
                                    </span>
                                    {isActive && (
                                        <div style={{
                                            marginLeft: 'auto',
                                            width: '6px',
                                            height: '6px',
                                            borderRadius: '50%',
                                            background: t.primary,
                                            boxShadow: theme === 'dark' ? `0 0 10px ${t.primary}` : 'none'
                                        }} />
                                    )}
                                </Link>
                            )
                        })}
                    </div>
                </div>

                {/* Settings Section */}
                <div>
                    <p style={{
                        fontSize: '11px',
                        color: t.textMuted,
                        textTransform: 'uppercase',
                        letterSpacing: '2px',
                        padding: '0 12px',
                        marginBottom: '12px'
                    }}>
                        Settings
                    </p>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        <Link
                            href="/settings"
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '14px',
                                padding: '14px 16px',
                                borderRadius: '12px',
                                textDecoration: 'none',
                                transition: 'all 0.2s',
                                background: pathname === '/settings'
                                    ? `linear-gradient(135deg, ${t.primary}15, ${t.secondary}10)`
                                    : 'transparent',
                                border: pathname === '/settings'
                                    ? `1px solid ${t.primary}20`
                                    : '1px solid transparent'
                            }}
                        >
                            <span style={{ fontSize: '20px' }}>⚙️</span>
                            <span style={{
                                fontSize: '14px',
                                fontWeight: pathname === '/settings' ? 600 : 500,
                                color: pathname === '/settings' ? t.primary : t.textSecondary
                            }}>
                                Settings
                            </span>
                        </Link>

                        {isAdmin && (
                            <Link
                                href="/admin"
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '14px',
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    textDecoration: 'none',
                                    transition: 'all 0.2s',
                                    background: pathname === '/admin'
                                        ? `linear-gradient(135deg, ${t.secondary}20, ${t.accent}10)`
                                        : `linear-gradient(135deg, ${t.secondary}05, ${t.accent}02)`,
                                    border: `1px solid ${t.secondary}20`
                                }}
                            >
                                <span style={{ fontSize: '20px' }}>👑</span>
                                <span style={{
                                    fontSize: '14px',
                                    fontWeight: 600,
                                    color: t.secondary
                                }}>
                                    Admin Panel
                                </span>
                            </Link>
                        )}
                    </div>
                </div>
            </nav>

            {/* User Profile & Logout */}
            <div style={{
                borderTop: `1px solid ${t.border}`,
                paddingTop: '20px',
                marginTop: '20px'
            }}>
                {/* Status */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    padding: '12px 16px',
                    background: `${t.success}10`,
                    borderRadius: '10px',
                    border: `1px solid ${t.success}20`,
                    marginBottom: '16px'
                }}>
                    <div style={{
                        width: '8px',
                        height: '8px',
                        borderRadius: '50%',
                        background: t.success,
                        boxShadow: theme === 'dark' ? `0 0 10px ${t.success}` : 'none',
                        animation: 'pulse 2s infinite'
                    }} />
                    <span style={{ fontSize: '12px', color: t.textMuted, fontFamily: 'monospace' }}>
                        FIREBASE CONNECTED
                    </span>
                </div>

                {/* User Info */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    padding: '12px',
                    marginBottom: '12px'
                }}>
                    <div style={{
                        width: '40px',
                        height: '40px',
                        borderRadius: '12px',
                        background: 'linear-gradient(135deg, #00f2ff, #7000ff)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '18px',
                        fontWeight: 700,
                        color: 'white'
                    }}>
                        {username.charAt(0).toUpperCase()}
                    </div>
                    <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '14px', fontWeight: 600, color: t.textPrimary }}>
                            {username}
                        </div>
                        <div style={{ fontSize: '12px', color: isAdmin ? t.secondary : t.textMuted }}>
                            {isAdmin ? '👑 Administrator' : '👤 Standard User'}
                        </div>
                    </div>
                </div>

                {/* Logout Button */}
                <button
                    onClick={handleLogout}
                    style={{
                        width: '100%',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '10px',
                        padding: '14px',
                        borderRadius: '12px',
                        border: `1px solid ${t.danger}30`,
                        background: `${t.danger}10`,
                        color: t.danger,
                        fontSize: '14px',
                        fontWeight: 600,
                        cursor: 'pointer',
                        transition: 'all 0.2s'
                    }}
                >
                    ⏻ Sign Out
                </button>
            </div>

            <style jsx global>{`
                @keyframes pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.5; }
                }
            `}</style>
        </aside>
    )
}
