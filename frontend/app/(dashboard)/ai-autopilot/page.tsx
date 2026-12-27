"use client"
import { useState, useRef, useEffect } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { API_BASE_URL } from '@/lib/config'

interface Message {
    id: number
    role: 'user' | 'assistant'
    content: string
    timestamp: Date
}

const suggestedQuestions = [
    { icon: '🎣', text: 'How do I identify phishing emails?' },
    { icon: '🦠', text: 'What are signs of malware infection?' },
    { icon: '🔐', text: 'Best practices for password security' },
    { icon: '🌐', text: 'How to secure my home network?' },
    { icon: '🛡️', text: 'What is a zero-day exploit?' },
    { icon: '💻', text: 'How does ransomware work?' }
]

export default function AIAutopilotPage() {
    const { theme } = useTheme()
    const t = themes[theme]

    const [messages, setMessages] = useState<Message[]>([
        {
            id: 0,
            role: 'assistant',
            content: "👋 Hello! I'm your AI Security Assistant. I can help you with:\n\n• **Phishing Detection** - Identify suspicious emails and links\n• **Malware Analysis** - Understand threats and protection\n• **Network Security** - Secure your infrastructure\n• **Password Management** - Best practices for credentials\n• **Incident Response** - Steps to take when compromised\n\nAsk me anything about cybersecurity!",
            timestamp: new Date()
        }
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    const handleSend = async (text?: string) => {
        const messageText = text || input
        if (!messageText.trim() || loading) return

        const userMessage: Message = {
            id: Date.now(),
            role: 'user',
            content: messageText,
            timestamp: new Date()
        }

        setMessages(prev => [...prev, userMessage])
        setInput('')
        setLoading(true)

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/agent/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: messageText })
            })

            const data = await response.json()

            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: data.response || "I apologize, but I couldn't process that request. Please try again.",
                timestamp: new Date()
            }])
        } catch (error) {
            // Fallback response
            const fallbackResponses: { [key: string]: string } = {
                phishing: "🎣 **Phishing Detection Tips:**\n\n1. **Check the sender's email** - Look for misspellings or suspicious domains\n2. **Hover over links** - Verify URLs before clicking\n3. **Look for urgency** - Scammers create false urgency\n4. **Check for generic greetings** - Legitimate companies use your name\n5. **Report suspicious emails** - Use your email's report feature\n\n⚠️ When in doubt, contact the company directly through official channels.",
                malware: "🦠 **Malware Protection Guide:**\n\n1. **Keep software updated** - Install security patches promptly\n2. **Use antivirus** - Keep real-time protection enabled\n3. **Be cautious with downloads** - Only download from trusted sources\n4. **Backup regularly** - Protect against ransomware\n5. **Use strong passwords** - Prevent unauthorized access\n\n🛡️ If infected: Disconnect from network, run full scan, change passwords.",
                password: "🔐 **Password Security Best Practices:**\n\n1. **Use 12+ characters** - Longer is stronger\n2. **Mix character types** - Upper, lower, numbers, symbols\n3. **Unique passwords** - Never reuse across sites\n4. **Use a password manager** - Bitwarden, 1Password, LastPass\n5. **Enable 2FA** - Add extra layer of security\n\n💡 Example strong password: `Tr0ub4dor&3#Horse!`",
                network: "🌐 **Network Security Essentials:**\n\n1. **Change default router password** - Use strong, unique credentials\n2. **Enable WPA3 encryption** - Or WPA2 at minimum\n3. **Update firmware** - Keep router software current\n4. **Use a firewall** - Block unauthorized connections\n5. **Segment your network** - Separate IoT from main devices\n\n🔍 Regular security audits help identify vulnerabilities.",
                default: "💡 I'm here to help with cybersecurity questions! I can assist with:\n\n• Phishing detection and prevention\n• Malware analysis and protection\n• Network security best practices\n• Password and authentication security\n• Incident response procedures\n\nPlease ask a specific question and I'll provide detailed guidance!"
            }

            const lowerText = messageText.toLowerCase()
            let response = fallbackResponses.default
            if (lowerText.includes('phishing')) response = fallbackResponses.phishing
            else if (lowerText.includes('malware') || lowerText.includes('virus')) response = fallbackResponses.malware
            else if (lowerText.includes('password')) response = fallbackResponses.password
            else if (lowerText.includes('network')) response = fallbackResponses.network

            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: response,
                timestamp: new Date()
            }])
        }

        setLoading(false)
    }

    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '20px',
        border: `1px solid ${t.border}`,
        padding: '24px'
    }

    return (
        <div style={{ height: 'calc(100vh - 64px)', display: 'flex', flexDirection: 'column' }}>
            {/* Header */}
            <div style={{ marginBottom: '24px' }}>
                <h1 style={{
                    fontSize: '32px',
                    fontWeight: 800,
                    margin: 0,
                    backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary}, ${t.secondary})`,
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    backgroundClip: 'text',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px'
                }}>
                    🤖 AI Security Copilot
                </h1>
                <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                    Your intelligent cybersecurity assistant powered by AI
                </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: '24px', flex: 1, minHeight: 0 }}>
                {/* Chat Area */}
                <div style={{
                    ...cardStyle,
                    display: 'flex',
                    flexDirection: 'column',
                    padding: 0,
                    overflow: 'hidden'
                }}>
                    {/* Messages */}
                    <div style={{
                        flex: 1,
                        overflowY: 'auto',
                        padding: '24px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '20px'
                    }}>
                        {messages.map((msg) => (
                            <div
                                key={msg.id}
                                style={{
                                    display: 'flex',
                                    flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                                    gap: '12px',
                                    alignItems: 'flex-start'
                                }}
                            >
                                <div style={{
                                    width: '40px',
                                    height: '40px',
                                    borderRadius: '12px',
                                    background: msg.role === 'user'
                                        ? `linear-gradient(135deg, ${t.primary}, ${t.secondary})`
                                        : `linear-gradient(135deg, ${t.secondary}, ${t.accent})`,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '18px',
                                    flexShrink: 0
                                }}>
                                    {msg.role === 'user' ? '👤' : '🤖'}
                                </div>
                                <div style={{
                                    maxWidth: '75%',
                                    padding: '16px 20px',
                                    borderRadius: msg.role === 'user' ? '20px 20px 4px 20px' : '20px 20px 20px 4px',
                                    background: msg.role === 'user'
                                        ? `linear-gradient(135deg, ${t.primary}30, ${t.secondary}20)`
                                        : t.bgInput,
                                    border: `1px solid ${msg.role === 'user' ? t.primary + '30' : t.border}`
                                }}>
                                    <div style={{
                                        color: t.textPrimary,
                                        fontSize: '14px',
                                        lineHeight: 1.7,
                                        whiteSpace: 'pre-wrap'
                                    }}>
                                        {msg.content.split('**').map((part, i) => (
                                            i % 2 === 1
                                                ? <strong key={i} style={{ color: t.primary }}>{part}</strong>
                                                : <span key={i}>{part}</span>
                                        ))}
                                    </div>
                                    <div style={{
                                        marginTop: '8px',
                                        fontSize: '11px',
                                        color: t.textMuted
                                    }}>
                                        {msg.timestamp.toLocaleTimeString()}
                                    </div>
                                </div>
                            </div>
                        ))}

                        {loading && (
                            <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
                                <div style={{
                                    width: '40px',
                                    height: '40px',
                                    borderRadius: '12px',
                                    background: `linear-gradient(135deg, ${t.secondary}, ${t.accent})`,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '18px'
                                }}>
                                    🤖
                                </div>
                                <div style={{
                                    padding: '16px 20px',
                                    borderRadius: '20px 20px 20px 4px',
                                    background: t.bgInput,
                                    border: `1px solid ${t.border}`
                                }}>
                                    <div style={{ display: 'flex', gap: '6px' }}>
                                        {[0, 1, 2].map(i => (
                                            <div key={i} style={{
                                                width: '8px',
                                                height: '8px',
                                                borderRadius: '50%',
                                                background: t.primary,
                                                animation: `bounce 1.4s infinite ease-in-out both`,
                                                animationDelay: `${i * 0.16}s`
                                            }} />
                                        ))}
                                    </div>
                                </div>
                            </div>
                        )}

                        <div ref={messagesEndRef} />
                    </div>

                    {/* Input Area */}
                    <div style={{
                        padding: '20px 24px',
                        borderTop: `1px solid ${t.border}`,
                        background: t.bgInput
                    }}>
                        <div style={{
                            display: 'flex',
                            gap: '12px',
                            alignItems: 'flex-end'
                        }}>
                            <textarea
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                onKeyPress={handleKeyPress}
                                placeholder="Ask me anything about cybersecurity..."
                                rows={1}
                                style={{
                                    flex: 1,
                                    padding: '14px 18px',
                                    background: theme === 'dark' ? 'rgba(0,0,0,0.3)' : 'white',
                                    border: `1px solid ${t.border}`,
                                    borderRadius: '14px',
                                    color: t.textPrimary,
                                    fontSize: '14px',
                                    resize: 'none',
                                    outline: 'none',
                                    transition: 'border-color 0.2s'
                                }}
                            />
                            <button
                                onClick={() => handleSend()}
                                disabled={loading || !input.trim()}
                                style={{
                                    padding: '14px 24px',
                                    borderRadius: '14px',
                                    border: 'none',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    color: 'white',
                                    fontSize: '14px',
                                    fontWeight: 700,
                                    cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
                                    opacity: loading || !input.trim() ? 0.5 : 1,
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '8px'
                                }}
                            >
                                {loading ? '...' : '📤 Send'}
                            </button>
                        </div>
                    </div>
                </div>

                {/* Sidebar */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                    {/* Quick Questions */}
                    <div style={cardStyle}>
                        <h4 style={{ color: t.textPrimary, fontSize: '16px', fontWeight: 700, marginBottom: '16px' }}>
                            ⚡ Quick Questions
                        </h4>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {suggestedQuestions.map((q, i) => (
                                <button
                                    key={i}
                                    onClick={() => handleSend(q.text)}
                                    style={{
                                        padding: '12px 14px',
                                        borderRadius: '10px',
                                        border: `1px solid ${t.border}`,
                                        background: t.bgInput,
                                        color: t.textSecondary,
                                        fontSize: '13px',
                                        cursor: 'pointer',
                                        textAlign: 'left',
                                        transition: 'all 0.2s',
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '10px'
                                    }}
                                    onMouseEnter={(e) => {
                                        e.currentTarget.style.borderColor = t.primary
                                        e.currentTarget.style.background = `${t.primary}10`
                                    }}
                                    onMouseLeave={(e) => {
                                        e.currentTarget.style.borderColor = t.border
                                        e.currentTarget.style.background = t.bgInput
                                    }}
                                >
                                    <span style={{ fontSize: '18px' }}>{q.icon}</span>
                                    {q.text}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* AI Info */}
                    <div style={{
                        ...cardStyle,
                        background: `linear-gradient(135deg, ${t.secondary}10, ${t.accent}10)`,
                        border: `1px solid ${t.secondary}30`
                    }}>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ fontSize: '48px', marginBottom: '12px' }}>🧠</div>
                            <h4 style={{ color: t.textPrimary, fontSize: '16px', fontWeight: 700, marginBottom: '8px' }}>
                                AI-Powered Analysis
                            </h4>
                            <p style={{ color: t.textMuted, fontSize: '13px', lineHeight: 1.6 }}>
                                Get instant expert advice on cybersecurity topics, threat analysis, and best practices.
                            </p>
                        </div>
                    </div>

                    {/* Capabilities */}
                    <div style={cardStyle}>
                        <h4 style={{ color: t.textPrimary, fontSize: '16px', fontWeight: 700, marginBottom: '12px' }}>
                            💪 Capabilities
                        </h4>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {[
                                'Threat Intelligence',
                                'Security Best Practices',
                                'Incident Response',
                                'Vulnerability Analysis'
                            ].map((cap, i) => (
                                <div key={i} style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '10px',
                                    fontSize: '13px',
                                    color: t.textSecondary
                                }}>
                                    <span style={{ color: t.success }}>✓</span>
                                    {cap}
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>

            <style jsx global>{`
                @keyframes bounce {
                    0%, 80%, 100% { transform: scale(0); }
                    40% { transform: scale(1); }
                }
            `}</style>
        </div>
    )
}
