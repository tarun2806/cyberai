"use client"
import Sidebar from '@/components/Sidebar'
import TopBar from '@/components/TopBar'
import AuthGuard from '@/components/AuthGuard'
import React from 'react'

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <AuthGuard>
            <div className="flex h-screen bg-void text-ink-100 overflow-hidden relative font-sans selection:bg-accent/25 selection:text-white">
                {/* Ambient background: deep ink, faint grid, soft accent bloom */}
                <div className="fixed inset-0 pointer-events-none z-0 bg-noise">
                    <div className="absolute inset-0 bg-grid bg-grid-fade opacity-60" />
                    <div className="absolute -top-40 left-1/4 w-[560px] h-[560px] rounded-full bg-accent/[0.05] blur-[140px]" />
                    <div className="absolute bottom-0 right-0 w-[480px] h-[480px] rounded-full bg-violet/[0.05] blur-[140px]" />
                    <div className="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-void/80" />
                </div>

                {/* Sidebar */}
                <div className="relative z-20 hidden lg:flex">
                    <Sidebar />
                </div>

                {/* Main Content Area */}
                <div className="flex-1 flex flex-col relative z-10 min-w-0">
                    <TopBar />
                    <main className="flex-1 overflow-y-auto scrollbar-thin">
                        <div className="mx-auto max-w-[1400px] px-5 py-6 lg:px-8 lg:py-8 animate-fade-in">
                            {children}
                        </div>
                    </main>
                </div>
            </div>
        </AuthGuard>
    )
}
