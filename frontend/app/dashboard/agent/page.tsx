"use client"
import { useState, useRef, useEffect } from 'react'
import { authFetch } from '@/lib/api'
import { Bot, User, SendHorizonal, Loader2, Hexagon } from 'lucide-react'
import { cn } from '@/lib/utils'

export const dynamic = 'force-dynamic'

export default function AgentPage() {
    const [messages, setMessages] = useState([
        { role: 'agent', content: 'Verified Agent Online. Monitoring systems. How can I assist?' }
    ])
    const [input, setInput] = useState('')
    const [sending, setSending] = useState(false)
    const msgsEndRef = useRef<HTMLDivElement>(null)

    const handleSend = async () => {
        if (!input.trim() || sending) return

        const userMsg = { role: 'user', content: input }
        setMessages(prev => [...prev, userMsg])
        const currentInput = input
        setInput('')
        setSending(true)

        try {
            const response = await authFetch('/api/agent/ask', {
                method: 'POST',
                body: JSON.stringify({ context: currentInput })
            })

            const data = await response.json()
            const reply = `Action: ${data.action}\nReasoning: ${data.reasoning}\nRecommendation: ${data.recommendation}`

            setMessages(prev => [...prev, { role: 'agent', content: reply }])
        } catch {
            setMessages(prev => [...prev, { role: 'agent', content: 'Connection to AI Agent core failed.' }])
        } finally {
            setSending(false)
        }
    }

    useEffect(() => {
        msgsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    return (
        <div className="max-w-3xl mx-auto flex flex-col" style={{ height: 'calc(100vh - 120px)', minHeight: '480px' }}>
            <div className="mb-5">
                <p className="eyebrow mb-2">Autonomous response</p>
                <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                    <span className="w-10 h-10 rounded-xl bg-violet/[0.08] border border-violet/20 flex items-center justify-center">
                        <Hexagon className="w-5 h-5 text-violet" strokeWidth={1.8} />
                    </span>
                    AI Security Agent
                </h1>
                <p className="text-[13px] text-ink-500 mt-2.5">
                    Direct policy engine — request scans, containment, or analysis.
                </p>
            </div>

            <div className="panel flex-1 flex flex-col overflow-hidden min-h-0">
                {/* Messages */}
                <div className="flex-1 overflow-y-auto scrollbar-thin p-5 flex flex-col gap-4">
                    {messages.map((msg, i) => {
                        const isUser = msg.role === 'user'
                        return (
                            <div key={i} className={cn('flex gap-3', isUser ? 'justify-end' : 'justify-start')}>
                                {!isUser && (
                                    <div className="w-8 h-8 rounded-lg bg-violet/10 border border-violet/25 flex items-center justify-center shrink-0">
                                        <Bot className="w-4 h-4 text-violet" />
                                    </div>
                                )}
                                <div className={cn(
                                    'max-w-[75%] px-4 py-3 rounded-2xl border text-[13px] leading-relaxed whitespace-pre-wrap',
                                    isUser
                                        ? 'bg-accent/[0.08] border-accent/20 rounded-tr-md text-ink-100'
                                        : 'bg-white/[0.03] border-line rounded-tl-md text-ink-200'
                                )}>
                                    {msg.content}
                                    <div className={cn('mt-1.5 text-[10px] font-mono uppercase tracking-wider', isUser ? 'text-accent/70 text-right' : 'text-ink-600 text-left')}>
                                        {isUser ? 'Operator' : 'Agent core'}
                                    </div>
                                </div>
                                {isUser && (
                                    <div className="w-8 h-8 rounded-lg bg-white/[0.04] border border-line flex items-center justify-center shrink-0">
                                        <User className="w-4 h-4 text-ink-400" />
                                    </div>
                                )}
                            </div>
                        )
                    })}
                    {sending && (
                        <div className="flex gap-3 justify-start">
                            <div className="w-8 h-8 rounded-lg bg-violet/10 border border-violet/25 flex items-center justify-center shrink-0">
                                <Loader2 className="w-4 h-4 text-violet animate-spin" />
                            </div>
                        </div>
                    )}
                    <div ref={msgsEndRef} />
                </div>

                {/* Input */}
                <div className="p-4 border-t border-line-subtle bg-void/50">
                    <div className="flex gap-2.5">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                            placeholder="Ask the agent to scan, block, or analyse…"
                            className="flex-1 bg-void/70 border border-line rounded-xl px-4 py-3 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-violet/50 focus:ring-2 focus:ring-violet/15 transition-all"
                        />
                        <button
                            onClick={handleSend}
                            disabled={!input.trim() || sending}
                            aria-label="Send to agent"
                            className="px-4 rounded-xl bg-violet text-void font-bold text-[13px] hover:brightness-110 transition-all disabled:opacity-40 flex items-center gap-2 shadow-[0_0_16px_rgba(129,140,248,0.2)]"
                        >
                            <SendHorizonal className="w-4 h-4" />
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
