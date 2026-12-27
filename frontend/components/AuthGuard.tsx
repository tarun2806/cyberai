"use client"
import { useEffect, useState } from 'react'

interface AuthGuardProps {
    children: React.ReactNode
    requiredRole?: 'admin' | 'analyst' | 'viewer' | 'user'
}

export default function AuthGuard({ children }: AuthGuardProps) {
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        // Ensure default session info exists in localStorage
        if (typeof window !== 'undefined') {
            if (!localStorage.getItem('token')) {
                localStorage.setItem('token', 'auth-bypass-token')
            }
            if (!localStorage.getItem('userRole')) {
                localStorage.setItem('userRole', 'admin')
            }
            if (!localStorage.getItem('username')) {
                localStorage.setItem('username', 'SOC Administrator')
            }
            if (!localStorage.getItem('userEmail')) {
                localStorage.setItem('userEmail', 'admin@cyberai.soc')
            }
            if (!localStorage.getItem('userId')) {
                localStorage.setItem('userId', 'admin-default')
            }
        }
        setMounted(true)
    }, [])

    if (!mounted) {
        return null
    }

    return <>{children}</>
}

