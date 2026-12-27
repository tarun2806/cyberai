import React, { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
    Bell,
    Search,
    Command,
    X
} from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'

interface Notification {
    id: string
    type: 'threat' | 'system' | 'info'
    title: string
    message: string
    timestamp: Date
    read: boolean
}

export default function TopBar() {
    const { profile } = useAuth()
    
    const [showNotifications, setShowNotifications] = useState(false)
    const [searchQuery, setSearchQuery] = useState('')

    // Mock notifications
    const [notifications] = useState<Notification[]>(() => [
        {
            id: '1',
            type: 'threat',
            title: 'High Priority Threat Detected',
            message: 'Suspicious network activity detected in segment 192.168.1.0/24',
            timestamp: new Date(),
            read: false
        },
        {
            id: '2',
            type: 'system',
            title: 'System Update Available',
            message: 'New security patches are ready to install',
            timestamp: new Date(Date.now() - 3600000),
            read: false
        }
    ])

    const unreadCount = notifications.filter(n => !n.read).length

    return (
        <header className="h-[70px] border-b border-slate-800/60 bg-slate-950/30 backdrop-blur-md flex items-center justify-between px-8 sticky top-0 z-50">
            {/* Search Bar */}
            <div className="relative w-96 hidden md:block group">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 group-focus-within:text-cyan-400 transition-colors" />
                <input
                    type="text"
                    placeholder="Search intelligence, logs, or signals..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-slate-900/50 border border-slate-800 rounded-xl py-2.5 pl-12 pr-12 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/50 transition-all"
                />
                <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-1 bg-slate-800/50 px-2 py-1 rounded text-[10px] font-mono text-slate-500 border border-slate-800">
                    <Command className="w-3 h-3" />
                    <span>K</span>
                </div>
            </div>

            {/* Right Actions */}
            <div className="flex items-center gap-6">
                {/* Status Indicator */}
                <div className="hidden lg:flex items-center gap-3 px-4 py-2 rounded-lg bg-emerald-500/5 border border-emerald-500/20">
                    <div className="relative">
                         <div className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                         <div className="absolute inset-0 rounded-full bg-emerald-500 animate-ping opacity-75" />
                    </div>
                    <span className="text-xs font-bold text-emerald-500 uppercase tracking-wide">
                        Connected: {profile?.email || 'N/A'}
                    </span>
                </div>

                <div className="h-8 w-px bg-slate-800/80 hidden md:block" />

                <div className="flex items-center gap-3">
                    {/* Notifications */}
                    <div className="relative">
                        <button
                            onClick={() => setShowNotifications(!showNotifications)}
                            className="w-10 h-10 rounded-xl bg-slate-900/50 border border-slate-800 flex items-center justify-center text-slate-400 hover:text-cyan-400 hover:border-cyan-500/30 hover:bg-cyan-500/5 transition-all relative"
                        >
                            <Bell className="w-5 h-5" />
                            {unreadCount > 0 && (
                                <span className="absolute -top-1 -right-1 flex h-3 w-3">
                                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                                    <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                                </span>
                            )}
                        </button>

                        <AnimatePresence>
                            {showNotifications && (
                                <motion.div
                                    initial={{ opacity: 0, y: 10, scale: 0.95 }}
                                    animate={{ opacity: 1, y: 0, scale: 1 }}
                                    exit={{ opacity: 0, y: 10, scale: 0.95 }}
                                    className="absolute right-0 top-[120%] w-[380px] bg-slate-950 border border-slate-800 rounded-2xl shadow-2xl overflow-hidden z-[100]"
                                >
                                    <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/50">
                                        <h3 className="font-bold text-white text-sm">Notifications</h3>
                                        <button 
                                            onClick={() => setShowNotifications(false)}
                                            className="text-slate-500 hover:text-white"
                                        >
                                            <X className="w-4 h-4" />
                                        </button>
                                    </div>
                                    <div className="max-h-[400px] overflow-y-auto">
                                        {notifications.map((n) => (
                                            <div 
                                                key={n.id} 
                                                className="p-4 border-b border-slate-800/50 hover:bg-slate-900/30 transition-colors cursor-pointer group"
                                            >
                                                <div className="flex gap-4">
                                                    <div className={`mt-1 w-2 h-2 rounded-full shrink-0 ${
                                                        n.type === 'threat' ? 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]' : 
                                                        n.type === 'system' ? 'bg-blue-500' : 'bg-slate-500'
                                                    }`} />
                                                    <div className="flex-1">
                                                        <h4 className="text-sm font-bold text-slate-200 mb-1 group-hover:text-cyan-400 transition-colors">
                                                            {n.title}
                                                        </h4>
                                                        <p className="text-xs text-slate-400 leading-relaxed mb-2">
                                                            {n.message}
                                                        </p>
                                                        <span className="text-[10px] uppercase font-mono text-slate-600 font-bold">
                                                            {n.timestamp.toLocaleTimeString()}
                                                        </span>
                                                    </div>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                    <div className="p-2 bg-slate-900/50 text-center">
                                        <button className="text-xs font-mono text-cyan-500 hover:text-cyan-400 uppercase tracking-wider font-bold py-2">
                                            View System Logs
                                        </button>
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>
                </div>
            </div>
        </header>
    )
}
