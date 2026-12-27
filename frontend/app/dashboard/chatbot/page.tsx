"use client"
import React, { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { apiPost } from '@/lib/api'
import { useToast } from '@/contexts/ToastContext'

interface Message {
    id: string
    role: 'user' | 'assistant'
    content: string
    timestamp: Date
}

export const dynamic = 'force-dynamic'

export default function ChatbotPage() {
    const { theme } = useTheme()
    const t = themes[theme]
    const { error: showError } = useToast()
    
    const [messages, setMessages] = useState<Message[]>([
        {
            id: '1',
            role: 'assistant',
            content: 'Hello! I\'m your CyberAI Security Assistant. I can help you with static threat analysis, security documentation, and provide insights based on our expert rules and models. How can I assist you today?',
            timestamp: new Date()
        }
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    const handleSend = async () => {
        if (!input.trim() || loading) return

        const userMessage: Message = {
            id: Date.now().toString(),
            role: 'user',
            content: input,
            timestamp: new Date()
        }

        setMessages(prev => [...prev, userMessage])
        const currentInput = input
        setInput('')
        setLoading(true)

        try {
            const response = await apiPost<{ response: string; answer?: string }>('/api/agent/chat', {
                message: currentInput,
                context: { topic: 'cybersecurity' }
            })

            const assistantMessage: Message = {
                id: (Date.now() + 1).toString(),
                role: 'assistant',
                content: response.response || response.answer || 'I apologize, but I couldn\'t process your request. Please try again.',
                timestamp: new Date()
            }

            setMessages(prev => [...prev, assistantMessage])
        } catch (err) {
            const error = err as Error
            showError(error.message || 'Failed to get response from AI assistant')
            const errorMessage: Message = {
                id: (Date.now() + 1).toString(),
                role: 'assistant',
                content: 'I apologize, but I encountered an error. Please try again or rephrase your question.',
                timestamp: new Date()
            }
            setMessages(prev => [...prev, errorMessage])
        } finally {
            setLoading(false)
        }
    }

    const quickQuestions = [
        'What is a DDoS attack?',
        'How do I detect phishing emails?',
        'Explain zero-day vulnerabilities',
        'What is network anomaly detection?'
    ]

    return (
        <div style={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
            {/* Header */}
            <div style={{ marginBottom: '24px' }}>
                <h1 style={{
                    fontSize: '32px',
                    fontWeight: 800,
                    margin: 0,
                    backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary})`,
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    backgroundClip: 'text',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px'
                }}>
                    🛡️ Security Assistant
                </h1>
                <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                    Static intelligence assistance for cybersecurity queries and threat analysis
                </p>
            </div>

            {/* Chat Container */}
            <div style={{
                flex: 1,
                display: 'flex',
                background: t.bgCard,
                borderRadius: '24px',
                border: `1px solid ${t.border}`,
                overflow: 'hidden',
                position: 'relative'
            }}>
                {/* Background Decoration */}
                <div style={{
                    position: 'absolute',
                    top: '-10%',
                    right: '-5%',
                    width: '300px',
                    height: '300px',
                    background: `radial-gradient(circle, ${t.primary}10 0%, transparent 70%)`,
                    filter: 'blur(40px)',
                    zIndex: 0
                }} />

                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', position: 'relative', zIndex: 1 }}>
                    {/* Messages Area */}
                    <div style={{
                        flex: 1,
                        overflowY: 'auto',
                        padding: '32px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '24px'
                    }} className="scrollbar-hide">
                        <AnimatePresence>
                            {messages.map((message) => (
                                <motion.div
                                    key={message.id}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    style={{
                                        display: 'flex',
                                        gap: '16px',
                                        justifyContent: message.role === 'user' ? 'flex-end' : 'flex-start'
                                    }}
                                >
                                    {message.role === 'assistant' && (
                                        <div style={{
                                            width: '40px',
                                            height: '40px',
                                            borderRadius: '12px',
                                            background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            fontSize: '20px',
                                            flexShrink: 0,
                                            boxShadow: theme === 'dark' ? `0 4px 12px ${t.primary}40` : 'none'
                                        }}>
                                            🤖
                                        </div>
                                    )}
                                    <div style={{
                                        maxWidth: '70%',
                                        padding: '16px 20px',
                                        borderRadius: '20px',
                                        background: message.role === 'user'
                                            ? `linear-gradient(135deg, ${t.primary}, ${t.secondary})`
                                            : t.bgInput,
                                        border: message.role === 'assistant' ? `1px solid ${t.border}` : 'none',
                                        color: message.role === 'user' ? 'white' : t.textPrimary,
                                        boxShadow: message.role === 'user' && theme === 'dark' ? `0 4px 15px ${t.primary}30` : 'none',
                                        position: 'relative'
                                    }}>
                                        <p style={{
                                            fontSize: '15px',
                                            lineHeight: 1.6,
                                            margin: 0,
                                            whiteSpace: 'pre-wrap'
                                        }}>{message.content}</p>
                                        <div style={{
                                            fontSize: '10px',
                                            marginTop: '8px',
                                            opacity: 0.6,
                                            textAlign: message.role === 'user' ? 'right' : 'left'
                                        }}>
                                            {message.timestamp.toLocaleTimeString()}
                                        </div>
                                    </div>
                                    {message.role === 'user' && (
                                        <div style={{
                                            width: '40px',
                                            height: '40px',
                                            borderRadius: '12px',
                                            background: t.bgInput,
                                            border: `1px solid ${t.border}`,
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            fontSize: '20px',
                                            flexShrink: 0
                                        }}>
                                            👤
                                        </div>
                                    )}
                                </motion.div>
                            ))}
                        </AnimatePresence>
                        {loading && (
                            <div style={{ display: 'flex', gap: '16px', justifyContent: 'flex-start' }}>
                                <div style={{
                                    width: '40px',
                                    height: '40px',
                                    borderRadius: '12px',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '20px',
                                    animation: 'pulse 1.5s infinite'
                                }}>
                                    🤖
                                </div>
                                <div style={{
                                    padding: '16px 20px',
                                    borderRadius: '20px',
                                    background: t.bgInput,
                                    border: `1px solid ${t.border}`,
                                    display: 'flex',
                                    gap: '4px'
                                }}>
                                    <div className="dot" style={{ width: '8px', height: '8px', background: t.primary, borderRadius: '50%', animation: 'bounce 1s infinite' }} />
                                    <div className="dot" style={{ width: '8px', height: '8px', background: t.primary, borderRadius: '50%', animation: 'bounce 1s infinite 0.2s' }} />
                                    <div className="dot" style={{ width: '8px', height: '8px', background: t.primary, borderRadius: '50%', animation: 'bounce 1s infinite 0.4s' }} />
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {/* Quick Questions */}
                    {messages.length === 1 && (
                        <div style={{ padding: '0 32px 24px 32px' }}>
                            <p style={{ fontSize: '12px', color: t.textMuted, marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '1px' }}>
                                Suggested Queries
                            </p>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
                                {quickQuestions.map((q, i) => (
                                    <button
                                        key={i}
                                        onClick={() => setInput(q)}
                                        style={{
                                            padding: '10px 18px',
                                            background: t.bgInput,
                                            border: `1px solid ${t.border}`,
                                            borderRadius: '12px',
                                            color: t.textSecondary,
                                            fontSize: '13px',
                                            fontWeight: 500,
                                            cursor: 'pointer',
                                            transition: 'all 0.2s'
                                        }}
                                        onMouseEnter={(e) => {
                                            e.currentTarget.style.borderColor = t.primary
                                            e.currentTarget.style.color = t.primary
                                        }}
                                        onMouseLeave={(e) => {
                                            e.currentTarget.style.borderColor = t.border
                                            e.currentTarget.style.color = t.textSecondary
                                        }}
                                    >
                                        {q}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Input Area */}
                    <div style={{
                        padding: '24px 32px',
                        borderTop: `1px solid ${t.border}`,
                        background: `${t.bgCard}50`,
                        backdropFilter: 'blur(5px)'
                    }}>
                        <div style={{ display: 'flex', gap: '16px' }}>
                            <input
                                type="text"
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                                placeholder="Type your security query here..."
                                style={{
                                    flex: 1,
                                    background: t.bgInput,
                                    border: `2px solid ${t.border}`,
                                    borderRadius: '16px',
                                    padding: '16px 24px',
                                    color: t.textPrimary,
                                    fontSize: '15px',
                                    outline: 'none',
                                    transition: 'all 0.2s'
                                }}
                                onFocus={(e) => e.currentTarget.style.borderColor = t.primary}
                                onBlur={(e) => e.currentTarget.style.borderColor = t.border}
                            />
                            <button
                                onClick={handleSend}
                                disabled={!input.trim() || loading}
                                style={{
                                    padding: '0 32px',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '16px',
                                    fontSize: '16px',
                                    fontWeight: 700,
                                    cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
                                    opacity: loading || !input.trim() ? 0.6 : 1,
                                    transition: 'all 0.3s',
                                    boxShadow: theme === 'dark' ? `0 8px 24px ${t.primary}40` : 'none'
                                }}
                            >
                                {loading ? '...' : 'SEND →'}
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <style jsx global>{`
                @keyframes bounce {
                    0%, 100% { transform: translateY(0); }
                    50% { transform: translateY(-5px); }
                }
                @keyframes pulse {
                    0%, 100% { opacity: 1; transform: scale(1); }
                    50% { opacity: 0.7; transform: scale(0.95); }
                }
                .scrollbar-hide::-webkit-scrollbar {
                    display: none;
                }
                .scrollbar-hide {
                    -ms-overflow-style: none;
                    scrollbar-width: none;
                }
            `}</style>
        </div>
    )
}
