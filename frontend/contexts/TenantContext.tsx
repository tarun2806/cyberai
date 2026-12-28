"use client"

import React, { createContext, useContext, useState, useEffect, useCallback, useMemo } from 'react'
import { api, setActiveTenantId } from '@/lib/api'
import { useAuth } from '@/contexts/AuthContext'

export type TenantRole = 'owner' | 'admin' | 'analyst' | 'viewer'

export interface TenantMembership {
    tenant_id: string
    name: string
    slug: string
    tenant_type: 'personal' | 'organization' | string
    role: TenantRole
    status: string
}

const ROLE_PERMISSIONS: Record<TenantRole, ReadonlySet<string>> = {
    owner: new Set(['view_incidents', 'create_incidents', 'update_incidents', 'view_evidence', 'export_reports', 'manage_members', 'change_settings']),
    admin: new Set(['view_incidents', 'create_incidents', 'update_incidents', 'view_evidence', 'export_reports', 'manage_members', 'change_settings']),
    analyst: new Set(['view_incidents', 'create_incidents', 'update_incidents', 'view_evidence', 'export_reports']),
    viewer: new Set(['view_incidents', 'view_evidence']),
}

interface TenantContextType {
    memberships: TenantMembership[]
    activeTenant: TenantMembership | null
    tenantEpoch: number
    loading: boolean
    error: string | null
    switchTenant: (tenantId: string) => void
    refreshMemberships: () => Promise<void>
    hasPermission: (permission: string) => boolean
}

const TenantContext = createContext<TenantContextType | undefined>(undefined)

const STORAGE_KEY = 'cyberai_active_tenant_id'

export function TenantProvider({ children }: { children: React.ReactNode }) {
    const { user } = useAuth()
    const [memberships, setMemberships] = useState<TenantMembership[]>([])
    const [activeTenant, setActiveTenant] = useState<TenantMembership | null>(null)
    const [tenantEpoch, setTenantEpoch] = useState(0)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    const applyTenant = useCallback((next: TenantMembership | null) => {
        setActiveTenant(next)
        setActiveTenantId(next ? next.tenant_id : null)
        setTenantEpoch((prev) => prev + 1)
        if (typeof window !== 'undefined') {
            if (next) {
                window.localStorage.setItem(STORAGE_KEY, next.tenant_id)
            } else {
                window.localStorage.removeItem(STORAGE_KEY)
            }
        }
    }, [])

    const refreshMemberships = useCallback(async () => {
        if (!user) {
            setMemberships([])
            applyTenant(null)
            setError(null)
            return
        }
        setLoading(true)
        setError(null)
        try {
            const res = await api.getMyMemberships()
            const list = Array.isArray(res?.memberships) ? res.memberships : []
            setMemberships(list)

            const savedId = typeof window !== 'undefined' ? window.localStorage.getItem(STORAGE_KEY) : null
            const matched = savedId ? list.find((m) => m.tenant_id === savedId) : undefined
            const selected = matched || list[0] || null
            applyTenant(selected)
        } catch (err: any) {
            // Keep UI functional; never fabricate a fake default tenant
            setMemberships([])
            applyTenant(null)
            setError(err?.message || 'Unable to load tenant workspaces.')
        } finally {
            setLoading(false)
        }
    }, [user, applyTenant])

    useEffect(() => {
        refreshMemberships()
    }, [refreshMemberships])

    const switchTenant = useCallback((tenantId: string) => {
        const target = memberships.find((m) => m.tenant_id === tenantId)
        if (!target) {
            setError('Requested workspace is not in your authorized memberships.')
            return
        }
        if (activeTenant?.tenant_id === target.tenant_id) return
        setError(null)
        applyTenant(target)
    }, [memberships, activeTenant, applyTenant])

    const hasPermission = useCallback((permission: string) => {
        if (!activeTenant) return false
        const perms = ROLE_PERMISSIONS[activeTenant.role]
        return perms ? perms.has(permission) : false
    }, [activeTenant])

    const value = useMemo(() => ({
        memberships,
        activeTenant,
        tenantEpoch,
        loading,
        error,
        switchTenant,
        refreshMemberships,
        hasPermission,
    }), [memberships, activeTenant, tenantEpoch, loading, error, switchTenant, refreshMemberships, hasPermission])

    return (
        <TenantContext.Provider value={value}>
            {children}
        </TenantContext.Provider>
    )
}

export function useTenant(): TenantContextType {
    const ctx = useContext(TenantContext)
    if (!ctx) {
        return {
            memberships: [],
            activeTenant: null,
            tenantEpoch: 0,
            loading: false,
            error: null,
            switchTenant: () => {},
            refreshMemberships: async () => {},
            hasPermission: () => false,
        }
    }
    return ctx
}
