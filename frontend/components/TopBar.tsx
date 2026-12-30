"use client"

import React, { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Bell, Search, Command, X, Wifi, WifiOff } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { useSocket } from '@/contexts/SocketContext'
import TenantSwitcher from '@/components/TenantSwitcher'

export default function TopBar() {
    const { profile } = useAuth()
    const { stream, connectionState } = useSocket()
    const [showNotifications, setShowNotifications] = useState(false)
    const [searchQuery, setSearchQuery] = useState('')
    const panelRef = useRef<HTMLDivElement>(null)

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
            {/* Left: Tenant switcher + search */}
            <div className="flex items-center gap-3 min-w-0">
                <TenantSwitcher />
                <div className="relative w-72 xl:w-[420px] hidden md:block group">
                    <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600 group-focus-within:text-accent transition-colors" />
                    <input
                        type="text"
                        aria-label="Search intelligence, logs, or signals"
                        placeholder="Search intelligence, logs, or signals…"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="w-full bg-white/[0.03] border border-line rounded-lg py-2 pl-10 pr-12 text-[13px] text-ink-100 placeholder:text-ink-700 hover:border-line-strong focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
                    />
                    <div className="absolute right-2.5 top-1/2 -translate-y-1/2 flex items-center gap-1 bg-white/[0.04] px-1.5 py-0.5 rounded border border-line text-[10px] font-mono text-ink-500">
                        <Command className="w-3 h-3" />
                        <span>K</span>
                    </div>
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
