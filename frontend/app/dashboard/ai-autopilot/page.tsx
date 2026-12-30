"use client"
import { useState, useRef, useEffect } from 'react'
import { apiPost } from '@/lib/api'
import {
    Bot,
    User,
    SendHorizonal,
    Loader2,
    ShieldCheck,
    Fish,
    Bug,
    KeyRound,
    Globe,
    Skull,
    type LucideIcon
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface Message {
    id: number
    role: 'user' | 'assistant'
    content: string
    timestamp: Date
}

const suggestedQuestions: { icon: LucideIcon; text: string }[] = [
    { icon: Fish, text: 'How do I identify phishing emails?' },
    { icon: Bug, text: 'What are signs of malware infection?' },
    { icon: KeyRound, text: 'Best practices for password security' },
    { icon: Globe, text: 'How to secure my home network?' },
    { icon: ShieldCheck, text: 'What is a zero-day exploit?' },
    { icon: Skull, text: 'How does ransomware work?' }
]

const capabilities = [
    'Threat intelligence',
    'Security best practices',
    'Incident response',
    'Vulnerability analysis'
]

export const dynamic = 'force-dynamic'

export default function AIAutopilotPage() {
    const [messages, setMessages] = useState<Message[]>([
        {
            id: 0,
            role: 'assistant',
            content: "Security assistant online. I can help with:\n\n• Phishing detection — identify suspicious emails and links\n• Malware analysis — understand threats and protection\n• Network security — harden your infrastructure\n• Password management — credential best practices\n• Incident response — steps to take when compromised\n\nAsk me anything about cybersecurity.",
            timestamp: new Date()
        }
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)
    const textareaRef = useRef<HTMLTextAreaElement>(null)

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
            const data = await apiPost<any>('/api/agent/chat', { message: messageText })

            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: data.response || "I apologize, but I couldn't process that request. Please try again.",
                timestamp: new Date()
            }])
        } catch (error) {
            console.error("Assistant request failed:", error)
            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: "The security assistant is currently unavailable. Please try again later.",
                timestamp: new Date()
            }])
        }

        setLoading(false)
        textareaRef.current?.focus()
    }

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    return (
        <div className="flex flex-col" style={{ height: 'calc(100vh - 120px)', minHeight: '480px' }}>
            {/* Header */}
            <div className="mb-5">
                <p className="eyebrow mb-2">Intelligence · assistant</p>
                <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                    <span className="w-10 h-10 rounded-xl bg-violet/[0.08] border border-violet/20 flex items-center justify-center">
                        <Bot className="w-5 h-5 text-violet" strokeWidth={1.8} />
                    </span>
                    Security Assistant
                </h1>
                <p className="text-[13px] text-ink-500 mt-2.5">
                    Cybersecurity guidance from curated intelligence and expert knowledge.
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-[1fr_300px] gap-5 flex-1 min-h-0">
                {/* Chat */}
                <div className="panel flex flex-col overflow-hidden min-h-0">
                    {/* Messages */}
                    <div className="flex-1 overflow-y-auto scrollbar-thin p-5 flex flex-col gap-5">
                        {messages.map((msg) => {
                            const isUser = msg.role === 'user'
                            return (
                                <div
                                    key={msg.id}
                                    className={cn('flex gap-3 items-start', isUser && 'flex-row-reverse')}
                                >
                                    <div className={cn(
                                        'w-9 h-9 rounded-xl flex items-center justify-center shrink-0 border',
                                        isUser
                                            ? 'bg-accent/10 border-accent/25 text-accent'
                                            : 'bg-violet/10 border-violet/25 text-violet'
                                    )}>
                                        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                                    </div>
                                    <div className={cn(
                                        'max-w-[78%] px-4 py-3 rounded-2xl border',
                                        isUser
                                            ? 'bg-accent/[0.07] border-accent/20 rounded-tr-md'
                                            : 'bg-white/[0.03] border-line rounded-tl-md'
                                    )}>
                                        <div className="text-[13px] text-ink-100 leading-relaxed whitespace-pre-wrap">
                                            {msg.content.split('**').map((part, i) => (
                                                i % 2 === 1
                                                    ? <strong key={i} className="text-accent font-semibold">{part}</strong>
                                                    : <span key={i}>{part}</span>
                                            ))}
                                        </div>
                                        <div className="mt-1.5 text-[10px] font-mono text-ink-600">
                                            {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                        </div>
                                    </div>
                                </div>
                            )
                        })}

                        {loading && (
                            <div className="flex gap-3 items-start">
                                <div className="w-9 h-9 rounded-xl bg-violet/10 border border-violet/25 flex items-center justify-center shrink-0">
                                    <Bot className="w-4 h-4 text-violet" />
                                </div>
                                <div className="px-4 py-3.5 rounded-2xl rounded-tl-md bg-white/[0.03] border border-line">
                                    <div className="flex gap-1.5">
                                        {[0, 1, 2].map(i => (
                                            <div
                                                key={i}
                                                className="w-1.5 h-1.5 rounded-full bg-violet animate-bounce"
                                                style={{ animationDelay: `${i * 0.15}s` }}
                                            />
                                        ))}
                                    </div>
                                </div>
                            </div>
                        )}

                        <div ref={messagesEndRef} />
                    </div>

                    {/* Input */}
                    <div className="p-4 border-t border-line-subtle bg-void/50">
                        <div className="flex gap-2.5 items-end">
                            <textarea
                                ref={textareaRef}
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                onKeyDown={handleKeyDown}
                                placeholder="Ask about threats, hardening, response…"
                                rows={1}
                                className="flex-1 px-4 py-3 bg-void/70 border border-line rounded-xl text-[13px] text-ink-100 placeholder:text-ink-700 resize-none focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all leading-relaxed"
                            />
                            <button
                                onClick={() => handleSend()}
                                disabled={loading || !input.trim()}
                                aria-label="Send message"
                                className="p-3 rounded-xl bg-accent text-void font-bold hover:bg-accent-strong transition-all disabled:opacity-40 disabled:cursor-not-allowed shadow-[0_0_16px_rgba(34,211,238,0.15)]"
                            >
                                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <SendHorizonal className="w-4 h-4" />}
                            </button>
                        </div>
                        <p className="mt-2 text-[10px] font-mono text-ink-700 text-center">
                            Enter to send · Shift+Enter for newline
                        </p>
                    </div>
                </div>

                {/* Sidebar */}
                <div className="flex flex-col gap-5 min-h-0 overflow-y-auto scrollbar-thin pr-1">
                    {/* Quick questions */}
                    <div className="panel p-4">
                        <h4 className="eyebrow mb-3">Quick questions</h4>
                        <div className="flex flex-col gap-1.5">
                            {suggestedQuestions.map((q, i) => (
                                <button
                                    key={i}
                                    onClick={() => handleSend(q.text)}
                                    className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg border border-line bg-white/[0.02] text-ink-400 text-[12px] text-left transition-all hover:border-accent/30 hover:bg-accent/[0.05] hover:text-ink-100"
                                >
                                    <q.icon className="w-4 h-4 text-ink-600 shrink-0" />
                                    <span className="leading-snug">{q.text}</span>
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Info */}
                    <div className="panel p-5 relative overflow-hidden">
                        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-violet/50 to-transparent" />
                        <div className="text-center">
                            <div className="w-12 h-12 mx-auto mb-3 rounded-xl bg-violet/10 border border-violet/25 flex items-center justify-center">
                                <ShieldCheck className="w-6 h-6 text-violet" />
                            </div>
                            <h4 className="text-[14px] font-semibold text-white mb-1.5">Evidence-based guidance</h4>
                            <p className="text-[12px] text-ink-500 leading-relaxed">
                                Instant, curated answers on threats, hardening, and response procedures.
                            </p>
                        </div>
                    </div>

                    {/* Capabilities */}
                    <div className="panel p-4">
                        <h4 className="eyebrow mb-3">Capabilities</h4>
                        <div className="flex flex-col gap-2">
                            {capabilities.map((cap) => (
                                <div key={cap} className="flex items-center gap-2.5 text-[12px] text-ink-300">
                                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                                    {cap}
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
