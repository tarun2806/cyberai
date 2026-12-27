import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import { ThemeProvider } from '@/contexts/ThemeContext'
import { AuthProvider } from '@/contexts/AuthContext'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'ThreatForgeAI - Cyber Defense Platform',
  description: 'Advanced AI-Powered Cybersecurity Detection Platform',
}

import { OrchestratorProvider } from '@/contexts/OrchestratorContext'

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <ThemeProvider>
          <AuthProvider>
            <OrchestratorProvider>
              {children}
            </OrchestratorProvider>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  )
}

