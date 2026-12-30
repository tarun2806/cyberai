"use client"

import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Bell, Search, Command, X, Wifi, WifiOff, ArrowUpRight, Menu } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { useSocket } from '@/contexts/SocketContext'
import TenantSwitcher from '@/components/TenantSwitcher'

const QUICK_ROUTES = [
    { label: 'Overview', section: 'Operations', href: '/dashboard', keywords: 'home mission control dashboard' },
    { label: 'Incidents', section: 'Operations', href: '/dashboard/incidents', keywords: 'alerts cases investigation soar' },
    { label: 'Network Monitor', section: 'Operations', href: '/dashboard/network', keywords: 'traffic anomaly capture flows' },
    { label: 'Logs & Activity', section: 'Operations', href: '/dashboard/logs', keywords: 'audit history events forensic' },
    { label: 'Phishing Detection', section: 'Detection', href: '/dashboard/phishing', keywords: 'url email scan mime' },
    { label: 'Malware Analysis', section: 'Detection', href: '/dashboard/malware', keywords: 'pe file scan ember hash' },
    { label: 'Security Assistant', section: 'Intelligence', href: '/dashboard/ai-autopilot', keywords: 'chat llm security helper autopilot assistant' },
    { label: 'AI Agent', section: 'Intelligence', href: '/dashboard/agent', keywords: 'policy engine agent containment' },
    { label: 'Workspace', section: 'Intelligence', href: '/dashboard/workspace', keywords: 'tenant organization members' },
    { label: 'Settings', section: 'Configuration', href: '/dashboard/settings', keywords: 'profile security notifications' },
]

const ADMIN_ROUTE = { label: 'Admin Panel', section: 'Configuration', href: '/dashboard/admin', keywords: 'admin rbac health platform' }

export default function TopBar({ onOpenMobileNav }: { onOpenMobileNav?: () => void }) {
    const router = useRouter()
    const { profile, isAdmin } = useAuth()
    const { stream, connectionState } = useSocket()
    const [showNotifications, setShowNotifications] = useState(false)
    const [searchQuery, setSearchQuery] = useState('')
    const [searchOpen, setSearchOpen] = useState(false)
    const panelRef = useRef<HTMLDivElement>(null)
    const searchRef = useRef<HTMLDivElement>(null)
    const inputRef = useRef<HTMLInputElement>(null)

    const matchedRoutes = useMemo(() => {
        const routes = isAdmin ? [...QUICK_ROUTES, ADMIN_ROUTE] : QUICK_ROUTES
        const q = searchQuery.trim().toLowerCase()
        if (!q) return routes
        return routes.filter(
            (r) =>
                r.label.toLowerCase().includes(q) ||
                r.section.toLowerCase().includes(q) ||
                r.keywords.includes(q)
        )
    }, [searchQuery, isAdmin])

    useEffect(() => {
        const onKeyDown = (e: KeyboardEvent) => {
            if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
                e.preventDefault()
                inputRef.current?.focus()
                setSearchOpen(true)
            } else if (e.key === 'Escape') {
                setSearchOpen(false)
                inputRef.current?.blur()
            }
        }
        document.addEventListener('keydown', onKeyDown)
        return () => document.removeEventListener('keydown', onKeyDown)
    }, [])

    useEffect(() => {
        if (!searchOpen) return
        const onClick = (e: MouseEvent) => {
            if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
                setSearchOpen(false)
            }
        }
        document.addEventListener('mousedown', onClick)
        return () => document.removeEventListener('mousedown', onClick)
    }, [searchOpen])

    const handleNavigate = (href: string) => {
        setSearchOpen(false)
        setSearchQuery('')
        router.push(href)
    }

    const notifications = stream.slice(0, 15)
    const unreadCount = notifications.length

    useEffect(() => {
        if (!showNotifications) return
        const onClick = (e: MouseEvent) => {
            if (panelRef.current && !panelRef.current.contains(e.target as Node)) {
                setShowNotifications(false)
            }
        }
        document.addEventListener('mousedown', onClick)
        return () => document.removeEventListener('mousedown', onClick)
    }, [showNotifications])

    const live = connectionState === 'connected'

    return (
        <header className="h-[64px] border-b border-line-subtle bg-void/70 backdrop-blur-xl flex items-center justify-between px-4 md:px-6 sticky top-0 z-40 gap-4">
            {/* Left: Mobile menu + Tenant switcher + search */}
            <div className="flex items-center gap-3 min-w-0">
                {onOpenMobileNav && (
                    <button
                        type="button"
                        aria-label="Open navigation menu"
                        onClick={onOpenMobileNav}
                        className="lg:hidden w-9 h-9 rounded-lg border border-line bg-white/[0.03] flex items-center justify-center text-ink-300 hover:text-white hover:border-line-strong shrink-0"
                    >
                        <Menu className="w-4 h-4" />
                    </button>
                )}
                <TenantSwitcher />
                <div ref={searchRef} className="relative w-72 xl:w-[420px] hidden md:block group">
                    <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600 group-focus-within:text-accent transition-colors" />
                    <input
                        ref={inputRef}
                        type="text"
                        id="topbar-quick-jump"
                        name="quick-jump"
                        aria-label="Jump to dashboard page"
                        placeholder="Jump to page or module…"
                        value={searchQuery}
                        onFocus={() => setSearchOpen(true)}
                        onChange={(e) => {
                            setSearchQuery(e.target.value)
                            setSearchOpen(true)
                        }}
                        onKeyDown={(e) => {
                            if (e.key === 'Enter' && matchedRoutes.length > 0) {
                                e.preventDefault()
                                handleNavigate(matchedRoutes[0].href)
                            }
                        }}
                        className="w-full bg-white/[0.03] border border-line rounded-lg py-2 pl-10 pr-12 text-[13px] text-ink-100 placeholder:text-ink-700 hover:border-line-strong focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
                    />
                    <div className="absolute right-2.5 top-1/2 -translate-y-1/2 flex items-center gap-1 bg-white/[0.04] px-1.5 py-0.5 rounded border border-line text-[10px] font-mono text-ink-500 pointer-events-none">
                        <Command className="w-3 h-3" />
                        <span>K</span>
                    </div>

                    <AnimatePresence>
                        {searchOpen && (
                            <motion.div
                                initial={{ opacity: 0, y: 6 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: 6 }}
                                transition={{ duration: 0.14 }}
                                className="absolute left-0 right-0 top-[calc(100%+8px)] overlay-surface overflow-hidden z-[90]"
                            >
                                <div className="px-3 py-2 border-b border-line-subtle flex items-center justify-between">
                                    <span className="eyebrow">Quick jump</span>
                                    <span className="text-[10px] font-mono text-ink-600">Enter to open</span>
                                </div>
                                <div className="max-h-72 overflow-y-auto scrollbar-thin py-1">
                                    {matchedRoutes.length === 0 ? (
                                        <p className="px-3 py-4 text-xs text-ink-500 text-center">No matching modules.</p>
                                    ) : (
                                        matchedRoutes.map((route) => (
                                            <button
                                                key={route.href}
                                                type="button"
                                                onClick={() => handleNavigate(route.href)}
                                                className="w-full px-3 py-2 flex items-center justify-between text-left hover:bg-white/[0.04] transition-colors"
                                            >
                                                <div>
                                                    <div className="text-[13px] font-medium text-ink-100">{route.label}</div>
                                                    <div className="text-[10px] font-mono uppercase tracking-wider text-ink-500">{route.section}</div>
                                                </div>
                                                <ArrowUpRight className="w-3.5 h-3.5 text-ink-500" />
                                            </button>
                                        ))
                                    )}
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>
            </div>

            {/* Right: status + user + notifications */}
            <div className="flex items-center gap-3 shrink-0">
                <div
                    className={`hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg border font-mono text-[10px] font-semibold uppercase tracking-[0.14em] ${
                        live
                            ? 'bg-emerald-400/[0.06] border-emerald-400/20 text-emerald-300'
                            : connectionState === 'connecting'
                            ? 'bg-amber-400/[0.06] border-amber-400/20 text-amber-300'
                            : 'bg-white/[0.03] border-line text-ink-500'
                    }`}
                    title={`Live stream status: ${connectionState}`}
                >
                    {live ? (
                        <span className="status-dot bg-emerald-400 text-emerald-400" />
                    ) : (
                        <WifiOff className="w-3 h-3" />
                    )}
                    <span>{live ? 'Live feed' : connectionState === 'connecting' ? 'Linking…' : 'Offline'}</span>
                </div>

                <span className="hidden xl:inline text-xs font-medium text-ink-300 truncate max-w-[180px]">
                    {profile?.email || 'Signed out'}
                </span>

                <div className="relative" ref={panelRef}>
                    <button
                        type="button"
                        aria-label="Open live security notifications"
                        aria-expanded={showNotifications}
                        onClick={() => setShowNotifications((v) => !v)}
                        className="relative w-9 h-9 rounded-lg border border-line bg-white/[0.03] flex items-center justify-center text-ink-400 hover:text-accent hover:border-accent/30 hover:bg-accent/[0.06] transition-all"
                    >
                        <Bell className="w-4 h-4" />
                        {unreadCount > 0 && (
                            <span className="absolute -top-1.5 -right-1.5 min-w-[18px] h-[18px] px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center shadow-[0_0_10px_rgba(239,68,68,0.5)]">
                                {unreadCount > 9 ? '9+' : unreadCount}
                            </span>
                        )}
                    </button>

                    <AnimatePresence>
                        {showNotifications && (
                            <motion.div
                                initial={{ opacity: 0, y: 8, scale: 0.97 }}
                                animate={{ opacity: 1, y: 0, scale: 1 }}
                                exit={{ opacity: 0, y: 8, scale: 0.97 }}
                                transition={{ duration: 0.18, ease: [0.16, 1, 0.3, 1] }}
                                className="absolute right-0 top-[calc(100%+10px)] w-[360px] overlay-surface overflow-hidden z-[100]"
                            >
                                <div className="px-4 py-3 border-b border-line-subtle flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <span className="eyebrow">Live stream events</span>
                                        {unreadCount > 0 && (
                                            <span className="px-1.5 py-0.5 rounded bg-accent/10 border border-accent/20 text-accent text-[10px] font-mono font-bold">
                                                {unreadCount}
                                            </span>
                                        )}
                                    </div>
                                    <button
                                        type="button"
                                        aria-label="Close notifications"
                                        onClick={() => setShowNotifications(false)}
                                        className="text-ink-500 hover:text-white transition-colors"
                                    >
                                        <X className="w-4 h-4" />
                                    </button>
                                </div>
                                <div className="max-h-[380px] overflow-y-auto scrollbar-thin">
                                    {notifications.length === 0 ? (
                                        <div className="p-8 text-center">
                                            <div className="w-10 h-10 mx-auto mb-3 rounded-full bg-white/[0.04] border border-line flex items-center justify-center">
                                                <Wifi className="w-4 h-4 text-ink-600" />
                                            </div>
                                            <p className="text-xs text-ink-500 leading-relaxed">
                                                No live security events received in this workspace yet.
                                            </p>
                                        </div>
                                    ) : (
                                        notifications.map((n, idx) => (
                                            <div
                                                key={n?.event_id || idx}
                                                className="px-4 py-3 border-b border-line-subtle last:border-0 hover:bg-white/[0.03] transition-colors"
                                            >
                                                <div className="flex items-start gap-3">
                                                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full shrink-0 bg-accent shadow-[0_0_8px_rgba(34,211,238,0.8)]" />
                                                    <div className="min-w-0 flex-1">
                                                        <h4 className="text-xs font-semibold text-ink-100 truncate font-mono">
                                                            {n?.type || n?.severity || 'Security Event'}
                                                        </h4>
                                                        <p className="text-xs text-ink-400 break-words mt-1 leading-relaxed">
                                                            {n?.summary || n?.message || n?.incident_id || 'Event received'}
                                                        </p>
                                                    </div>
                                                </div>
                                            </div>
                                        ))
                                    )}
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>
            </div>
        </header>
    )
}
