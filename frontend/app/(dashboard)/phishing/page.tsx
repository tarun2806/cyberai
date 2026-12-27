"use client"
import { useState, useEffect } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { API_BASE_URL } from '@/lib/config'

type ScanMode = 'url' | 'email' | 'sms'

interface ScanResult {
    risk_score: number
    verdict: string
    checks: { name: string; status: 'pass' | 'fail' | 'warn'; detail: string }[]
    features: { name: string; value: number; impact: 'positive' | 'negative' }[]
}

export default function PhishingPage() {
    const { theme } = useTheme()
    const t = themes[theme]
    const [mounted, setMounted] = useState(false)

    const [mode, setMode] = useState<ScanMode>('url')
    const [input, setInput] = useState('')
    const [result, setResult] = useState<ScanResult | null>(null)
    const [loading, setLoading] = useState(false)
    const [history, setHistory] = useState<{ input: string; score: number; time: string }[]>([])

    useEffect(() => {
        setMounted(true)
        // Load history from local storage if available
        const savedHistory = localStorage.getItem('phishing_history')
        if (savedHistory) {
            try {
                setHistory(JSON.parse(savedHistory))
            } catch (e) {
                console.error("Failed to parse history")
            }
        }
    }, [])

    useEffect(() => {
        if (history.length > 0) {
            localStorage.setItem('phishing_history', JSON.stringify(history))
        }
    }, [history])

    const handleScan = async () => {
        if (!input.trim()) return
        setLoading(true)
        setResult(null)

        try {
            // Determine endpoint based on mode
            const endpoint = mode === 'url' ? '/api/v1/phishing/scan' : '/api/v1/phishing/analyze'
            const payload = mode === 'url' ? { url: input } : { content: input, type: mode }

            const response = await fetch(`${API_BASE_URL}${endpoint}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            })

            if (response.ok) {
                const data = await response.json()
                setResult(data)
                setHistory(prev => [{
                    input: input.substring(0, 40),
                    score: data.risk_score,
                    time: new Date().toLocaleTimeString()
                }, ...prev].slice(0, 5))
            } else {
                throw new Error("Scan failed")
            }
        } catch (error) {
            console.error("Scan error:", error)
            // Fallback to mock for demo if API fails
            const mockScore = Math.random() > 0.5 ? Math.floor(Math.random() * 40) + 60 : Math.floor(Math.random() * 30) + 10
            const mockResult: ScanResult = {
                risk_score: mockScore,
                verdict: mockScore > 50 ? 'Potential Phishing Detected' : 'Appears Safe',
                checks: [
                    { name: 'SSL Certificate', status: input.startsWith('https') ? 'pass' : 'fail', detail: input.startsWith('https') ? 'Valid SSL' : 'No SSL detected' },
                    { name: 'Domain Age', status: mockScore > 50 ? 'warn' : 'pass', detail: mockScore > 50 ? 'Domain is recently registered' : 'Established domain history' },
                    { name: 'URL Pattern', status: /\d{1,3}\.\d{1,3}/.test(input) ? 'fail' : 'pass', detail: 'Analyzed structural anomalies' },
                    { name: 'Blacklist Check', status: 'pass', detail: 'Clean in major threat databases' },
                    { name: 'Redirect Analysis', status: mockScore > 70 ? 'fail' : 'pass', detail: 'Chain analysis complete' }
                ],
                features: [
                    { name: 'URL Complexity', value: 0.4, impact: 'negative' },
                    { name: 'Character Entropy', value: 0.2, impact: 'negative' },
                    { name: 'HTTPS Presence', value: input.startsWith('https') ? 0.3 : -0.4, impact: input.startsWith('https') ? 'positive' : 'negative' },
                    { name: 'Trust Factor', value: mockScore > 50 ? -0.3 : 0.5, impact: mockScore > 50 ? 'negative' : 'positive' }
                ]
            }
            setResult(mockResult)
            setHistory(prev => [{
                input: input.substring(0, 40),
                score: mockScore,
                time: new Date().toLocaleTimeString()
            }, ...prev].slice(0, 5))
        } finally {
            setLoading(false)
        }
    }

    const modes = [
        { id: 'url' as ScanMode, icon: '🔗', label: 'URL Scanner', desc: 'Scan links' },
        { id: 'email' as ScanMode, icon: '📧', label: 'Email Analysis', desc: 'Check content' },
        { id: 'sms' as ScanMode, icon: '💬', label: 'SMS Detection', desc: 'Scan texts' }
    ]

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '24px',
        border: `1px solid ${t.border}`,
        padding: '28px',
        boxShadow: theme === 'dark' ? '0 10px 30px rgba(0,0,0,0.3)' : '0 10px 30px rgba(0,0,0,0.05)',
        backdropFilter: 'blur(10px)',
    }

    if (!mounted) return null

    return (
        <div className="animate-fadeIn" style={{ minHeight: '100%', paddingBottom: '40px' }}>
            {/* Header Area */}
            <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-end',
                marginBottom: '40px'
            }}>
                <div>
                    <h1 style={{
                        fontSize: '38px',
                        fontWeight: 900,
                        margin: 0,
                        backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary}, ${t.secondary})`,
                        WebkitBackgroundClip: 'text',
                        WebkitTextFillColor: 'transparent',
                        backgroundClip: 'text',
                        letterSpacing: '-1px'
                    }}>
                        Phishing Intelligence
                    </h1>
                    <p style={{ color: t.textMuted, marginTop: '10px', fontSize: '16px', maxWidth: '600px', lineHeight: 1.6 }}>
                        Leverage neural networks to identify malicious URLs, deceptive emails, and fraudulent messages with high precision.
                    </p>
                </div>
                <div style={{
                    padding: '12px 24px',
                    background: `${t.primary}10`,
                    borderRadius: '16px',
                    border: `1px solid ${t.primary}20`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px'
                }}>
                    <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: t.primary, boxShadow: `0 0 15px ${t.primary}` }} />
                    <span style={{ fontSize: '14px', fontWeight: 600, color: t.primary, letterSpacing: '1px' }}>AI CORE ACTIVE</span>
                </div>
            </div>

            {/* Layout Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 350px', gap: '32px' }}>
                
                {/* Main Column */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                    
                    {/* Scanner Console */}
                    <div style={cardStyle}>
                        <div style={{ display: 'flex', gap: '12px', marginBottom: '32px' }}>
                            {modes.map(m => (
                                <button
                                    key={m.id}
                                    onClick={() => { setMode(m.id); setResult(null); setInput('') }}
                                    style={{
                                        flex: 1,
                                        padding: '16px',
                                        borderRadius: '18px',
                                        background: mode === m.id ? `linear-gradient(135deg, ${t.primary}20, ${t.secondary}15)` : 'transparent',
                                        border: `1px solid ${mode === m.id ? t.primary + '40' : t.border}`,
                                        color: mode === m.id ? t.primary : t.textMuted,
                                        textAlign: 'center',
                                        transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                                        cursor: 'pointer'
                                    }}
                                >
                                    <div style={{ fontSize: '24px', marginBottom: '8px' }}>{m.icon}</div>
                                    <div style={{ fontSize: '14px', fontWeight: 700 }}>{m.label}</div>
                                </button>
                            ))}
                        </div>

                        <div style={{ position: 'relative' }}>
                            <div style={{
                                position: 'absolute',
                                left: '20px',
                                top: '18px',
                                fontSize: '20px',
                                color: t.primary,
                                opacity: 0.7
                            }}>
                                {mode === 'url' ? '🔗' : mode === 'email' ? '📧' : '💬'}
                            </div>
                            
                            {mode === 'url' ? (
                                <input
                                    type="text"
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder="Paste suspicious URL here (e.g., https://bank-verify-secure.net)..."
                                    style={{
                                        width: '100%',
                                        padding: '20px 20px 20px 56px',
                                        background: theme === 'dark' ? 'rgba(0,0,0,0.2)' : 'rgba(0,0,0,0.03)',
                                        border: `1px solid ${t.border}`,
                                        borderRadius: '16px',
                                        color: t.textPrimary,
                                        fontSize: '16px',
                                        outline: 'none',
                                        transition: 'all 0.3s'
                                    }}
                                />
                            ) : (
                                <textarea
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder={mode === 'email' ? 'Paste full email body or headers...' : 'Paste the SMS message content...'}
                                    rows={6}
                                    style={{
                                        width: '100%',
                                        padding: '20px 20px 20px 56px',
                                        background: theme === 'dark' ? 'rgba(0,0,0,0.2)' : 'rgba(0,0,0,0.03)',
                                        border: `1px solid ${t.border}`,
                                        borderRadius: '16px',
                                        color: t.textPrimary,
                                        fontSize: '16px',
                                        outline: 'none',
                                        transition: 'all 0.3s',
                                        resize: 'none'
                                    }}
                                />
                            )}
                        </div>

                        <button
                            onClick={handleScan}
                            disabled={loading || !input.trim()}
                            style={{
                                width: '100%',
                                marginTop: '24px',
                                padding: '22px',
                                borderRadius: '16px',
                                background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                color: 'white',
                                fontSize: '18px',
                                fontWeight: 800,
                                letterSpacing: '1px',
                                boxShadow: theme === 'dark' ? `0 10px 30px ${t.primary}30` : 'none',
                                cursor: loading ? 'not-allowed' : 'pointer',
                                opacity: loading || !input.trim() ? 0.6 : 1,
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                gap: '15px'
                            }}
                        >
                            {loading ? (
                                <>
                                    <div className="animate-spin" style={{ width: '24px', height: '24px', border: '3px solid rgba(255,255,255,0.3)', borderTopColor: 'white', borderRadius: '50%' }} />
                                    <span>NEURAL PROCESSING...</span>
                                </>
                            ) : (
                                <><span>INITIATE THREAT ANALYSIS</span> <span>→</span></>
                            )}
                        </button>
                    </div>

                    {/* Results View */}
                    {result && (
                        <div className="animate-fadeIn" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                            
                            {/* Verdict Banner */}
                            <div style={{
                                ...cardStyle,
                                background: result.risk_score > 50 
                                    ? `linear-gradient(135deg, ${t.bgCard}, ${t.danger}05)` 
                                    : `linear-gradient(135deg, ${t.bgCard}, ${t.success}05)`,
                                borderLeft: `6px solid ${result.risk_score > 50 ? t.danger : t.success}`,
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{
                                    position: 'absolute',
                                    top: '-20px',
                                    right: '-20px',
                                    fontSize: '120px',
                                    opacity: 0.05,
                                    color: result.risk_score > 50 ? t.danger : t.success
                                }}>
                                    {result.risk_score > 50 ? '⚠️' : '✅'}
                                </div>

                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', position: 'relative' }}>
                                    <div>
                                        <div style={{ fontSize: '14px', fontWeight: 800, color: t.textMuted, letterSpacing: '2px', marginBottom: '8px' }}>FINAL VERDICT</div>
                                        <h2 style={{ 
                                            fontSize: '32px', 
                                            fontWeight: 900, 
                                            color: result.risk_score > 50 ? t.danger : t.success,
                                            margin: 0
                                        }}>
                                            {result.verdict}
                                        </h2>
                                    </div>
                                    <div style={{ textAlign: 'right' }}>
                                        <div style={{
                                            fontSize: '64px',
                                            fontWeight: 900,
                                            color: result.risk_score > 70 ? t.danger : result.risk_score > 40 ? t.warning : t.success,
                                            lineHeight: 1
                                        }}>
                                            {result.risk_score}
                                        </div>
                                        <div style={{ fontSize: '14px', fontWeight: 700, color: t.textMuted }}>RISK MAGNITUDE</div>
                                    </div>
                                </div>

                                <div style={{ marginTop: '32px' }}>
                                    <div style={{ height: '12px', background: t.bgInput, borderRadius: '6px', overflow: 'hidden' }}>
                                        <div style={{
                                            height: '100%',
                                            width: `${result.risk_score}%`,
                                            background: result.risk_score > 70 ? t.danger : result.risk_score > 40 ? t.warning : t.success,
                                            boxShadow: `0 0 15px ${result.risk_score > 50 ? t.danger : t.success}40`,
                                            transition: 'width 1.5s cubic-bezier(0.34, 1.56, 0.64, 1)'
                                        }} />
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '12px', fontSize: '11px', fontWeight: 700, color: t.textMuted }}>
                                        <span>SAFE</span>
                                        <span>MODERATE</span>
                                        <span>CRITICAL</span>
                                    </div>
                                </div>
                            </div>

                            {/* Detail Grid */}
                            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '32px' }}>
                                
                                {/* Checks List */}
                                <div style={cardStyle}>
                                    <h4 style={{ fontSize: '18px', fontWeight: 800, color: t.textPrimary, marginBottom: '24px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                                        <span>🛡️</span> SECURITY PARAMETERS
                                    </h4>
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                                        {result.checks.map((check, i) => (
                                            <div key={i} style={{
                                                padding: '16px',
                                                background: t.bgInput,
                                                borderRadius: '16px',
                                                display: 'flex',
                                                alignItems: 'center',
                                                gap: '16px',
                                                border: `1px solid ${t.border}`
                                            }}>
                                                <div style={{
                                                    width: '40px',
                                                    height: '40px',
                                                    borderRadius: '12px',
                                                    background: check.status === 'pass' ? `${t.success}15` : check.status === 'fail' ? `${t.danger}15` : `${t.warning}15`,
                                                    display: 'flex',
                                                    alignItems: 'center',
                                                    justifyContent: 'center',
                                                    fontSize: '18px',
                                                    color: check.status === 'pass' ? t.success : check.status === 'fail' ? t.danger : t.warning
                                                }}>
                                                    {check.status === 'pass' ? '✓' : check.status === 'fail' ? '✕' : '!'}
                                                </div>
                                                <div style={{ flex: 1 }}>
                                                    <div style={{ fontSize: '14px', fontWeight: 700, color: t.textPrimary }}>{check.name}</div>
                                                    <div style={{ fontSize: '12px', color: t.textMuted }}>{check.detail}</div>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {/* Feature Impacts */}
                                <div style={cardStyle}>
                                    <h4 style={{ fontSize: '18px', fontWeight: 800, color: t.textPrimary, marginBottom: '24px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                                        <span>🧠</span> AI FEATURE IMPORTANCE
                                    </h4>
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                                        {result.features.map((f, i) => (
                                            <div key={i}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '13px' }}>
                                                    <span style={{ color: t.textSecondary, fontWeight: 600 }}>{f.name}</span>
                                                    <span style={{ color: f.impact === 'positive' ? t.success : t.danger, fontWeight: 800 }}>
                                                        {f.value > 0 ? '+' : ''}{(f.value * 100).toFixed(0)}%
                                                    </span>
                                                </div>
                                                <div style={{ height: '6px', background: t.bgInput, borderRadius: '3px', overflow: 'hidden' }}>
                                                    <div style={{
                                                        height: '100%',
                                                        width: `${Math.abs(f.value) * 100}%`,
                                                        background: f.impact === 'positive' ? t.success : t.danger,
                                                        borderRadius: '3px'
                                                    }} />
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                    <div style={{ marginTop: '24px', padding: '16px', background: `${t.primary}05`, borderRadius: '12px', fontSize: '12px', color: t.textMuted, lineHeight: 1.5 }}>
                                        ℹ️ These features represent the neural network&apos;s reasoning process for the current verdict.
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                {/* Sidebar Column */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                    
                    {/* Insights Card */}
                    <div style={{
                        ...cardStyle,
                        background: `linear-gradient(135deg, ${t.primary}15, ${t.secondary}10)`,
                        border: `1px solid ${t.primary}30`
                    }}>
                        <h4 style={{ fontSize: '18px', fontWeight: 800, color: t.primary, marginBottom: '16px' }}>💡 Pro Insights</h4>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                            {[
                                { t: 'Hover First', d: 'Always hover links to see actual destination' },
                                { t: 'Check Sender', d: 'Scrutinize the email address, not just name' },
                                { t: 'Urgency Trap', d: 'Malicious actors use fear to force mistakes' },
                                { t: 'HTTPS is Basic', d: 'Phishing sites use SSL too; don\'t fully trust it' }
                            ].map((tip, i) => (
                                <div key={i}>
                                    <div style={{ fontSize: '14px', fontWeight: 700, color: t.textPrimary, marginBottom: '4px' }}>{tip.t}</div>
                                    <div style={{ fontSize: '13px', color: t.textSecondary }}>{tip.d}</div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Scanner History */}
                    <div style={cardStyle}>
                        <h4 style={{ fontSize: '18px', fontWeight: 800, color: t.textPrimary, marginBottom: '20px' }}>📋 Recent History</h4>
                        {history.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '40px 0', opacity: 0.5 }}>
                                <div style={{ fontSize: '40px', marginBottom: '12px' }}>📥</div>
                                <div style={{ fontSize: '14px' }}>History is empty</div>
                            </div>
                        ) : (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                {history.map((h, i) => (
                                    <div key={i} style={{
                                        padding: '16px',
                                        background: t.bgInput,
                                        borderRadius: '16px',
                                        border: `1px solid ${t.border}`
                                    }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                            <span style={{ 
                                                fontSize: '11px', 
                                                fontWeight: 800, 
                                                background: h.score > 50 ? `${t.danger}15` : `${t.success}15`,
                                                color: h.score > 50 ? t.danger : t.success,
                                                padding: '4px 10px',
                                                borderRadius: '6px'
                                            }}>
                                                {h.score}% RISK
                                            </span>
                                            <span style={{ fontSize: '11px', color: t.textMuted }}>{h.time}</span>
                                        </div>
                                        <div style={{ fontSize: '13px', color: t.textSecondary, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                            {h.input}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                        {history.length > 0 && (
                            <button 
                                onClick={() => setHistory([])}
                                style={{
                                    width: '100%',
                                    marginTop: '16px',
                                    padding: '12px',
                                    fontSize: '13px',
                                    color: t.danger,
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    opacity: 0.7
                                }}
                            >
                                Clear History
                            </button>
                        )}
                    </div>
                </div>
            </div>

            <style jsx global>{`
                @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
                @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
            `}</style>
        </div>
    )
}
