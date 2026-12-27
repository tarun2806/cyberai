"use client"
import Sidebar from '@/components/Sidebar'
import AuthGuard from '@/components/AuthGuard'
import { useTheme, themes } from '@/contexts/ThemeContext'

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    const { theme } = useTheme()
    const t = themes[theme]

    return (
        <AuthGuard>
            <div style={{
                display: 'flex',
                minHeight: '100vh',
                background: theme === 'dark'
                    ? 'linear-gradient(135deg, #0a0e17 0%, #0d1321 50%, #0a0e17 100%)'
                    : 'linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 50%, #f5f7fa 100%)',
                position: 'relative'
            }}>
                {/* Background Effects */}
                <div style={{
                    position: 'fixed',
                    inset: 0,
                    overflow: 'hidden',
                    pointerEvents: 'none',
                    zIndex: 0
                }}>
                    {/* Gradient Orbs */}
                    <div style={{
                        position: 'absolute',
                        top: '10%',
                        right: '20%',
                        width: '600px',
                        height: '600px',
                        background: theme === 'dark'
                            ? 'radial-gradient(circle, rgba(0, 242, 255, 0.08) 0%, transparent 70%)'
                            : 'radial-gradient(circle, rgba(0, 153, 204, 0.06) 0%, transparent 70%)',
                        borderRadius: '50%',
                        filter: 'blur(60px)'
                    }} />
                    <div style={{
                        position: 'absolute',
                        bottom: '20%',
                        left: '10%',
                        width: '500px',
                        height: '500px',
                        background: theme === 'dark'
                            ? 'radial-gradient(circle, rgba(112, 0, 255, 0.08) 0%, transparent 70%)'
                            : 'radial-gradient(circle, rgba(107, 33, 168, 0.06) 0%, transparent 70%)',
                        borderRadius: '50%',
                        filter: 'blur(60px)'
                    }} />
                    <div style={{
                        position: 'absolute',
                        top: '50%',
                        right: '5%',
                        width: '400px',
                        height: '400px',
                        background: theme === 'dark'
                            ? 'radial-gradient(circle, rgba(255, 0, 128, 0.05) 0%, transparent 70%)'
                            : 'radial-gradient(circle, rgba(219, 39, 119, 0.04) 0%, transparent 70%)',
                        borderRadius: '50%',
                        filter: 'blur(60px)'
                    }} />

                    {/* Grid Pattern */}
                    <div style={{
                        position: 'absolute',
                        inset: 0,
                        backgroundImage: theme === 'dark'
                            ? `linear-gradient(rgba(0, 242, 255, 0.02) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 242, 255, 0.02) 1px, transparent 1px)`
                            : `linear-gradient(rgba(0, 0, 0, 0.02) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 0, 0, 0.02) 1px, transparent 1px)`,
                        backgroundSize: '60px 60px'
                    }} />
                </div>

                {/* Sidebar */}
                <div style={{ position: 'relative', zIndex: 10 }}>
                    <Sidebar />
                </div>

                {/* Main Content */}
                <main style={{
                    flex: 1,
                    padding: '32px 40px',
                    overflowY: 'auto',
                    position: 'relative',
                    zIndex: 1
                }}>
                    {children}
                </main>
            </div>
        </AuthGuard>
    )
}
