"use client"

import React, { useState } from 'react'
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

    const notifications = stream.slice(0, 15)
    const unreadCount = notifications.length

    return (
        <header className="h-[70px] border-b border-slate-800/60 bg-slate-950/30 backdrop-blur-md flex items-center justify-between px-4 md:px-8 sticky top-0 z-50 gap-4">
            {/* Left: Tenant Workspace Switcher + Search */}
            <div className="flex items-center gap-4 min-w-0">
                <TenantSwitcher />
                <div className="relative w-72 xl:w-96 hidden lg:block group">
                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 group-focus-within:text-cyan-400 transition-colors" />
                    <input
                        type="text"
                        aria-label="Search intelligence, logs, or signals"
                        placeholder="Search intelligence, logs, or signals..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="w-full bg-slate-900/50 border border-slate-800 rounded-xl py-2 pl-11 pr-12 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all"
                    />
                    <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-1 bg-slate-800/50 px-2 py-1 rounded text-[10px] font-mono text-slate-500 border border-slate-800">
                        <Command className="w-3 h-3" />
                        <span>K</span>
                    </div>
                </div>
            </div>

            {/* Right: Live WS Status + User + Notifications */}
            <div className="flex items-center gap-4 shrink-0">
                <div
                    className={`hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-mono uppercase ${
                        connectionState === 'connected'
                            ? 'bg-emerald-500/5 border-emerald-500/20 text-emerald-400'
                            : connectionState === 'connecting'
                            ? 'bg-amber-500/5 border-amber-500/20 text-amber-400'
                            : 'bg-slate-800/40 border-slate-700/60 text-slate-400'
                    }`}
                    title={`Live stream status: ${connectionState}`}
                >
                    {connectionState === 'connected' ? (
                        <Wifi className="w-3.5 h-3.5" />
                    ) : (
                        <WifiOff className="w-3.5 h-3.5" />
                    )}
                    <span>{connectionState === 'connected' ? 'Live' : connectionState === 'connecting' ? 'Connecting' : 'Offline'}</span>
                </div>

                <span className="hidden xl:inline text-xs font-semibold text-slate-300 truncate max-w-[180px]">
                    {profile?.email || 'Signed out'}
                </span>

                <div className="relative">
                    <button
                        type="button"
                        aria-label="Open live security notifications"
                        onClick={() => setShowNotifications((v) => !v)}
                        className="w-10 h-10 rounded-xl bg-slate-900/50 border border-slate-800 flex items-center justify-center text-slate-400 hover:text-cyan-400 hover:border-cyan-500/30 hover:bg-cyan-500/5 transition-all relative"
                    >
                        <Bell className="w-5 h-5" />
                        {unreadCount > 0 && (
                            <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center">
                                {unreadCount > 9 ? '9+' : unreadCount}
                            </span>
                        )}
                    </button>

                    <AnimatePresence>
                        {showNotifications && (
                            <motion.div
                                initial={{ opacity: 0, y: 10, scale: 0.95 }}
                                animate={{ opacity: 1, y: 0, scale: 1 }}
                                exit={{ opacity: 0, y: 10, scale: 0.95 }}
                                className="absolute right-0 top-[120%] w-[360px] bg-slate-950 border border-slate-800 rounded-2xl shadow-2xl overflow-hidden z-[100]"
                            >
                                <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/50">
                                    <h3 className="font-bold text-white text-sm">Live Stream Events</h3>
                                    <button
                                        type="button"
                                        aria-label="Close notifications"
                                        onClick={() => setShowNotifications(false)}
                                        className="text-slate-500 hover:text-white"
                                    >
                                        <X className="w-4 h-4" />
                                    </button>
                                </div>
                                <div className="max-h-[360px] overflow-y-auto">
                                    {notifications.length === 0 ? (
                                        <div className="p-6 text-center text-xs text-slate-500">
                                            No live security events received in this workspace yet.
                                        </div>
                                    ) : (
                                        notifications.map((n, idx) => (
                                            <div
                                                key={n?.event_id || idx}
                                                className="p-4 border-b border-slate-800/50 hover:bg-slate-900/30 transition-colors"
                                            >
                                                <div className="flex items-start gap-3">
                                                    <div className="mt-1.5 w-2 h-2 rounded-full shrink-0 bg-cyan-400" />
                                                    <div className="min-w-0 flex-1">
                                                        <h4 className="text-xs font-bold text-slate-200 truncate">
                                                            {n?.type || n?.severity || 'Security Event'}
                                                        </h4>
                                                        <p className="text-xs text-slate-400 break-words mt-0.5">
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
