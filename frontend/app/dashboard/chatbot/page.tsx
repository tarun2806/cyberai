"use client"
import React, { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { apiPost } from '@/lib/api'
import { useToast } from '@/contexts/ToastContext'
import { Bot, User, SendHorizonal, Loader2, MessageSquare } from 'lucide-react'
import { cn } from '@/lib/utils'

interface Message {
    id: string
    role: 'user' | 'assistant'
    content: string
    timestamp: Date
}

export const dynamic = 'force-dynamic'

const quickQuestions = [
    'What is a DDoS attack?',
    'How do I detect phishing emails?',
    'Explain zero-day vulnerabilities',
    'What is network anomaly detection?'
]

export default function ChatbotPage() {
    const { error: showError } = useToast()

    const [messages, setMessages] = useState<Message[]>([
        {
            id: '1',
            role: 'assistant',
            content: "CyberAI assistant online. I provide static threat analysis, security documentation, and expert-rule-based insights. How can I help?",
            timestamp: new Date()
        }
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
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
                content: 'I encountered an error. Please try again or rephrase your question.',
                timestamp: new Date()
            }
            setMessages(prev => [...prev, errorMessage])
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="flex flex-col" style={{ height: 'calc(100vh - 120px)', minHeight: '480px' }}>
            {/* Header */}
            <div className="mb-5">
                <p className="eyebrow mb-2">Intelligence · assistant</p>
                <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                    <span className="w-10 h-10 rounded-xl bg-accent/[0.08] border border-accent/20 flex items-center justify-center">
                        <MessageSquare className="w-5 h-5 text-accent" strokeWidth={1.8} />
                    </span>
                    Security Assistant
                </h1>
                <p className="text-[13px] text-ink-500 mt-2.5">
                    Static intelligence assistance for cybersecurity queries and threat analysis.
                </p>
            </div>

            {/* Chat container */}
            <div className="panel flex-1 flex flex-col overflow-hidden relative">
                <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-accent/[0.05] blur-[90px] pointer-events-none" />

                {/* Messages */}
                <div className="flex-1 overflow-y-auto scrollbar-thin p-5 md:p-6 flex flex-col gap-5 relative z-10">
                    <AnimatePresence>
                        {messages.map((message) => {
                            const isUser = message.role === 'user'
                            return (
                                <motion.div
                                    key={message.id}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
                                    className={cn('flex gap-3', isUser ? 'justify-end' : 'justify-start')}
                                >
                                    {!isUser && (
                                        <div className="w-9 h-9 rounded-xl bg-accent/10 border border-accent/25 flex items-center justify-center shrink-0">
                                            <Bot className="w-4 h-4 text-accent" />
                                        </div>
                                    )}
                                    <div className={cn(
                                        'max-w-[75%] px-4 py-3 rounded-2xl border',
                                        isUser
                                            ? 'bg-accent/[0.08] border-accent/20 rounded-tr-md'
                                            : 'bg-white/[0.03] border-line rounded-tl-md'
                                    )}>
                                        <p className="text-[13px] text-ink-100 leading-relaxed whitespace-pre-wrap">{message.content}</p>
                                        <div className={cn('mt-1.5 text-[10px] font-mono text-ink-600', isUser && 'text-right')}>
                                            {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                        </div>
                                    </div>
                                    {isUser && (
                                        <div className="w-9 h-9 rounded-xl bg-white/[0.04] border border-line flex items-center justify-center shrink-0">
                                            <User className="w-4 h-4 text-ink-400" />
                                        </div>
                                    )}
                                </motion.div>
                            )
                        })}
                    </AnimatePresence>

                    {loading && (
                        <div className="flex gap-3 justify-start">
                            <div className="w-9 h-9 rounded-xl bg-accent/10 border border-accent/25 flex items-center justify-center shrink-0">
                                <Bot className="w-4 h-4 text-accent" />
                            </div>
                            <div className="px-4 py-3.5 rounded-2xl rounded-tl-md bg-white/[0.03] border border-line flex gap-1.5 items-center">
                                {[0, 1, 2].map(i => (
                                    <div
                                        key={i}
                                        className="w-1.5 h-1.5 rounded-full bg-accent animate-bounce"
                                        style={{ animationDelay: `${i * 0.15}s` }}
                                    />
                                ))}
                            </div>
                        </div>
                    )}
                    <div ref={messagesEndRef} />
                </div>

                {/* Quick questions */}
                {messages.length === 1 && (
                    <div className="px-5 md:px-6 pb-4 relative z-10">
                        <p className="eyebrow mb-2.5">Suggested queries</p>
                        <div className="flex flex-wrap gap-2">
                            {quickQuestions.map((q, i) => (
                                <button
                                    key={i}
                                    onClick={() => setInput(q)}
                                    className="px-3.5 py-2 rounded-lg bg-white/[0.03] border border-line text-[12px] font-medium text-ink-400 hover:border-accent/40 hover:text-accent hover:bg-accent/[0.05] transition-all"
                                >
                                    {q}
                                </button>
                            ))}
                        </div>
                    </div>
                )}

                {/* Input */}
                <div className="p-4 border-t border-line-subtle bg-void/50 relative z-10">
                    <div className="flex gap-2.5">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                            placeholder="Type your security query…"
                            className="flex-1 bg-void/70 border border-line rounded-xl px-4 py-3 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
                        />
                        <button
                            onClick={handleSend}
                            disabled={!input.trim() || loading}
                            aria-label="Send message"
                            className="px-4 rounded-xl bg-accent text-void font-bold hover:bg-accent-strong transition-all disabled:opacity-40 disabled:cursor-not-allowed shadow-[0_0_16px_rgba(34,211,238,0.15)] flex items-center gap-2 text-[13px]"
                        >
                            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <><span className="hidden sm:inline">Send</span><SendHorizonal className="w-4 h-4" /></>}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
