import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from '@/contexts/ThemeContext'
import { AuthProvider } from '@/contexts/AuthContext'
import { TenantProvider } from '@/contexts/TenantContext'
import { ToastProvider } from '@/contexts/ToastContext'
import { OrchestratorProvider } from '@/contexts/OrchestratorContext'
import { SocketProvider } from '@/contexts/SocketContext'
import { ErrorBoundary } from '@/components/ErrorBoundary'

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  title: "CyberAI | Enterprise SOC Platform",
  description: "Real-time AI-powered threat detection and response system",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${inter.variable} ${jetbrains.variable}`}>
      <body className={inter.className} suppressHydrationWarning>
        <ErrorBoundary>
          <ToastProvider>
            <AuthProvider>
              <TenantProvider>
                <SocketProvider>
                  <OrchestratorProvider>
                    <ThemeProvider>
                      {children}
                    </ThemeProvider>
                  </OrchestratorProvider>
                </SocketProvider>
              </TenantProvider>
            </AuthProvider>
          </ToastProvider>
        </ErrorBoundary>
      </body>
    </html>
  );
}
