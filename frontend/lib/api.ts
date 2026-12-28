/**
 * Authenticated, Tenant-Aware API Client (Phase 5)
 *
 * Centralizes Firebase authentication headers, X-Tenant-ID propagation,
 * request timeout handling, consistent HTTP error normalization (401/403/404/422/429/5xx),
 * and typed multi-tenant endpoints matching backend/app/api/tenant.py.
 */

import { auth } from './firebase'
import { PlaybookSummary, SOARAction } from './types/api'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const DEFAULT_TIMEOUT_MS = 15000

let activeTenantId: string | null = null

export function setActiveTenantId(tenantId: string | null): void {
    activeTenantId = tenantId && tenantId.trim() ? tenantId.trim() : null
}

export function getActiveTenantId(): string | null {
    return activeTenantId
}

export class ApiError extends Error {
    status: number
    code?: string
    validationErrors?: unknown

    constructor(message: string, status: number, code?: string, validationErrors?: unknown) {
        super(message)
        this.name = 'ApiError'
        this.status = status
        this.code = code
        this.validationErrors = validationErrors
    }
}

export async function getAuthToken(): Promise<string | null> {
    const user = auth?.currentUser
    if (!user) return null
    try {
        return await user.getIdToken(false)
    } catch (error) {
        console.error('[API] Failed to get auth token:', error)
        return null
    }
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }))
    if (response.status === 422 && error?.detail && typeof error.detail === 'object') {
        const detail = error.detail
        const msg = detail.error === 'network_feature_contract_violation'
            ? 'Invalid network telemetry payload (feature contract violation).'
            : (detail.message || 'Validation error (HTTP 422).')
        return new ApiError(msg, 422, detail.status || 'invalid_input', detail.validation_errors)
    }
    if (response.status === 401) {
        return new ApiError(
            typeof error.detail === 'string' ? error.detail : 'Authentication required. Please sign in again.',
            401,
            'unauthorized'
        )
    }
    if (response.status === 403) {
        return new ApiError(
            typeof error.detail === 'string' ? error.detail : 'Access denied for the requested workspace or action.',
            403,
            'forbidden'
        )
    }
    if (response.status === 429) {
        return new ApiError('Rate limit exceeded. Please retry shortly.', 429, 'rate_limited')
    }
    const errMsg = typeof error.detail === 'string'
        ? error.detail
        : (response.status >= 500 ? `Server error (HTTP ${response.status}).` : `HTTP ${response.status}`)
    return new ApiError(errMsg, response.status)
}

export async function authFetch(
    endpoint: string,
    options: RequestInit = {},
    timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<Response> {
    const token = await getAuthToken()
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData

    const headers: Record<string, string> = {
        ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
        ...((options.headers as Record<string, string>) || {}),
    }

    if (token) {
        headers['Authorization'] = `Bearer ${token}`
    }
    if (activeTenantId && !headers['X-Tenant-ID'] && !headers['x-tenant-id']) {
        headers['X-Tenant-ID'] = activeTenantId
    }

    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`
    const controller = new AbortController()
    const timer = options.signal ? null : setTimeout(() => controller.abort(), timeoutMs)

    try {
        return await fetch(url, {
            ...options,
            headers,
            signal: options.signal || controller.signal,
        })
    } finally {
        if (timer) clearTimeout(timer)
    }
}

async function requestJson<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    try {
        const response = await authFetch(endpoint, options)
        if (!response.ok) {
            throw await parseErrorResponse(response)
        }
        return response.json() as Promise<T>
    } catch (error: any) {
        if (error instanceof ApiError) throw error
        if (error?.name === 'AbortError') {
            throw new ApiError('Request timed out. Please try again.', 408, 'timeout')
        }
        const msg = String(error?.message || '')
        if (msg.includes('Failed to fetch') || msg.includes('ERR_CONNECTION_REFUSED')) {
            throw new ApiError('Backend server is not running. Please start the backend server.', 0, 'network_offline')
        }
        throw error
    }
}

export async function apiGet<T = unknown>(endpoint: string, options: RequestInit = {}): Promise<T> {
    return requestJson<T>(endpoint, { ...options, method: 'GET' })
}

export async function apiPost<T = unknown>(endpoint: string, data?: unknown, options: RequestInit = {}): Promise<T> {
    return requestJson<T>(endpoint, {
        ...options,
        method: 'POST',
        body: data !== undefined ? JSON.stringify(data) : undefined,
    })
}

export async function authFetchFormData(
    endpoint: string,
    formData: FormData,
    options: RequestInit = {}
): Promise<Response> {
    return authFetch(endpoint, { ...options, method: options.method || 'POST', body: formData })
}

export async function apiPostFormData<T>(url: string, data: FormData): Promise<T> {
    return requestJson<T>(url, { method: 'POST', body: data })
}

export async function apiPut<T = unknown>(endpoint: string, data?: unknown): Promise<T> {
    return requestJson<T>(endpoint, {
        method: 'PUT',
        body: data !== undefined ? JSON.stringify(data) : undefined,
    })
}

export async function apiPatch<T = unknown>(endpoint: string, data?: unknown): Promise<T> {
    return requestJson<T>(endpoint, {
        method: 'PATCH',
        body: data !== undefined ? JSON.stringify(data) : undefined,
    })
}

export interface MembershipListResponse {
    user_id: string
    memberships: Array<{
        tenant_id: string
        name: string
        slug: string
        tenant_type: string
        role: 'owner' | 'admin' | 'analyst' | 'viewer'
        status: string
    }>
}

export const api = {
    get: apiGet,
    post: apiPost,
    put: apiPut,
    patch: apiPatch,
    postFormData: apiPostFormData,
    fetch: authFetch,
    fetchFormData: authFetchFormData,
    getToken: getAuthToken,
    setActiveTenantId,
    getActiveTenantId,
    baseUrl: API_BASE_URL,

    // --- Multi-Tenant Workspace API (Phase 4/5) ---
    getMyMemberships: () => apiGet<MembershipListResponse>('/api/tenants/me/memberships'),
    getTenantIncidents: (tenantId: string, params?: Record<string, string | number | undefined>) => {
        const qs = new URLSearchParams()
        if (params) {
            Object.entries(params).forEach(([k, v]) => {
                if (v !== undefined && v !== '') qs.set(k, String(v))
            })
        }
        const suffix = qs.toString()
        return apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/incidents${suffix ? `?${suffix}` : ''}`)
    },
    getTenantIncident: (tenantId: string, incidentId: string) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/incidents/${encodeURIComponent(incidentId)}`),
    addTenantIncidentNote: (tenantId: string, incidentId: string, content: string) =>
        apiPost(`/api/tenants/${encodeURIComponent(tenantId)}/incidents/${encodeURIComponent(incidentId)}/notes`, { content }),
    getTenantEvents: (tenantId: string, limit: number = 50, offset: number = 0) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/events?limit=${limit}&offset=${offset}`),
    getTenantSOARActions: (tenantId: string, limit: number = 50) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/soar/actions?limit=${limit}`),
    createTenantSOARAction: (
        tenantId: string,
        incidentId: string,
        data: { playbook_id: string; dry_run?: boolean; idempotency_key?: string }
    ) =>
        apiPost<SOARAction>(
            `/api/tenants/${encodeURIComponent(tenantId)}/incidents/${encodeURIComponent(incidentId)}/soar/actions`,
            data
        ),
    getTenantAuditLogs: (tenantId: string, limit: number = 50) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/audit?limit=${limit}`),
    getTenantEvidence: (
        tenantId: string,
        params?: { module?: string; incident_id?: string; status?: string; limit?: number; offset?: number }
    ) => {
        const qs = new URLSearchParams()
        if (params?.module) qs.set('module', params.module)
        if (params?.incident_id) qs.set('incident_id', params.incident_id)
        if (params?.status) qs.set('status', params.status)
        if (params?.limit !== undefined) qs.set('limit', String(params.limit))
        if (params?.offset !== undefined) qs.set('offset', String(params.offset))
        const suffix = qs.toString()
        return apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/evidence${suffix ? `?${suffix}` : ''}`)
    },
    getTenantEvidenceSummary: (tenantId: string) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/evidence/summary`),
    getIncidentCanonicalEvidence: (tenantId: string, incidentId: string) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/evidence/incident/${encodeURIComponent(incidentId)}`),
    getTenantEvidenceById: (tenantId: string, evidenceId: string) =>
        apiGet(`/api/tenants/${encodeURIComponent(tenantId)}/evidence/${encodeURIComponent(evidenceId)}`),

    // --- Legacy Incident API Methods (backward compatible) ---
    getIncidents: async (params?: Record<string, string>) => {
        const queryString = new URLSearchParams(params).toString()
        return apiGet(`/api/incidents${queryString ? `?${queryString}` : ''}`)
    },
    getIncident: (incidentId: string) => apiGet(`/api/incidents/${incidentId}`),
    getIncidentEvents: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/events`),
    getIncidentTimeline: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/timeline`),
    getIncidentNotes: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/notes`),
    getRelatedIncidents: (incidentId: string, limit: number = 10) => apiGet(`/api/incidents/${incidentId}/related?limit=${limit}`),
    updateIncidentStatus: (incidentId: string, status: string) => apiPatch(`/api/incidents/${incidentId}/status`, { status }),
    assignIncident: (incidentId: string, assignedTo: string | null) => apiPatch(`/api/incidents/${incidentId}/assignment`, { assigned_to: assignedTo }),
    addIncidentNote: (incidentId: string, content: string) => apiPost(`/api/incidents/${incidentId}/notes`, { content }),

    // --- SOAR Containment Methods (Phase 5.3) ---
    getIncidentPlaybooks: (incidentId: string) => apiGet<PlaybookSummary[]>(`/api/incidents/${incidentId}/playbooks`),
    createSOARAction: (incidentId: string, data: { playbook_id: string; dry_run?: boolean; idempotency_key?: string }) =>
        apiPost<SOARAction>(`/api/incidents/${incidentId}/actions`, data),
    getSOARActionHistory: (incidentId: string) => apiGet<SOARAction[]>(`/api/incidents/${incidentId}/actions`),
    getSOARAction: (incidentId: string, actionId: string) => apiGet<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}`),
    confirmSOARAction: (incidentId: string, actionId: string, token: string) =>
        apiPost<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}/confirm`, { confirmation_token: token }),
    cancelSOARAction: (incidentId: string, actionId: string) =>
        apiPost<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}/cancel`, {}),
}

export default api
