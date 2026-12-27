import React from 'react'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
    variant?: 'primary' | 'danger' | 'ghost'
    isLoading?: boolean
}

export function Button({
    children,
    variant = 'primary',
    isLoading = false,
    className = '',
    disabled,
    ...props
}: ButtonProps) {

    const baseStyles = "glass-button flex items-center justify-center gap-2"

    const variants = {
        primary: "", // Default from CSS
        danger: "danger", // CSS class .glass-button.danger
        ghost: "bg-transparent border-transparent text-gray-400 hover:text-white hover:bg-white/5 shadow-none"
    }

    return (
        <button
            className={`${baseStyles} ${variants[variant]} ${className} ${isLoading ? 'opacity-70 cursor-not-allowed' : ''}`}
            disabled={disabled || isLoading}
            {...props}
        >
            {isLoading && <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin"></div>}
            {children}
        </button>
    )
}
