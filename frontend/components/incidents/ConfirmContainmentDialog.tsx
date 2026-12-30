'use client'

import React from 'react'
import { PlaybookSummary } from '@/lib/types/api'
import { TriangleAlert } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ConfirmContainmentDialogProps {
  isOpen: boolean
  playbook: PlaybookSummary | null
  onConfirm: () => void
  onCancel: () => void
  isSubmitting: boolean
}

export const ConfirmContainmentDialog: React.FC<ConfirmContainmentDialogProps> = ({
  isOpen,
  playbook,
  onConfirm,
  onCancel,
  isSubmitting,
}) => {
  if (!isOpen || !playbook) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 animate-fadeIn">
      <div className="panel w-full max-w-md p-6 space-y-4 animate-scale-in border-red-400/30">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-400/10 border border-red-400/25 flex items-center justify-center shrink-0">
            <TriangleAlert className="w-5 h-5 text-red-300" />
          </div>
          <h3 className="text-[16px] font-bold text-ink-100">Confirm containment action</h3>
        </div>

        <div className="space-y-2.5 text-[13px] text-ink-300">
          <p className="font-semibold text-ink-100">
            You are about to execute: <span className="text-red-300 font-bold">{playbook.name}</span>
          </p>
          {playbook.target_reference && (
            <div className="bg-void/70 p-2.5 rounded-lg border border-line font-mono text-[11px]">
              <span className="text-ink-500">Target ({playbook.target_type}): </span>
              <span className="text-amber-300 font-semibold">{playbook.target_reference}</span>
            </div>
          )}
          <p className="text-[11px] text-ink-500 leading-relaxed">
            This action may disrupt service connectivity or user access. High-impact containment requires explicit analyst authorization.
          </p>
        </div>

        <div className="flex items-center justify-end gap-2.5 pt-4 border-t border-line-subtle">
          <button
            type="button"
            onClick={onCancel}
            disabled={isSubmitting}
            className="px-4 py-2 text-[12px] font-semibold text-ink-300 bg-white/[0.05] border border-line rounded-lg hover:bg-white/[0.08] hover:text-white transition-all disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isSubmitting}
            className={cn(
              'px-4 py-2 text-[12px] font-bold text-white rounded-lg transition-all flex items-center gap-2 disabled:opacity-50',
              'bg-red-400/90 hover:bg-red-300 shadow-[0_0_16px_rgba(248,113,113,0.2)]'
            )}
          >
            {isSubmitting ? (
              <>
                <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span>Executing…</span>
              </>
            ) : (
              <span>Confirm &amp; execute</span>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
