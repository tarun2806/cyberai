"use client"
import { useState, useEffect } from 'react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'
import { API_BASE_URL } from '@/lib/config'
import {
    ShieldCheck,
    LayoutDashboard,
    Building2,
    ShieldAlert,
    Bug,
    Activity,
    Bot,
    FileText,
    Settings,
    LogOut,
    AlertTriangle,
    Hexagon,
    Crown
} from 'lucide-react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'

const navSections = [
    {
        label: 'Operations',
        items: [
            { href: '/dashboard', icon: LayoutDashboard, label: 'Overview' },
            { href: '/dashboard/incidents', icon: AlertTriangle, label: 'Incidents' },
            { href: '/dashboard/network', icon: Activity, label: 'Network Monitor' },
            { href: '/dashboard/logs', icon: FileText, label: 'Logs & Activity' },
        ]
    },
    {
        label: 'Detection',
        items: [
            { href: '/dashboard/phishing', icon: ShieldAlert, label: 'Phishing' },
            { href: '/dashboard/malware', icon: Bug, label: 'Malware' },
        ]
    },
    {
        label: 'Intelligence',
        items: [
            { href: '/dashboard/ai-autopilot', icon: Bot, label: 'Security Assistant' },
            { href: '/dashboard/agent', icon: Hexagon, label: 'AI Agent' },
            { href: '/dashboard/workspace', icon: Building2, label: 'Workspace' },
        ]
    },
]

export default function Sidebar() {
    const pathname = usePathname()
    const router = useRouter()
    const { profile, logout, isAdmin } = useAuth()
    const username = profile?.displayName || 'Operator'
    const role = profile?.role || 'Analyst'
    const initial = (profile?.displayName || profile?.email || 'O').charAt(0).toUpperCase()
    const [systemHealth, setSystemHealth] = useState<'checking' | 'healthy' | 'degraded' | 'offline'>('checking')

    useEffect(() => {
        let cancelled = false
        const checkHealth = async () => {
            try {
                const res = await fetch(`${API_BASE_URL}/api/health`, { cache: 'no-store' })
                if (!res.ok) {
                    if (!cancelled) setSystemHealth('offline')
                    return
                }
                const data = await res.json()
                if (cancelled) return
                if (data?.status === 'healthy') setSystemHealth('healthy')
                else if (data?.status === 'degraded') setSystemHealth('degraded')
                else setSystemHealth('offline')
            } catch {
                if (!cancelled) setSystemHealth('offline')
            }
        }
        checkHealth()
        const timer = setInterval(checkHealth, 30000)
        return () => {
            cancelled = true
            clearInterval(timer)
        }
    }, [])

    const healthUi =
        systemHealth === 'healthy'
            ? { box: 'border-emerald-400/15 bg-emerald-400/[0.05]', dot: 'bg-emerald-400 text-emerald-400', text: 'text-emerald-300', label: 'All systems nominal' }
            : systemHealth === 'degraded'
            ? { box: 'border-amber-400/20 bg-amber-400/[0.06]', dot: 'bg-amber-400 text-amber-400', text: 'text-amber-300', label: 'System degraded' }
            : systemHealth === 'offline'
            ? { box: 'border-red-400/25 bg-red-400/[0.06]', dot: 'bg-red-400 text-red-400', text: 'text-red-300', label: 'Backend unavailable' }
            : { box: 'border-line bg-white/[0.03]', dot: 'bg-ink-500 text-ink-500', text: 'text-ink-400', label: 'Checking health…' }

    const handleLogout = async () => {
        await logout()
        router.push('/')
    }

    const isActive = (href: string) =>
        href === '/dashboard'
            ? pathname === '/dashboard'
            : pathname === href || pathname.startsWith(href + '/')

    return (
        <aside className="w-[264px] h-full flex flex-col relative border-r border-line-subtle bg-void/60 backdrop-blur-xl">
            {/* Top hairline accent */}
            <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-accent/40 to-transparent" />

            {/* Logo */}
            <div className="px-5 pt-6 pb-5">
                <Link href="/dashboard" className="flex items-center gap-3 group">
                    <div className="relative">
                        <div className="absolute inset-0 bg-accent/30 blur-lg rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                        <div className="relative w-10 h-10 rounded-xl bg-gradient-to-br from-panel to-overlay border border-line-strong flex items-center justify-center">
                            <Hexagon className="w-5 h-5 text-accent" strokeWidth={2.2} />
                            <ShieldCheck className="w-2.5 h-2.5 text-accent absolute" strokeWidth={3} />
                        </div>
                    </div>
                    <div>
                        <div className="flex items-baseline gap-1.5">
                            <span className="text-[15px] font-bold tracking-tight text-white leading-none">SENTINEL</span>
                        </div>
                        <span className="eyebrow mt-1 block">CyberAI · SOC</span>
                    </div>
                </Link>

                {/* Live system status pill (backed by GET /api/health) */}
                <div className={cn("mt-5 flex items-center gap-2 px-3 py-2 rounded-lg border", healthUi.box)}>
                    <span className={cn("status-dot", healthUi.dot)} />
                    <span className={cn("text-[10px] font-mono font-semibold uppercase tracking-[0.14em]", healthUi.text)}>
                        {healthUi.label}
                    </span>
                </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 overflow-y-auto scrollbar-hide px-3 pb-4 space-y-6">
                {navSections.map((section) => (
                    <div key={section.label}>
                        <p className="eyebrow px-3 mb-2">{section.label}</p>
                        <div className="space-y-0.5">
                            {section.items.map((item) => {
                                const active = isActive(item.href)
                                return (
                                    <Link
                                        key={item.href}
                                        href={item.href}
                                        className={cn(
                                            "group relative flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all duration-200 border border-transparent",
                                            active
                                                ? "nav-active text-white"
                                                : "text-ink-400 hover:text-ink-100 hover:bg-white/[0.04] hover:border-line-subtle"
                                        )}
                                    >
                                        {active && (
                                            <motion.span
                                                layoutId="nav-indicator"
                                                className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-full bg-accent shadow-[0_0_12px_rgba(34,211,238,0.7)]"
                                                transition={{ type: "spring", stiffness: 400, damping: 32 }}
                                            />
                                        )}
                                        <item.icon
                                            className={cn(
                                                "w-[18px] h-[18px] transition-colors shrink-0",
                                                active ? "text-accent" : "text-ink-500 group-hover:text-ink-200"
                                            )}
                                            strokeWidth={active ? 2.2 : 1.8}
                                        />
                                        <span className="truncate">{item.label}</span>
                                        {active && (
                                            <span className="ml-auto w-1.5 h-1.5 rounded-full bg-accent/80 shadow-[0_0_8px_rgba(34,211,238,0.8)]" />
                                        )}
                                    </Link>
                                )
                            })}
                        </div>
                    </div>
                ))}

                <div className="pt-2">
                    <p className="eyebrow px-3 mb-2">Configuration</p>
                    <Link
                        href="/dashboard/settings"
                        className={cn(
                            "group flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all duration-200 border border-transparent",
                            pathname.startsWith('/dashboard/settings')
                                ? "nav-active text-white"
                                : "text-ink-400 hover:text-ink-100 hover:bg-white/[0.04] hover:border-line-subtle"
                        )}
                    >
                        <Settings className={cn(
                            "w-[18px] h-[18px] transition-colors",
                            pathname.startsWith('/dashboard/settings') ? "text-accent" : "text-ink-500 group-hover:text-ink-200"
                        )} strokeWidth={1.8} />
                        <span>Settings</span>
                    </Link>
                    {isAdmin && (
                        <Link
                            href="/dashboard/admin"
                            className={cn(
                                "group flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all duration-200 border border-transparent mt-0.5",
                                pathname.startsWith('/dashboard/admin')
                                    ? "nav-active text-white"
                                    : "text-ink-400 hover:text-ink-100 hover:bg-white/[0.04] hover:border-line-subtle"
                            )}
                        >
                            <Crown className={cn(
                                "w-[18px] h-[18px] transition-colors",
                                pathname.startsWith('/dashboard/admin') ? "text-accent" : "text-ink-500 group-hover:text-ink-200"
                            )} strokeWidth={1.8} />
                            <span>Admin Panel</span>
                        </Link>
                    )}
                </div>
            </nav>

            {/* Profile footer */}
            <div className="p-3 border-t border-line-subtle bg-void/40">
                <div className="flex items-center gap-3 p-2.5 rounded-xl border border-line-subtle bg-white/[0.02]">
                    <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-accent/20 to-violet/20 border border-accent/20 flex items-center justify-center text-accent font-bold text-sm font-mono">
                        {initial}
                    </div>
                    <div className="flex-1 min-w-0">
                        <p className="text-[13px] font-semibold text-ink-100 truncate">{username}</p>
                        <p className="text-[10px] font-mono uppercase tracking-wider text-ink-500 truncate">{role}</p>
                    </div>
                    <button
                        onClick={handleLogout}
                        aria-label="Sign out"
                        className="p-2 rounded-lg text-ink-500 hover:text-red-300 hover:bg-red-400/10 transition-colors"
                    >
                        <LogOut className="w-4 h-4" />
                    </button>
                </div>
            </div>
        </aside>
    )
}
