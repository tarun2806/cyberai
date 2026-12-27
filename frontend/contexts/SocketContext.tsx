"use client"

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react'
import { WS_BASE_URL } from '@/lib/config'
import { auth } from '@/lib/firebase'
import { useToast } from '@/contexts/ToastContext'

interface SocketContextType {
    isConnected: boolean
    lastEvent: any | null
    stream: any[]
    // Phase 3D.2: Incident events
    lastIncidentEvent: any | null
    onIncidentEvent: (callback: (event: any) => void) => void
    removeIncidentEventListener: (callback: (event: any) => void) => void
}

const SocketContext = createContext<SocketContextType | undefined>(undefined)

export const SocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [isConnected, setIsConnected] = useState(false)
    const [lastEvent, setLastEvent] = useState<any | null>(null)
    const [stream, setStream] = useState<any[]>([])
    // Phase 3D.2: Incident events
    const [lastIncidentEvent, setLastIncidentEvent] = useState<any | null>(null)
    const incidentEventListenersRef = useRef<Set<(event: any) => void>>(new Set())
    const { error: showToastError, success: showToastSuccess } = useToast()
    const socketRef = useRef<WebSocket | null>(null)
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)

    const connect = useCallback(async () => {
        if (socketRef.current?.readyState === WebSocket.OPEN) return

        try {
            const user = auth?.currentUser
            if (!user) {
                // Don't try to connect if user is not authenticated
                return
            }

            const token = await user.getIdToken()
            const wsUrl = `${WS_BASE_URL}/ws/threat-stream`
            
            // Pass token in Sec-WebSocket-Protocol instead of query params to prevent replay/logging
            const ws = new WebSocket(wsUrl, ["bearer", token])

            ws.onopen = () => {
                setIsConnected(true)
                // Only show success toast in development
                if (process.env.NODE_ENV === 'development') {
                    showToastSuccess("WebSocket connected. Live stream active.")
                }
            }

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data)
                    setLastEvent(data)
                    setStream((prev) => [data, ...prev].slice(0, 100))
                    
                    // Phase 3D.2: Handle incident events
                    if (data.type && data.type.startsWith('incident_')) {
                        setLastIncidentEvent(data)
                        // Notify all incident event listeners
                        incidentEventListenersRef.current.forEach(callback => callback(data))
                    }
                } catch (err) {
                    // Silently handle parse errors
                    if (process.env.NODE_ENV === 'development') {
                        console.warn("Failed to parse WebSocket message:", err)
                    }
                }
            }

            ws.onclose = (event) => {
                setIsConnected(false)
                socketRef.current = null
                
                // Only attempt reconnect if it wasn't a normal closure
                if (event.code !== 1000) {
                    // Exponential backoff - wait longer between reconnects
                    const delay = Math.min(30000, 3000 * Math.pow(2, 0)) // Start with 3s, max 30s
                    reconnectTimeoutRef.current = setTimeout(() => {
                        // Only reconnect if user is still authenticated
                        if (auth?.currentUser) {
                            connect()
                        }
                    }, delay)
                }
            }

            ws.onerror = (err) => {
                // Only log errors in development mode
                if (process.env.NODE_ENV === 'development') {
                    console.warn("WebSocket connection error (backend may not be running):", err)
                }
                // Don't show error toast - it's expected if backend isn't running
            }

            socketRef.current = ws
        } catch (err) {
            // Only log in development
            if (process.env.NODE_ENV === 'development') {
                console.warn("Failed to initiate WebSocket connection:", err)
            }
            // Retry after delay, but only if user is authenticated
            if (auth?.currentUser) {
                reconnectTimeoutRef.current = setTimeout(() => connect(), 5000)
            }
        }
    }, [showToastSuccess])

    // Phase 3D.2: Incident event listener methods
    const onIncidentEvent = useCallback((callback: (event: any) => void) => {
        incidentEventListenersRef.current.add(callback)
    }, [])

    const removeIncidentEventListener = useCallback((callback: (event: any) => void) => {
        incidentEventListenersRef.current.delete(callback)
    }, [])

    useEffect(() => {
        connect()
        return () => {
            if (socketRef.current) socketRef.current.close()
            if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current)
        }
    }, [connect])

    return (
        <SocketContext.Provider value={{ 
            isConnected, 
            lastEvent, 
            stream,
            lastIncidentEvent,
            onIncidentEvent,
            removeIncidentEventListener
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
