"use client"
import { createContext, useContext, useState, useEffect, ReactNode } from 'react'

type Theme = 'dark' | 'light'

interface ThemeContextType {
    theme: Theme
    toggleTheme: () => void
    setTheme: (theme: Theme) => void
}

const ThemeContext = createContext<ThemeContextType>({
    theme: 'dark',
    toggleTheme: () => { },
    setTheme: () => { }
})

export const themes = {
    dark: {
        // Backgrounds
        bgPrimary: '#0a0e17',
        bgSecondary: '#0f1525',
        bgTertiary: '#141b2d',
        bgCard: 'linear-gradient(135deg, rgba(20, 25, 40, 0.9), rgba(15, 20, 35, 0.95))',
        bgInput: 'rgba(0, 0, 0, 0.3)',

        // Text
        textPrimary: '#ffffff',
        textSecondary: 'rgba(255, 255, 255, 0.7)',
        textMuted: 'rgba(255, 255, 255, 0.4)',

        // Borders
        border: 'rgba(255, 255, 255, 0.1)',
        borderHover: 'rgba(255, 255, 255, 0.2)',

        // Accents
        primary: '#00f2ff',
        secondary: '#7000ff',
        accent: '#ff0080',
        success: '#00ff9d',
        warning: '#ffcc00',
        danger: '#ff3b30',

        // Shadows
        shadow: 'rgba(0, 0, 0, 0.5)',
        glow: 'rgba(0, 242, 255, 0.3)'
    },
    light: {
        // Backgrounds
        bgPrimary: '#f5f7fa',
        bgSecondary: '#ffffff',
        bgTertiary: '#eef1f5',
        bgCard: 'linear-gradient(135deg, rgba(255, 255, 255, 0.95), rgba(248, 250, 252, 0.98))',
        bgInput: 'rgba(0, 0, 0, 0.05)',

        // Text
        textPrimary: '#1a1a2e',
        textSecondary: '#4a5568',
        textMuted: '#718096',

        // Borders
        border: 'rgba(0, 0, 0, 0.1)',
        borderHover: 'rgba(0, 0, 0, 0.2)',

        // Accents
        primary: '#0099cc',
        secondary: '#6b21a8',
        accent: '#db2777',
        success: '#059669',
        warning: '#d97706',
        danger: '#dc2626',

        // Shadows
        shadow: 'rgba(0, 0, 0, 0.1)',
        glow: 'rgba(0, 153, 204, 0.2)'
    }
}

export function ThemeProvider({ children }: { children: ReactNode }) {
    const [theme, setThemeState] = useState<Theme>('dark')
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        setMounted(true)
        const savedTheme = localStorage.getItem('theme') as Theme
        if (savedTheme && (savedTheme === 'dark' || savedTheme === 'light')) {
            setThemeState(savedTheme)
        }
    }, [])

    useEffect(() => {
        if (mounted) {
            localStorage.setItem('theme', theme)
            document.documentElement.setAttribute('data-theme', theme)
        }
    }, [theme, mounted])

    const toggleTheme = () => {
        setThemeState(prev => prev === 'dark' ? 'light' : 'dark')
    }

    const setTheme = (newTheme: Theme) => {
        setThemeState(newTheme)
    }

    return (
        <ThemeContext.Provider value={{ theme, toggleTheme, setTheme }}>
            {children}
        </ThemeContext.Provider>
    )
}

export function useTheme() {
    const context = useContext(ThemeContext)
    return context
}

export function useThemeStyles() {
    const { theme } = useTheme()
    return themes[theme]
}
