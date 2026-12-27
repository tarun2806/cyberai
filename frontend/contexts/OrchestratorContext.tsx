"use client"
import React, { createContext, useContext, useState, ReactNode } from 'react'
import OrchestratorModal, { ThreatAction } from '@/components/OrchestratorModal'

interface OrchestratorContextType {
    intervene: (params: {
        type: string,
        details: string,
        score: number
    }) => Promise<ThreatAction>
}

const OrchestratorContext = createContext<OrchestratorContextType | undefined>(undefined)

export function OrchestratorProvider({ children }: { children: ReactNode }) {
    const [isOpen, setIsOpen] = useState(false)
    const [config, setConfig] = useState({ type: '', details: '', score: 0 })
    const [resolvePromise, setResolvePromise] = useState<((value: ThreatAction) => void) | null>(null)

    const intervene = ({ type, details, score }: { type: string, details: string, score: number }) => {
        return new Promise<ThreatAction>((resolve) => {
            setConfig({ type, details, score })
            setIsOpen(true)
            setResolvePromise(() => resolve)
        })
    }

    const handleAction = (action: ThreatAction) => {
        setIsOpen(false)
        if (resolvePromise) {
            resolvePromise(action)
            setResolvePromise(null)
        }
    }

    return (
        <OrchestratorContext.Provider value={{ intervene }}>
            {children}
            <OrchestratorModal
                isOpen={isOpen}
                threatType={config.type}
                threatDetails={config.details}
                riskScore={config.score}
                onAction={handleAction}
            />
        </OrchestratorContext.Provider>
    )
}

export function useOrchestrator() {
    const context = useContext(OrchestratorContext)
    if (context === undefined) {
        throw new Error('useOrchestrator must be used within an OrchestratorProvider')
    }
    return context
}
