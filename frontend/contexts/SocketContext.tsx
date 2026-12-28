"use client"

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react'
import { WS_BASE_URL } from '@/lib/config'
import { auth } from '@/lib/firebase'
import { useToast } from '@/contexts/ToastContext'
import { useTenant } from '@/contexts/TenantContext'

export type ConnectionState = 'connected' | 'connecting' | 'disconnected'

interface SocketContextType {
    isConnected: boolean
    connectionState: ConnectionState
    lastEvent: any | null
    stream: any[]
    lastIncidentEvent: any | null
    onIncidentEvent: (callback: (event: any) => void) => void
    removeIncidentEventListener: (callback: (event: any) => void) => void
}

const SocketContext = createContext<SocketContextType | undefined>(undefined)

export const SocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const { activeTenant, tenantEpoch } = useTenant()
    const [isConnected, setIsConnected] = useState(false)
    const [connectionState, setConnectionState] = useState<ConnectionState>('disconnected')
    const [lastEvent, setLastEvent] = useState<any | null>(null)
    const [stream, setStream] = useState<any[]>([])
    const [lastIncidentEvent, setLastIncidentEvent] = useState<any | null>(null)
    const incidentEventListenersRef = useRef<Set<(event: any) => void>>(new Set())
    const seenEventIdsRef = useRef<Set<string>>(new Set())
    const reconnectAttemptRef = useRef(0)
    const { success: showToastSuccess } = useToast()
    const socketRef = useRef<WebSocket | null>(null)
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
    const activeTenantIdRef = useRef<string | null>(null)

    activeTenantIdRef.current = activeTenant?.tenant_id ?? null

    const clearStreamState = useCallback(() => {
        setLastEvent(null)
        setStream([])
        setLastIncidentEvent(null)
        seenEventIdsRef.current.clear()
    }, [])

    const connect = useCallback(async () => {
        if (socketRef.current?.readyState === WebSocket.OPEN) return

        try {
            const user = auth?.currentUser
            if (!user) {
                setConnectionState('disconnected')
                return
            }

            setConnectionState('connecting')
            const token = await user.getIdToken()
            const currentTid = activeTenantIdRef.current
            const wsUrl = currentTid
                ? `${WS_BASE_URL}/ws/threat-stream?tenant_id=${encodeURIComponent(currentTid)}`
                : `${WS_BASE_URL}/ws/threat-stream`
            const ws = new WebSocket(wsUrl, ['bearer', token])

            ws.onopen = () => {
                reconnectAttemptRef.current = 0
                setIsConnected(true)
                setConnectionState('connected')
                if (process.env.NODE_ENV === 'development') {
                    showToastSuccess('WebSocket connected. Live stream active.')
                }
            }

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data)

                    // Drop events tagged for a different tenant (defense-in-depth; backend enforces isolation)
                    const currentTid = activeTenantIdRef.current
                    if (currentTid && data?.tenant_id && data.tenant_id !== currentTid) {
                        return
                    }

                    // Deduplicate by event_id
                    if (data?.event_id) {
                        if (seenEventIdsRef.current.has(data.event_id)) return
                        seenEventIdsRef.current.add(data.event_id)
                        if (seenEventIdsRef.current.size > 200) {
                            const first = seenEventIdsRef.current.values().next().value
                            if (first) seenEventIdsRef.current.delete(first)
                        }
                    }

                    setLastEvent(data)
                    setStream((prev) => [data, ...prev].slice(0, 100))

                    if (data.type && String(data.type).startsWith('incident_')) {
                        setLastIncidentEvent(data)
                        incidentEventListenersRef.current.forEach((cb) => cb(data))
                    }
                } catch {
                    // Ignore malformed frames cleanly
                }
            }

            ws.onclose = (event) => {
                setIsConnected(false)
                setConnectionState('disconnected')
                socketRef.current = null

                if (event.code !== 1000 && auth?.currentUser) {
                    const attempt = reconnectAttemptRef.current++
                    const delay = Math.min(30000, 3000 * Math.pow(2, attempt))
                    reconnectTimeoutRef.current = setTimeout(() => {
                        if (auth?.currentUser) connect()
                    }, delay)
                }
            }

            ws.onerror = () => {
                setConnectionState('disconnected')
            }

            socketRef.current = ws
        } catch {
            setConnectionState('disconnected')
            if (auth?.currentUser) {
                reconnectTimeoutRef.current = setTimeout(() => connect(), 5000)
            }
        }
    }, [showToastSuccess])

    const onIncidentEvent = useCallback((callback: (event: any) => void) => {
        incidentEventListenersRef.current.add(callback)
    }, [])

    const removeIncidentEventListener = useCallback((callback: (event: any) => void) => {
        incidentEventListenersRef.current.delete(callback)
    }, [])

    // Tear down old connection & purge stale stream whenever the tenant changes
    useEffect(() => {
        clearStreamState()
        if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current)
            reconnectTimeoutRef.current = null
        }
        if (socketRef.current) {
            socketRef.current.close(1000, 'tenant_switch')
            socketRef.current = null
        }
        reconnectAttemptRef.current = 0
        connect()
        return () => {
            if (socketRef.current) socketRef.current.close(1000, 'cleanup')
            if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current)
        }
    }, [tenantEpoch, clearStreamState, connect])

    return (
        <SocketContext.Provider value={{
            isConnected,
            connectionState,
            lastEvent,
            stream,
            lastIncidentEvent,
            onIncidentEvent,
            removeIncidentEventListener,
        }}>
            {children}
        </SocketContext.Provider>
    )
}

export const useSocket = () => {
    const context = useContext(SocketContext)
    if (context === undefined) {
        throw new Error('useSocket must be used within a SocketProvider')
    }
    return context
}
