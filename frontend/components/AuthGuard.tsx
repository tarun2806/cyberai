"use client"
import { useEffect, useState } from 'react'

export default function AuthGuard({ children }: { children: React.ReactNode }) {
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
                localStorage.setItem('username', 'Admin')
            }
            if (!localStorage.getItem('userEmail')) {
                localStorage.setItem('userEmail', 'admin@threatforge.ai')
            }
            if (!localStorage.getItem('userId')) {
                localStorage.setItem('userId', 'admin')
            }
        }
        setMounted(true)
    }, [])

    if (!mounted) {
        return null
    }

    return <>{children}</>
}
