"use client"
import React, { useEffect } from 'react'
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-react'
import { cn } from '@/lib/utils'

export type ToastType = 'success' | 'error' | 'warning' | 'info'

interface ToastProps {
  id: string
  type: ToastType
  message: string
  duration?: number
  onClose: (id: string) => void
}

export function Toast({ id, type, message, duration = 5000, onClose }: ToastProps) {
  useEffect(() => {
    const timer = setTimeout(() => {
      onClose(id)
    }, duration)
    return () => clearTimeout(timer)
  }, [id, duration, onClose])

  const config: Record<ToastType, { icon: React.ElementType; iconColor: string; bar: string }> = {
    success: { icon: CheckCircle2, iconColor: 'text-emerald-400', bar: 'bg-emerald-400' },
    error: { icon: AlertCircle, iconColor: 'text-red-400', bar: 'bg-red-400' },
    warning: { icon: AlertTriangle, iconColor: 'text-amber-400', bar: 'bg-amber-400' },
    info: { icon: Info, iconColor: 'text-accent', bar: 'bg-accent' },
  }

  const { icon: Icon, iconColor, bar } = config[type]

  return (
    <div className="overlay-surface relative flex items-center gap-3 w-[340px] max-w-[calc(100vw-2rem)] overflow-hidden animate-slide-up">
      <div className={cn('absolute left-0 top-0 bottom-0 w-[3px]', bar)} />
      <div className="pl-4 pr-3 py-3.5 flex items-center gap-3 flex-1 min-w-0">
        <Icon size={18} className={cn('shrink-0', iconColor)} />
        <p className="flex-1 text-[13px] font-medium text-ink-100 leading-snug">{message}</p>
        <button
          onClick={() => onClose(id)}
          aria-label="Dismiss notification"
          className="shrink-0 p-1 rounded-md text-ink-500 hover:text-white hover:bg-white/10 transition-colors"
        >
          <X size={14} />
        </button>
      </div>
    </div>
  )
}

interface ToastContainerProps {
  toasts: Array<{ id: string; type: ToastType; message: string }>
  onClose: (id: string) => void
}

export function ToastContainer({ toasts, onClose }: ToastContainerProps) {
  if (toasts.length === 0) return null

  return (
    <div className="fixed top-4 right-4 z-[100] flex flex-col gap-2.5">
      {toasts.map(toast => (
        <Toast key={toast.id} {...toast} onClose={onClose} />
      ))}
    </div>
  )
}
