"use client"
import Sidebar from '@/components/Sidebar'
import TopBar from '@/components/TopBar'
import AuthGuard from '@/components/AuthGuard'
import React from 'react'

const GridBackground = () => (
    <div className="fixed inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(17,24,39,1),rgba(0,0,0,1))]" />
        <div className="absolute inset-0 opacity-[0.03]" 
             style={{ 
                 backgroundImage: 'linear-gradient(#00f2ff 1px, transparent 1px), linear-gradient(90deg, #00f2ff 1px, transparent 1px)', 
                 backgroundSize: '40px 40px' 
             }} 
        />
        <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-b from-transparent via-slate-950/50 to-slate-950" />
    </div>
)

const GlowingOrb = ({ className }: { className?: string }) => (
    <div className={`fixed rounded-full blur-[100px] opacity-20 pointer-events-none mix-blend-screen z-0 ${className}`} />
)

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <AuthGuard>
            <div className="flex h-screen bg-slate-950 text-white overflow-hidden relative font-sans selection:bg-cyan-500/30 selection:text-cyan-200">
                {/* Background Effects */}
                <GridBackground />
                <GlowingOrb className="w-[500px] h-[500px] bg-cyan-500/20 -top-20 -left-20 animate-pulse" />
                <GlowingOrb className="w-[600px] h-[600px] bg-indigo-500/20 -bottom-32 -right-32 animate-pulse delay-700" />

                {/* Sidebar */}
                <div className="relative z-20 hidden lg:block">
                    <Sidebar />
                </div>

                {/* Main Content Area */}
                <div className="flex-1 flex flex-col relative z-10 min-w-0">
                    <TopBar />
                    <main className="flex-1 overflow-y-auto p-6 lg:p-10 scrollbar-hide">
                        <div className="mx-auto max-w-7xl animate-fade-in">
                            {children}
                        </div>
                    </main>
                </div>
            </div>
        </AuthGuard>
    )
}
