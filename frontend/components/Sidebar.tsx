"use client"
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'
import { 
    ShieldCheck, 
    LayoutDashboard, 
    Building2,
    ShieldAlert, 
    Bug, 
    Activity, 
    Bot, 
    MessageSquare, 
    FileText, 
    Settings,
    LogOut,
    AlertTriangle
} from 'lucide-react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

const navItems = [
    { href: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { href: '/dashboard/workspace', icon: Building2, label: 'Workspace' },
    { href: '/dashboard/incidents', icon: AlertTriangle, label: 'Incidents' },
    { href: '/dashboard/phishing', icon: ShieldAlert, label: 'Phishing Detection' },
    { href: '/dashboard/malware', icon: Bug, label: 'Malware Analysis' },
    { href: '/dashboard/network', icon: Activity, label: 'Network Monitor' },
    { href: '/dashboard/ai-autopilot', icon: Bot, label: 'Automation Engine' },
    { href: '/dashboard/chatbot', icon: MessageSquare, label: 'Security Assistant' },
    { href: '/dashboard/logs', icon: FileText, label: 'Logs & Activity' },
]

export default function Sidebar() {
    const pathname = usePathname()
    const router = useRouter()
    const { profile, logout } = useAuth()
    const username = profile?.displayName || 'User'
    const role = profile?.role || 'Analyst'

    const handleLogout = async () => {
        await logout()
        router.push('/')
    }

    return (
        <aside className="w-80 h-full border-r border-slate-800/60 bg-slate-950/30 backdrop-blur-md flex flex-col relative overflow-hidden">
            {/* Logo Section */}
            <div className="p-6 pb-2">
                <div className="flex items-center gap-4 mb-8 relative group">
                    <div className="absolute inset-0 bg-cyan-500 blur-lg opacity-10 group-hover:opacity-30 transition-opacity" />
                    <div className="relative w-12 h-12 bg-gradient-to-br from-slate-900 to-slate-800 border border-slate-700 rounded-xl flex items-center justify-center shadow-xl">
                        <ShieldCheck className="w-7 h-7 text-cyan-400" />
                    </div>
                    <div>
                        <h1 className="text-xl font-black text-white tracking-tight leading-none">
                            CYBER<span className="text-cyan-400">AI</span>
                        </h1>
                        <p className="text-[10px] text-slate-500 font-mono font-medium tracking-widest mt-1 uppercase">
                            Enterprise SOC v2.4
                        </p>
                    </div>
                </div>

                <div className="flex items-center gap-2 mb-6 px-3 py-2 bg-slate-900/50 border border-emerald-500/20 rounded-lg">
                    <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                    <span className="text-xs font-mono text-emerald-500 font-bold uppercase tracking-wider">System Operational</span>
                </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 overflow-y-auto px-4 space-y-1 scrollbar-hide py-2">
                <p className="px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-2">Main Terminal</p>
                
                {navItems.map((item) => {
                    const isActive =
                        pathname === item.href ||
                        (item.href !== '/dashboard' && pathname.startsWith(item.href + '/'))
                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            className={cn(
                                "group flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 relative overflow-hidden",
                                isActive 
                                    ? "bg-gradient-to-r from-cyan-500/10 to-indigo-500/10 border border-cyan-500/20" 
                                    : "hover:bg-slate-800/50 border border-transparent"
                            )}
                        >
                            {isActive && (
                                <motion.div
                                    layoutId="activeTab"
                                    className="absolute inset-0 bg-cyan-500/5"
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                />
                            )}
                            <item.icon className={cn(
                                "w-5 h-5 transition-colors relative z-10", 
                                isActive ? "text-cyan-400" : "text-slate-500 group-hover:text-slate-300"
                            )} />
                            <span className={cn(
                                "text-sm font-medium relative z-10 transition-colors",
                                isActive ? "text-cyan-50" : "text-slate-400 group-hover:text-slate-200"
                            )}>
                                {item.label}
                            </span>
                            {isActive && (
                                <div className="absolute right-3 w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_10px_rgba(34,211,238,0.5)] animate-pulse" />
                            )}
                        </Link>
                    )
                })}

                <div className="my-6 border-t border-slate-800/50" />

                <p className="px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest mb-2">Configuration</p>
                <Link
                    href="/dashboard/settings"
                    className={cn(
                        "group flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 hover:bg-slate-800/50 border border-transparent mb-1",
                        pathname === '/dashboard/settings' && "bg-slate-800/50 border-cyan-500/20"
                    )}
                >
                    <Settings className="w-5 h-5 text-slate-500 group-hover:text-cyan-400 transition-colors" />
                    <span className="text-sm font-medium text-slate-400 group-hover:text-slate-200 transition-colors">Settings</span>
                </Link>
            </nav>

            {/* Profile Footer */}
            <div className="p-4 border-t border-slate-800/60 bg-slate-950/50">
                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-colors group">
                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-lg shadow-lg">
                        {username.charAt(0).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                        <p className="text-sm font-bold text-white truncate">{username}</p>
                        <p className="text-xs text-slate-500 truncate font-mono uppercase">{role}</p>
                    </div>
                </div>
                
                <button
                    onClick={handleLogout}
                    className="w-full mt-3 flex items-center justify-center gap-2 p-2.5 rounded-lg border border-red-500/20 bg-red-500/5 hover:bg-red-500/10 text-red-500 hover:text-red-400 text-xs font-bold uppercase tracking-wider transition-all"
                >
                    <LogOut className="w-3 h-3" />
                    Disconnect
                </button>
            </div>
        </aside>
    )
}
