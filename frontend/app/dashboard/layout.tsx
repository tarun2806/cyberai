"use client"
import React, { useEffect, useState } from 'react'
import { usePathname } from 'next/navigation'
import Sidebar from '@/components/Sidebar'
import TopBar from '@/components/TopBar'
import AuthGuard from '@/components/AuthGuard'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { X } from 'lucide-react'

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    const pathname = usePathname()
    const [mobileNavOpen, setMobileNavOpen] = useState(false)

    // Auto-close mobile drawer on route change
    useEffect(() => {
        setMobileNavOpen(false)
    }, [pathname])

    useEffect(() => {
        if (!mobileNavOpen) return
        const onKey = (e: KeyboardEvent) => {
            if (e.key === 'Escape') setMobileNavOpen(false)
        }
        document.addEventListener('keydown', onKey)
        return () => document.removeEventListener('keydown', onKey)
    }, [mobileNavOpen])

    return (
        <AuthGuard>
            <div className="flex h-screen bg-void text-ink-100 overflow-hidden relative font-sans selection:bg-accent/25 selection:text-white">
                {/* Fast, GPU-friendly ambient backdrop */}
                <div className="fixed inset-0 pointer-events-none z-0">
                    <div
                        className="absolute inset-0 opacity-90"
                        style={{
                            background:
                                'radial-gradient(60% 45% at 22% 0%, rgba(34, 211, 238, 0.08) 0%, transparent 70%), radial-gradient(50% 40% at 88% 100%, rgba(129, 140, 248, 0.07) 0%, transparent 70%)',
                        }}
                    />
                    <div className="absolute inset-0 bg-grid bg-grid-fade opacity-50" />
                </div>

                {/* Desktop Sidebar */}
                <div className="relative z-20 hidden lg:flex shrink-0">
                    <Sidebar />
                </div>

                {/* Mobile Drawer Sidebar */}
                {mobileNavOpen && (
                    <div className="fixed inset-0 z-50 lg:hidden flex">
                        <div
                            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
                            onClick={() => setMobileNavOpen(false)}
                            aria-hidden="true"
                        />
                        <div className="relative z-10 w-[264px] max-w-[85vw] h-full flex shadow-2xl">
                            <Sidebar />
                            <button
                                type="button"
                                aria-label="Close navigation menu"
                                onClick={() => setMobileNavOpen(false)}
                                className="absolute top-3 right-3 p-1.5 rounded-lg bg-void/80 border border-line text-ink-300 hover:text-white"
                            >
                                <X className="w-4 h-4" />
                            </button>
                        </div>
                    </div>
                )}

                {/* Main Content Area */}
                <div className="flex-1 flex flex-col relative z-10 min-w-0">
                    <TopBar onOpenMobileNav={() => setMobileNavOpen(true)} />
                    <main className="flex-1 overflow-y-auto scrollbar-thin">
                        <div className="mx-auto max-w-[1440px] px-4 py-5 sm:px-6 lg:px-8 lg:py-8">
                            <ErrorBoundary>
                                {children}
                            </ErrorBoundary>
                        </div>
                    </main>
                </div>
            </div>
        </AuthGuard>
    )
}
