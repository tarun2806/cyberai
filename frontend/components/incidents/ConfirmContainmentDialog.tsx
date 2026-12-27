'use client'

import React from 'react'
import { PlaybookSummary } from '@/lib/types/api'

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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-red-500/40 rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
        <div className="flex items-center space-x-3 text-red-400">
          <svg className="w-7 h-7 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <h3 className="text-xl font-bold text-slate-100">Confirm Containment Action</h3>
        </div>

        <div className="space-y-2 text-sm text-slate-300">
          <p className="font-semibold text-slate-200">
            You are about to execute: <span className="text-red-400 font-bold">{playbook.name}</span>
          </p>
          {playbook.target_reference && (
            <div className="bg-slate-950 p-2.5 rounded border border-slate-800 font-mono text-xs">
              <span className="text-slate-400">Target ({playbook.target_type}): </span>
              <span className="text-amber-400 font-semibold">{playbook.target_reference}</span>
            </div>
          )}
          <p className="text-xs text-slate-400">
            This action may disrupt service connectivity or user access. High-impact containment requires explicit analyst authorization.
          </p>
        </div>

        <div className="flex items-center justify-end space-x-3 pt-4 border-t border-slate-800">
          <button
            type="button"
            onClick={onCancel}
            disabled={isSubmitting}
            className="px-4 py-2 text-sm font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 rounded-lg transition disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isSubmitting}
            className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-500 rounded-lg transition shadow-lg shadow-red-600/30 flex items-center space-x-2 disabled:opacity-50"
          >
            {isSubmitting ? (
              <>
                <svg className="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span>Executing...</span>
              </>
            ) : (
              <span>Confirm & Execute</span>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
