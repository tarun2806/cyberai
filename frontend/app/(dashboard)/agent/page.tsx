"use client"
import { useState, useRef, useEffect } from 'react'
import { API_BASE_URL } from '@/lib/config'

export default function AgentPage() {
    const [messages, setMessages] = useState([
        { role: 'agent', content: 'Verified Agent Online. I am monitoring your systems. How can I assist you today?' }
    ])
    const [input, setInput] = useState('')
    const msgsEndRef = useRef<HTMLDivElement>(null)

    const handleSend = async () => {
        if (!input.trim()) return

        // Add user message
        const userMsg = { role: 'user', content: input }
        setMessages(prev => [...prev, userMsg])
        const currentInput = input
        setInput('')

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/agent/ask`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ context: currentInput })
            })

            const data = await response.json()
            // Compose the agent's response
            const reply = `Action: ${data.action}\nReasoning: ${data.reasoning}\nRecommendation: ${data.recommendation}`

            setMessages(prev => [...prev, { role: 'agent', content: reply }])
        } catch (e) {
            setMessages(prev => [...prev, { role: 'agent', content: 'Connection to AI Agent core failed.' }])
        }
    }

    useEffect(() => {
        msgsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    return (
        <div className="max-w-4xl mx-auto h-[calc(100vh-100px)] flex flex-col">
            <h2 className="text-3xl font-bold mb-6 text-white flex items-center gap-3">
                <span className="text-purple-500">◈</span> AI Security Agent
            </h2>

            <div className="flex-1 glass-panel flex flex-col overflow-hidden relative">
                <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-[#00f2ff] via-purple-500 to-[#00f2ff] animate-pulse"></div>

                {/* Chat Area */}
                <div className="flex-1 overflow-y-auto p-6 space-y-6">
                    {messages.map((msg, i) => (
                        <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                            <div className={`max-w-[70%] p-4 rounded-xl ${msg.role === 'user' ? 'bg-[#00f2ff]/10 border border-[#00f2ff]/30 text-white rounded-tr-none' : 'bg-white/5 border border-white/10 text-gray-200 rounded-tl-none'}`}>
                                <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                                <div className={`text-[10px] mt-2 opacity-50 uppercase ${msg.role === 'user' ? 'text-right' : 'text-left'}`}>
                                    {msg.role === 'user' ? 'You' : 'Agent Core'}
                                </div>
                            </div>
                        </div>
                    ))}
                    <div ref={msgsEndRef}></div>
                </div>

                {/* Input Area */}
                <div className="p-4 border-t border-white/10 bg-black/20">
                    <div className="flex gap-4">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                            placeholder="Ask the agent to scan, block, or analyze..."
                            className="flex-1 bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-purple-500 transition-colors"
                        />
                        <button
                            onClick={handleSend}
                            className="glass-button bg-purple-600/20 border-purple-500/50 text-purple-400 hover:bg-purple-600/30"
                        >
                            SEND
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
