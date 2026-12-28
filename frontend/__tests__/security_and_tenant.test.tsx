import React from 'react'
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

// Mock next/navigation
const replaceMock = vi.fn()
vi.mock('next/navigation', () => ({
    useRouter: () => ({ replace: replaceMock, push: vi.fn() }),
    usePathname: () => '/dashboard/workspace',
}))

// Mock firebase module (no live network/credentials in unit tests)
let authCallback: ((u: any) => void) | null = null
const logoutUserMock = vi.fn(async () => {})
const getUserProfileMock = vi.fn(async (_uid: string) => null)
vi.mock('@/lib/firebase', () => ({
    auth: { currentUser: null },
    onAuthChange: (cb: (u: any) => void) => {
        authCallback = cb
        return () => {}
    },
    getUserProfile: (uid: string) => getUserProfileMock(uid),
    logoutUser: () => logoutUserMock(),
}))

import { setActiveTenantId, getActiveTenantId, apiGet, ApiError } from '@/lib/api'
import { AuthProvider, useAuth } from '@/contexts/AuthContext'
import AuthGuard from '@/components/AuthGuard'
import { TenantProvider, useTenant } from '@/contexts/TenantContext'
import TenantSwitcher from '@/components/TenantSwitcher'

beforeEach(() => {
    window.localStorage.clear()
    setActiveTenantId(null)
    replaceMock.mockClear()
    logoutUserMock.mockClear()
    getUserProfileMock.mockReset()
    authCallback = null
})

afterEach(() => {
    vi.restoreAllMocks()
})

describe('API client tenant propagation and error normalization', () => {
    it('attaches X-Tenant-ID when active tenant is set and clears it on null', async () => {
        const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(
            async () => new Response(JSON.stringify({ ok: true }), { status: 200 })
        )

        setActiveTenantId('tenant-a')
        expect(getActiveTenantId()).toBe('tenant-a')
        await apiGet('/api/tenants/tenant-a/incidents')
        const firstHeaders = (fetchSpy.mock.calls[0][1]?.headers as Record<string, string>)
        expect(firstHeaders['X-Tenant-ID']).toBe('tenant-a')

        setActiveTenantId(null)
        await apiGet('/api/tenants/me/memberships')
        const secondHeaders = (fetchSpy.mock.calls[1][1]?.headers as Record<string, string>)
        expect(secondHeaders['X-Tenant-ID']).toBeUndefined()
    })

    it('normalizes 401, 403, 422 contract violation, and 429 errors into ApiError', async () => {
        vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
            new Response(JSON.stringify({ detail: 'Auth required' }), { status: 401 })
        )
        await expect(apiGet('/api/tenants/me/memberships')).rejects.toMatchObject({
            name: 'ApiError', status: 401, code: 'unauthorized',
        })

        vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
            new Response(JSON.stringify({ detail: 'Cross-tenant denied' }), { status: 403 })
        )
        await expect(apiGet('/api/tenants/t-b/incidents')).rejects.toMatchObject({
            status: 403, code: 'forbidden',
        })

        vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
            new Response(
                JSON.stringify({ detail: { error: 'network_feature_contract_violation', status: 'invalid_input', validation_errors: ['missing'] } }),
                { status: 422 }
            )
        )
        await expect(apiGet('/api/network/analyze')).rejects.toBeInstanceOf(ApiError)

        vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
            new Response(JSON.stringify({ detail: 'Too many' }), { status: 429 })
        )
        await expect(apiGet('/api/incidents')).rejects.toMatchObject({
            status: 429, code: 'rate_limited',
        })
    })
})

describe('AuthContext and AuthGuard fail-closed security', () => {
    it('does not create auth-bypass-token or admin privileges when unauthenticated', async () => {
        function Probe() {
            const { user, profile, isAdmin, loading } = useAuth()
            return <div data-testid="probe">{`${loading}:${Boolean(user)}:${Boolean(profile)}:${isAdmin}`}</div>
        }
        render(
            <AuthProvider>
                <Probe />
            </AuthProvider>
        )
        authCallback?.(null)

        await waitFor(() => {
            expect(screen.getByTestId('probe').textContent).toBe('false:false:false:false')
        })
        expect(window.localStorage.getItem('token')).toBeNull()
        expect(window.localStorage.getItem('userRole')).toBeNull()
        expect(window.localStorage.getItem('userId')).toBeNull()
    })

    it('AuthGuard redirects unauthenticated users to /login and never renders children', async () => {
        render(
            <AuthProvider>
                <AuthGuard>
                    <div>SECRET_CONTENT</div>
                </AuthGuard>
            </AuthProvider>
        )
        authCallback?.(null)

        await waitFor(() => {
            expect(replaceMock).toHaveBeenCalledWith('/login')
        })
        expect(screen.queryByText('SECRET_CONTENT')).not.toBeInTheDocument()
    })

    it('clears tenant context and localStorage on logout', async () => {
        getUserProfileMock.mockResolvedValueOnce({
            uid: 'u-1', email: 'u1@acme.test', displayName: 'Analyst One', role: 'analyst',
            emailVerified: true, createdAt: new Date(), status: 'active',
        } as any)
        setActiveTenantId('tenant-a')
        window.localStorage.setItem('cyberai_active_tenant_id', 'tenant-a')

        function LogoutBtn() {
            const { logout, user } = useAuth()
            return user ? <button onClick={() => logout()}>Sign out</button> : <span>Signed out</span>
        }
        render(
            <AuthProvider>
                <LogoutBtn />
            </AuthProvider>
        )
        authCallback?.({ uid: 'u-1', email: 'u1@acme.test' })
        const btn = await screen.findByRole('button', { name: /sign out/i })
        await userEvent.click(btn)

        await waitFor(() => {
            expect(logoutUserMock).toHaveBeenCalledTimes(1)
            expect(getActiveTenantId()).toBeNull()
            expect(window.localStorage.getItem('cyberai_active_tenant_id')).toBeNull()
        })
    })
})

describe('TenantContext and TenantSwitcher', () => {
    it('loads authorized memberships and switches workspace cleanly', async () => {
        vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
            new Response(
                JSON.stringify({
                    user_id: 'u-1',
                    memberships: [
                        { tenant_id: 't-a', name: 'Acme Corp', slug: 'acme', tenant_type: 'organization', role: 'owner', status: 'active' },
                        { tenant_id: 't-b', name: 'Personal', slug: 'personal', tenant_type: 'personal', role: 'viewer', status: 'active' },
                    ],
                }),
                { status: 200 }
            )
        )
        getUserProfileMock.mockResolvedValueOnce({
            uid: 'u-1', email: 'u1@acme.test', displayName: 'User One', role: 'analyst',
            emailVerified: true, createdAt: new Date(), status: 'active',
        } as any)

        function EpochView() {
            const { activeTenant, tenantEpoch, hasPermission } = useTenant()
            return (
                <div>
                    <span data-testid="active-tid">{activeTenant?.tenant_id || 'none'}</span>
                    <span data-testid="epoch">{tenantEpoch}</span>
                    <span data-testid="can-update">{String(hasPermission('update_incidents'))}</span>
                </div>
            )
        }

        render(
            <AuthProvider>
                <TenantProvider>
                    <TenantSwitcher />
                    <EpochView />
                </TenantProvider>
            </AuthProvider>
        )
        authCallback?.({ uid: 'u-1', email: 'u1@acme.test' })

        await waitFor(() => {
            expect(screen.getByTestId('active-tid').textContent).toBe('t-a')
            expect(screen.getByTestId('can-update').textContent).toBe('true')
        })
        const epochBefore = Number(screen.getByTestId('epoch').textContent)

        await userEvent.click(screen.getByRole('button', { name: /switch tenant workspace/i }))
        await userEvent.click(screen.getByRole('option', { name: /personal/i }))

        await waitFor(() => {
            expect(screen.getByTestId('active-tid').textContent).toBe('t-b')
            expect(screen.getByTestId('can-update').textContent).toBe('false')
            expect(getActiveTenantId()).toBe('t-b')
            expect(Number(screen.getByTestId('epoch').textContent)).toBeGreaterThan(epochBefore)
        })
    })
})
