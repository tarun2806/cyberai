import React from 'react'

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
    label?: string
    error?: string
}

export function Input({ label, error, className = '', ...props }: InputProps) {
    return (
        <div className="w-full">
            {label && <label className="block text-xs uppercase text-gray-400 tracking-wider mb-2">{label}</label>}
            <input
                className={`w-full bg-black/30 border ${error ? 'border-red-500/50' : 'border-white/10'} rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#00f2ff] transition-colors ${className}`}
                {...props}
            />
            {error && <span className="text-red-400 text-xs mt-1 block">{error}</span>}
        </div>
    )
}
