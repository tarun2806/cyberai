"use client"
import { useState, useEffect } from 'react'
import { createPortal } from 'react-dom'
import { useTheme, themes } from '@/contexts/ThemeContext'

export type ThreatAction = 'block' | 'quarantine' | 'notify' | 'continue'

interface OrchestratorProps {
    isOpen: boolean
    threatType: string // 'Malware', 'Phishing', 'Network'
    threatDetails: string
    riskScore: number
    onAction: (action: ThreatAction) => void
}

export default function OrchestratorModal({ isOpen, threatType, threatDetails, riskScore, onAction }: OrchestratorProps) {
    const { theme } = useTheme()
    const t = themes[theme]
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        setMounted(true)
        return () => setMounted(false)
    }, [])

    if (!mounted || !isOpen) return null

    // Determine AI recommendation based on score
    const recommendation = riskScore > 80 ? 'block' : riskScore > 50 ? 'quarantine' : 'notify'

    const modalContent = (
        <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(0, 0, 0, 0.85)',
            backdropFilter: 'blur(8px)',
            zIndex: 9999,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            animation: 'fadeIn 0.2s ease-out'
        }}>
            <div style={{
                width: '600px',
                background: theme === 'dark' ? '#0f1423' : '#ffffff',
                border: `1px solid ${t.danger}`,
                borderRadius: '24px',
                boxShadow: `0 0 50px ${t.danger}40`,
                overflow: 'hidden',
                animation: 'scaleIn 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
                position: 'relative'
            }}>
                {/* Header with Pulse Animation */}
                <div style={{
                    padding: '24px',
                    background: `linear-gradient(135deg, ${t.danger}20, transparent)`,
                    borderBottom: `1px solid ${t.danger}30`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '20px'
                }}>
                    <div style={{
                        width: '60px',
                        height: '60px',
                        borderRadius: '50%',
                        background: t.danger,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '32px',
                        boxShadow: `0 0 20px ${t.danger}`,
                        animation: 'pulse-danger 1.5s infinite'
                    }}>
                        🚨
                    </div>
                    <div>
                        <h2 style={{
                            margin: 0,
                            color: t.danger,
                            fontSize: '24px',
                            fontWeight: 800,
                            letterSpacing: '1px',
                            textTransform: 'uppercase'
                        }}>
                            Threat Intervention
                        </h2>
                        <p style={{ margin: '4px 0 0 0', color: t.textMuted }}>
                            Orchestrator Agent has paused execution
                        </p>
                    </div>
                </div>

                {/* Body */}
                <div style={{ padding: '32px' }}>
                    <div style={{ marginBottom: '24px' }}>
                        <div style={{
                            fontSize: '12px',
                            color: t.textMuted,
                            textTransform: 'uppercase',
                            letterSpacing: '1px',
                            marginBottom: '8px'
                        }}>
                            Detected Threat
                        </div>
                        <div style={{
                            fontSize: '18px',
                            color: t.textPrimary,
                            fontWeight: 600,
                            display: 'flex',
                            alignItems: 'center',
                            gap: '12px'
                        }}>
                            <span style={{
                                padding: '4px 12px',
                                borderRadius: '6px',
                                background: `${t.danger}15`,
                                color: t.danger,
                                fontSize: '14px'
                            }}>
                                {threatType}
                            </span>
                            Risk Score: {riskScore}/100
                        </div>
                    </div>

                    <div style={{
                        padding: '16px',
                        background: t.bgInput,
                        borderRadius: '12px',
                        marginBottom: '24px',
                        borderLeft: `4px solid ${t.danger}`
                    }}>
                        <p style={{ margin: 0, color: t.textSecondary, lineHeight: 1.6 }}>
                            {threatDetails}
                        </p>
                    </div>

                    <div style={{ marginBottom: '32px' }}>
                        <div style={{
                            marginBottom: '12px',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '8px',
                            color: t.accent
                        }}>
                            <span>🤖 AI Recommendation:</span>
                            <strong style={{ textTransform: 'uppercase' }}>{recommendation}</strong>
                        </div>

                        {/* Action Grid */}
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                            <button
                                onClick={() => onAction('block')}
                                style={{
                                    padding: '16px',
                                    background: t.danger,
                                    border: 'none',
                                    borderRadius: '12px',
                                    color: 'white',
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    gap: '8px',
                                    transition: 'transform 0.2s',
                                    boxShadow: recommendation === 'block' ? `0 0 15px ${t.danger}60` : 'none',
                                    transform: recommendation === 'block' ? 'scale(1.02)' : 'none'
                                }}
                            >
                                🛑 BLOCK
                                {recommendation === 'block' && ' (Recommended)'}
                            </button>

                            <button
                                onClick={() => onAction('quarantine')}
                                style={{
                                    padding: '16px',
                                    background: `${t.warning}20`,
                                    border: `1px solid ${t.warning}`,
                                    borderRadius: '12px',
                                    color: t.warning,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    gap: '8px'
                                }}
                            >
                                ☣️ QUARANTINE
                            </button>

                            <button
                                onClick={() => onAction('notify')}
                                style={{
                                    padding: '16px',
                                    background: `${t.secondary}20`,
                                    border: `1px solid ${t.secondary}`,
                                    borderRadius: '12px',
                                    color: t.secondary,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    gap: '8px'
                                }}
                            >
                                📢 NOTIFY ADMIN
                            </button>

                            <button
                                onClick={() => onAction('continue')}
                                style={{
                                    padding: '16px',
                                    background: 'transparent',
                                    border: `1px solid ${t.textMuted}`,
                                    borderRadius: '12px',
                                    color: t.textMuted,
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    gap: '8px'
                                }}
                            >
                                ▶ IGNORE & CONTINUE
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            <style jsx global>{`
                @keyframes scaleIn {
                    from { transform: scale(0.95); opacity: 0; }
                    to { transform: scale(1); opacity: 1; }
                }
                @keyframes pulse-danger {
                    0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
                    70% { box-shadow: 0 0 0 20px rgba(239, 68, 68, 0); }
                    100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
                }
            `}</style>
        </div>
    )

    return createPortal(modalContent, document.body)
}
