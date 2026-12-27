import React, { createContext, useContext, useState, ReactNode } from 'react';

export type ThemeType = 'light' | 'dark';

export const themes = {
    dark: {
        bgPrimary: '#0f1423',
        bgSecondary: '#1a1f3c',
        bgCard: '#131b2c',
        textPrimary: '#ffffff',
        textSecondary: '#94a3b8',
        textMuted: '#64748b',
        accent: '#00f2ff',
        primary: '#3b82f6',
        success: '#10b981',
        danger: '#ef4444',
        warning: '#f59e0b',
        border: 'rgba(255, 255, 255, 0.1)',
    },
    light: {
        bgPrimary: '#f8fafc',
        bgSecondary: '#ffffff',
        bgCard: '#ffffff',
        textPrimary: '#0f172a',
        textSecondary: '#475569',
        textMuted: '#94a3b8',
        accent: '#0099cc',
        primary: '#2563eb',
        success: '#059669',
        danger: '#dc2626',
        warning: '#d97706',
        border: 'rgba(0, 0, 0, 0.1)',
    }
};

const ThemeContext = createContext({
    theme: 'dark' as ThemeType,
    toggleTheme: () => { },
    colors: themes.dark
});

export const ThemeProvider = ({ children }: { children: ReactNode }) => {
    const [theme, setTheme] = useState<ThemeType>('dark');

    const toggleTheme = () => {
        setTheme(prev => prev === 'dark' ? 'light' : 'dark');
    };

    return (
        <ThemeContext.Provider value={{ theme, toggleTheme, colors: themes[theme] }}>
            {children}
        </ThemeContext.Provider>
    );
};

export const useTheme = () => useContext(ThemeContext);
