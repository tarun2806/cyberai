/**
 * Permission hook for role-based access control
 */

import { useAuth } from '@/contexts/AuthContext'

export type Role = 'admin' | 'analyst' | 'viewer' | 'user'

interface Permissions {
    isAdmin: boolean
    isAnalyst: boolean
    isViewer: boolean
    canAccess: (requiredRole: Role | Role[]) => boolean
    hasPermission: (permission: string) => boolean
}

// Role hierarchy: higher roles inherit lower role permissions
const ROLE_HIERARCHY: Record<string, Role[]> = {
    admin: ['admin', 'analyst', 'viewer', 'user'],
    analyst: ['analyst', 'viewer', 'user'],
    viewer: ['viewer', 'user'],
    user: ['user']
}

// Permission mappings
const PERMISSIONS: Record<Role, string[]> = {
    admin: [
        'admin.*',
        'users.*',
        'settings.*',
        'threats.*',
        'analytics.*',
        'reports.*'
    ],
    analyst: [
        'threats.*',
        'analytics.*',
        'reports.*',
        'settings.profile',
        'settings.notifications'
    ],
    viewer: [
        'threats.view',
        'analytics.view',
        'settings.profile'
    ],
    user: [
        'settings.profile'
    ]
}

/**
 * Hook for role-based permissions
 */
export function usePermissions(): Permissions {
    const { profile, isAdmin } = useAuth()
    const role = (profile?.role || 'user') as Role

    const userPermissions = ROLE_HIERARCHY[role] || ['user']
    const permissionList = PERMISSIONS[role] || []

    const canAccess = (requiredRole: Role | Role[]): boolean => {
        const roles = Array.isArray(requiredRole) ? requiredRole : [requiredRole]
        return roles.some(r => userPermissions.includes(r))
    }

    const hasPermission = (permission: string): boolean => {
        // Check exact permission
        if (permissionList.includes(permission)) {
            return true
        }

        // Check wildcard permissions (e.g., 'admin.*' matches 'admin.users')
        return permissionList.some(p => {
            if (p.endsWith('.*')) {
                const prefix = p.slice(0, -2)
                return permission.startsWith(prefix + '.')
            }
            return false
        })
    }

    return {
        isAdmin,
        isAnalyst: canAccess(['admin', 'analyst']),
        isViewer: canAccess(['admin', 'analyst', 'viewer']),
        canAccess,
        hasPermission
    }
}
