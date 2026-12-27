/**
 * Authenticated API Client
 * 
 * Wraps fetch with Firebase authentication header.
 * Automatically retrieves the current user's ID token.
 */

import { auth } from './firebase'
import { PlaybookSummary, SOARAction } from './types/api'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

/**
 * Get the current user's Firebase ID token.
 * Returns null if user is not authenticated.
 */
export async function getAuthToken(): Promise<string | null> {
    const user = auth?.currentUser
    if (!user) {
        return null
    }
    try {
        const token = await user.getIdToken(/* forceRefresh */ false)
        return token
    } catch (error) {
        console.error('[API] Failed to get auth token:', error)
        return null
    }
}

/**
 * Authenticated fetch wrapper.
 * Automatically adds Authorization header with Firebase ID token.
 * 
 * @param endpoint - API endpoint (e.g., '/api/agent/status')
 * @param options - Standard fetch options
 * @returns Fetch Response
 */
export async function authFetch(
    endpoint: string, 
    options: RequestInit = {}
): Promise<Response> {
    const token = await getAuthToken()
    
    const headers: HeadersInit = {
        'Content-Type': 'application/json',
        ...options.headers,
    }

    if (token) {
        (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`
    }

    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`

    return fetch(url, {
        ...options,
        headers,
    })
}

/**
 * GET request with authentication
 */
export async function apiGet<T = unknown>(endpoint: string): Promise<T> {
    try {
        const response = await authFetch(endpoint, { method: 'GET' })
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Request failed' }))
            throw new Error(error.detail || `HTTP ${response.status}`)
        }
        
        return response.json()
    } catch (error: any) {
        // Handle network errors (backend not running)
        if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED')) {
            throw new Error('Backend server is not running. Please start the backend server.')
        }
        throw error
    }
}

/**
 * POST request with authentication
 */
export async function apiPost<T = unknown>(endpoint: string, data?: unknown): Promise<T> {
    try {
        const response = await authFetch(endpoint, {
            method: 'POST',
            body: data ? JSON.stringify(data) : undefined,
        })
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Request failed' }))
            throw new Error(error.detail || `HTTP ${response.status}`)
        }
        
        return response.json()
    } catch (error: any) {
        // Handle network errors (backend not running)
        if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED')) {
            throw new Error('Backend server is not running. Please start the backend server.')
        }
        throw error
    }
}

/**
 * FormData upload with authentication (for file uploads)
 */
export async function authFetchFormData(
    endpoint: string,
    formData: FormData,
    options: RequestInit = {}
): Promise<Response> {
    const token = await getAuthToken()
    
    const headers: HeadersInit = {
        ...options.headers,
        // Don't set Content-Type for FormData - browser will set it with boundary
    }

    if (token) {
        (headers as Record<string, string>)['Authorization'] = `Bearer ${token}`
    }

    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`

    return fetch(url, {
        ...options,
        method: options.method || 'POST',
        headers,
        body: formData,
    })
}

/**
 * POST FormData with authentication
 */
export async function apiPostFormData<T>(url: string, data: FormData): Promise<T> {
    try {
        const response = await authFetch(url, {
            method: 'POST',
            body: data,
        })
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Request failed' }))
            throw new Error(error.detail || `HTTP ${response.status}`)
        }
        
        return response.json()
    } catch (error: any) {
        // Handle network errors (backend not running)
        if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED')) {
            throw new Error('Backend server is not running. Please start the backend server.')
        }
        throw error
    }
}

/**
 * PUT request with authentication
 */
export async function apiPut<T = unknown>(endpoint: string, data?: unknown): Promise<T> {
    try {
        const response = await authFetch(endpoint, {
            method: 'PUT',
            body: data ? JSON.stringify(data) : undefined,
        })
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Request failed' }))
            throw new Error(error.detail || `HTTP ${response.status}`)
        }
        
        return response.json()
    } catch (error: any) {
        if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED')) {
            throw new Error('Backend server is not running. Please start the backend server.')
        }
        throw error
    }
}

/**
 * PATCH request with authentication
 */
export async function apiPatch<T = unknown>(endpoint: string, data?: unknown): Promise<T> {
    try {
        const response = await authFetch(endpoint, {
            method: 'PATCH',
            body: data ? JSON.stringify(data) : undefined,
        })
        
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Request failed' }))
            throw new Error(error.detail || `HTTP ${response.status}`)
        }
        
        return response.json()
    } catch (error: any) {
        if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION_REFUSED')) {
            throw new Error('Backend server is not running. Please start the backend server.')
        }
        throw error
    }
}

/**
 * API Client object for convenient access
 */
export const api = {
    get: apiGet,
    post: apiPost,
    put: apiPut,
    patch: apiPatch,
    postFormData: apiPostFormData,
    fetch: authFetch,
    fetchFormData: authFetchFormData,
    getToken: getAuthToken,
    baseUrl: API_BASE_URL,
    // --- Incident API Methods - Phase 3D.2 ---
    getIncidents: async (params?: any) => {
        const queryString = new URLSearchParams(params).toString()
        const url = `/api/incidents${queryString ? `?${queryString}` : ''}`
        return apiGet(url)
    },
    getIncident: (incidentId: string) => apiGet(`/api/incidents/${incidentId}`),
    getIncidentEvents: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/events`),
    getIncidentTimeline: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/timeline`),
    getIncidentNotes: (incidentId: string) => apiGet(`/api/incidents/${incidentId}/notes`),
    getRelatedIncidents: (incidentId: string, limit: number = 10) => apiGet(`/api/incidents/${incidentId}/related?limit=${limit}`),
    updateIncidentStatus: (incidentId: string, status: string) => apiPatch(`/api/incidents/${incidentId}/status`, { status }),
    assignIncident: (incidentId: string, assignedTo: string | null) => apiPatch(`/api/incidents/${incidentId}/assignment`, { assigned_to: assignedTo }),
    addIncidentNote: (incidentId: string, content: string) => apiPost(`/api/incidents/${incidentId}/notes`, { content }),
    // --- SOAR Containment Methods - Phase 5.3 ---
    getIncidentPlaybooks: (incidentId: string) => apiGet<PlaybookSummary[]>(`/api/incidents/${incidentId}/playbooks`),
    createSOARAction: (incidentId: string, data: { playbook_id: string; dry_run?: boolean; idempotency_key?: string }) => apiPost<SOARAction>(`/api/incidents/${incidentId}/actions`, data),
    getSOARActionHistory: (incidentId: string) => apiGet<SOARAction[]>(`/api/incidents/${incidentId}/actions`),
    getSOARAction: (incidentId: string, actionId: string) => apiGet<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}`),
    confirmSOARAction: (incidentId: string, actionId: string, token: string) => apiPost<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}/confirm`, { confirmation_token: token }),
    cancelSOARAction: (incidentId: string, actionId: string) => apiPost<SOARAction>(`/api/incidents/${incidentId}/actions/${actionId}/cancel`, {}),
}

export default api
