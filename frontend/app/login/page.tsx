"use client"
import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import {
    loginWithEmail,
    registerWithEmail,
    resetPassword,
    resendVerificationEmail
} from '@/lib/firebase'

type AuthMode = 'login' | 'register' | 'forgot-password' | 'verify-email'

export default function LoginPage() {
    const [mode, setMode] = useState<AuthMode>('login')
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [confirmPassword, setConfirmPassword] = useState('')
    const [displayName, setDisplayName] = useState('')
    const [error, setError] = useState('')
    const [success, setSuccess] = useState('')
    const [loading, setLoading] = useState(false)
    const [showPassword, setShowPassword] = useState(false)
    const [resendingVerification, setResendingVerification] = useState(false)
    const router = useRouter()

    useEffect(() => {
        router.replace('/')
    }, [router])

    useEffect(() => {
        setError('')
        setSuccess('')
    }, [mode])

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')
        setSuccess('')
        setLoading(true)

        const { user, profile, error: loginError } = await loginWithEmail(email, password)
        setLoading(false)

        if (loginError) {
            setError(loginError)
            return
        }

        if (user && !user.emailVerified) {
            setMode('verify-email')
            setSuccess('Please verify your email before logging in')
            return
        }

        if (user && profile) {
            // Store user info
            localStorage.setItem('token', await user.getIdToken())
            localStorage.setItem('userRole', profile.role)
            localStorage.setItem('username', profile.displayName)
            localStorage.setItem('userEmail', profile.email)
            localStorage.setItem('userId', profile.uid)

            setSuccess('Login successful! Redirecting...')
            setTimeout(() => router.push('/'), 1000)
        }
    }

    const handleRegister = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')
        setSuccess('')

        if (!displayName.trim()) {
            setError('Please enter your name')
            return
        }

        if (password !== confirmPassword) {
            setError('Passwords do not match')
            return
        }

        if (password.length < 6) {
            setError('Password must be at least 6 characters')
            return
        }

        setLoading(true)

        const { user, error: registerError } = await registerWithEmail(email, password, displayName)
        setLoading(false)

        if (registerError) {
            setError(registerError)
            return
        }

        if (user) {
            setSuccess('Account created! Please check your email to verify your account.')
            setMode('verify-email')
        }
    }

    const handleForgotPassword = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')
        setSuccess('')

        if (!email) {
            setError('Please enter your email')
            return
        }

        setLoading(true)
        const { success: resetSuccess, error: resetError } = await resetPassword(email)
        setLoading(false)

        if (resetError) {
            setError(resetError)
            return
        }

        if (resetSuccess) {
            setSuccess('Password reset link sent! Check your inbox.')
        }
    }

    const handleResendVerification = async () => {
        setResendingVerification(true)
        setError('')
        const { success: sent, error: sendError } = await resendVerificationEmail()
        setResendingVerification(false)

        if (sendError) {
            setError(sendError)
        } else if (sent) {
            setSuccess('Verification email sent! Check your inbox.')
        }
    }

    return (
        <div style={{
            minHeight: '100vh',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'linear-gradient(135deg, #0a0e17 0%, #1a1f2e 50%, #0d1321 100%)',
            position: 'relative',
            overflow: 'hidden',
            fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
        }}>
            {/* Animated Background */}
            <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
                <div style={{
                    position: 'absolute',
                    top: '-20%',
                    left: '-10%',
                    width: '50%',
                    height: '50%',
                    background: 'radial-gradient(circle, rgba(0, 242, 255, 0.15) 0%, transparent 70%)',
                    animation: 'pulse 8s ease-in-out infinite',
                    borderRadius: '50%'
                }} />
                <div style={{
                    position: 'absolute',
                    bottom: '-20%',
                    right: '-10%',
                    width: '60%',
                    height: '60%',
                    background: 'radial-gradient(circle, rgba(112, 0, 255, 0.15) 0%, transparent 70%)',
                    animation: 'pulse 10s ease-in-out infinite',
                    animationDelay: '2s',
                    borderRadius: '50%'
                }} />
                <div style={{
                    position: 'absolute',
                    top: '40%',
                    left: '60%',
                    width: '30%',
                    height: '30%',
                    background: 'radial-gradient(circle, rgba(255, 0, 128, 0.1) 0%, transparent 70%)',
                    animation: 'pulse 6s ease-in-out infinite',
                    animationDelay: '4s',
                    borderRadius: '50%'
                }} />

                {/* Grid Pattern */}
                <div style={{
                    position: 'absolute',
                    inset: 0,
                    opacity: 0.03,
                    backgroundImage: `
                        linear-gradient(rgba(0, 242, 255, 1) 1px, transparent 1px),
                        linear-gradient(90deg, rgba(0, 242, 255, 1) 1px, transparent 1px)
                    `,
                    backgroundSize: '60px 60px'
                }} />

                {/* Floating Particles */}
                {[...Array(15)].map((_, i) => (
                    <div key={i} style={{
                        position: 'absolute',
                        width: '4px',
                        height: '4px',
                        background: i % 2 === 0 ? '#00f2ff' : '#7000ff',
                        borderRadius: '50%',
                        left: `${10 + (i * 6)}%`,
                        top: `${10 + (i * 5)}%`,
                        opacity: 0.5,
                        animation: `floatParticle ${5 + i}s ease-in-out infinite`,
                        animationDelay: `${i * 0.5}s`
                    }} />
                ))}
            </div>

            {/* Login Card */}
            <div style={{
                width: '100%',
                maxWidth: '440px',
                margin: '20px',
                position: 'relative',
                zIndex: 10
            }}>
                {/* Glow Effect Behind Card */}
                <div style={{
                    position: 'absolute',
                    inset: '-2px',
                    background: 'linear-gradient(135deg, rgba(0, 242, 255, 0.3), rgba(112, 0, 255, 0.3), rgba(255, 0, 128, 0.2))',
                    borderRadius: '28px',
                    filter: 'blur(20px)',
                    opacity: 0.5
                }} />

                {/* Main Card */}
                <div style={{
                    position: 'relative',
                    background: 'linear-gradient(135deg, rgba(20, 25, 40, 0.9) 0%, rgba(15, 20, 35, 0.95) 100%)',
                    backdropFilter: 'blur(20px)',
                    borderRadius: '24px',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    padding: '48px 40px',
                    boxShadow: '0 25px 50px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.1)'
                }}>
                    {/* Logo & Title */}
                    <div style={{ textAlign: 'center', marginBottom: '36px' }}>
                        <div style={{
                            width: '80px',
                            height: '80px',
                            margin: '0 auto 20px',
                            position: 'relative'
                        }}>
                            <div style={{
                                width: '100%',
                                height: '100%',
                                background: 'linear-gradient(135deg, #00f2ff 0%, #7000ff 50%, #ff0080 100%)',
                                borderRadius: '20px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                boxShadow: '0 10px 40px rgba(0, 242, 255, 0.3)',
                                transform: 'rotate(3deg)'
                            }}>
                                <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                                </svg>
                            </div>
                            <div style={{
                                position: 'absolute',
                                top: '-4px',
                                right: '-4px',
                                width: '16px',
                                height: '16px',
                                background: '#00ff9d',
                                borderRadius: '50%',
                                border: '3px solid #0a0e17',
                                animation: 'pulse 2s ease-in-out infinite'
                            }} />
                        </div>

                        <h1 style={{
                            fontSize: '32px',
                            fontWeight: 800,
                            letterSpacing: '3px',
                            margin: 0,
                            backgroundImage: 'linear-gradient(90deg, #ffffff 0%, #00f2ff 50%, #ffffff 100%)',
                            WebkitBackgroundClip: 'text',
                            WebkitTextFillColor: 'transparent',
                            backgroundClip: 'text'
                        }}>
                            THREATFORGE
                        </h1>
                        <p style={{
                            color: 'rgba(255, 255, 255, 0.5)',
                            fontSize: '14px',
                            marginTop: '8px',
                            letterSpacing: '2px',
                            textTransform: 'uppercase'
                        }}>
                            {mode === 'login' && 'Secure Access Gateway'}
                            {mode === 'register' && 'Create Your Account'}
                            {mode === 'forgot-password' && 'Password Recovery'}
                            {mode === 'verify-email' && 'Email Verification'}
                        </p>
                    </div>

                    {/* Back Button */}
                    {(mode === 'forgot-password' || mode === 'verify-email') && (
                        <button
                            onClick={() => setMode('login')}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                background: 'none',
                                border: 'none',
                                color: 'rgba(255, 255, 255, 0.6)',
                                fontSize: '14px',
                                cursor: 'pointer',
                                marginBottom: '20px',
                                padding: 0
                            }}
                        >
                            ← Back to Login
                        </button>
                    )}

                    {/* Mode Toggle */}
                    {(mode === 'login' || mode === 'register') && (
                        <div style={{
                            display: 'flex',
                            background: 'rgba(255, 255, 255, 0.05)',
                            borderRadius: '12px',
                            padding: '4px',
                            marginBottom: '28px'
                        }}>
                            <button
                                onClick={() => setMode('login')}
                                style={{
                                    flex: 1,
                                    padding: '12px',
                                    borderRadius: '10px',
                                    border: 'none',
                                    fontSize: '14px',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.3s ease',
                                    background: mode === 'login'
                                        ? 'linear-gradient(135deg, rgba(0, 242, 255, 0.2), rgba(112, 0, 255, 0.2))'
                                        : 'transparent',
                                    color: mode === 'login' ? '#00f2ff' : 'rgba(255, 255, 255, 0.5)',
                                    boxShadow: mode === 'login' ? '0 4px 15px rgba(0, 242, 255, 0.2)' : 'none'
                                }}
                            >
                                Sign In
                            </button>
                            <button
                                onClick={() => setMode('register')}
                                style={{
                                    flex: 1,
                                    padding: '12px',
                                    borderRadius: '10px',
                                    border: 'none',
                                    fontSize: '14px',
                                    fontWeight: 600,
                                    cursor: 'pointer',
                                    transition: 'all 0.3s ease',
                                    background: mode === 'register'
                                        ? 'linear-gradient(135deg, rgba(0, 242, 255, 0.2), rgba(112, 0, 255, 0.2))'
                                        : 'transparent',
                                    color: mode === 'register' ? '#00f2ff' : 'rgba(255, 255, 255, 0.5)',
                                    boxShadow: mode === 'register' ? '0 4px 15px rgba(0, 242, 255, 0.2)' : 'none'
                                }}
                            >
                                Register
                            </button>
                        </div>
                    )}

                    {/* Login Form */}
                    {mode === 'login' && (
                        <form onSubmit={handleLogin}>
                            <div style={{ marginBottom: '20px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>📧</span>
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        placeholder="Email Address"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 16px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                </div>
                            </div>

                            <div style={{ marginBottom: '16px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>🔒</span>
                                    <input
                                        type={showPassword ? 'text' : 'password'}
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        placeholder="Password"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 48px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        style={{
                                            position: 'absolute',
                                            right: '16px',
                                            top: '50%',
                                            transform: 'translateY(-50%)',
                                            background: 'none',
                                            border: 'none',
                                            color: 'rgba(255, 255, 255, 0.4)',
                                            cursor: 'pointer',
                                            fontSize: '16px'
                                        }}
                                    >
                                        {showPassword ? '🙈' : '👁️'}
                                    </button>
                                </div>
                            </div>

                            <div style={{ textAlign: 'right', marginBottom: '24px' }}>
                                <button
                                    type="button"
                                    onClick={() => setMode('forgot-password')}
                                    style={{
                                        background: 'none',
                                        border: 'none',
                                        color: '#00f2ff',
                                        fontSize: '13px',
                                        cursor: 'pointer'
                                    }}
                                >
                                    Forgot Password?
                                </button>
                            </div>

                            {error && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(255, 59, 48, 0.1)',
                                    border: '1px solid rgba(255, 59, 48, 0.3)',
                                    color: '#ff6b6b',
                                    fontSize: '14px',
                                    marginBottom: '20px',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '10px'
                                }}>
                                    ⚠️ {error}
                                </div>
                            )}

                            {success && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(0, 255, 157, 0.1)',
                                    border: '1px solid rgba(0, 255, 157, 0.3)',
                                    color: '#00ff9d',
                                    fontSize: '14px',
                                    marginBottom: '20px',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '10px'
                                }}>
                                    ✅ {success}
                                </div>
                            )}

                            <button
                                type="submit"
                                disabled={loading}
                                style={{
                                    width: '100%',
                                    padding: '16px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: 'linear-gradient(135deg, #00f2ff 0%, #7000ff 100%)',
                                    color: 'white',
                                    fontSize: '16px',
                                    fontWeight: 700,
                                    cursor: loading ? 'not-allowed' : 'pointer',
                                    opacity: loading ? 0.7 : 1,
                                    transition: 'all 0.3s ease',
                                    boxShadow: '0 10px 30px rgba(0, 242, 255, 0.3)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    gap: '10px'
                                }}
                            >
                                {loading ? (
                                    <>
                                        <div style={{
                                            width: '20px',
                                            height: '20px',
                                            border: '2px solid rgba(255,255,255,0.3)',
                                            borderTopColor: 'white',
                                            borderRadius: '50%',
                                            animation: 'spin 1s linear infinite'
                                        }} />
                                        Signing In...
                                    </>
                                ) : (
                                    <>🔐 Sign In with Firebase</>
                                )}
                            </button>
                        </form>
                    )}

                    {/* Register Form */}
                    {mode === 'register' && (
                        <form onSubmit={handleRegister}>
                            <div style={{ marginBottom: '16px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>👤</span>
                                    <input
                                        type="text"
                                        value={displayName}
                                        onChange={(e) => setDisplayName(e.target.value)}
                                        placeholder="Full Name"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 16px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                </div>
                            </div>

                            <div style={{ marginBottom: '16px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>📧</span>
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        placeholder="Email Address"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 16px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                </div>
                            </div>

                            <div style={{ marginBottom: '16px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>🔒</span>
                                    <input
                                        type={showPassword ? 'text' : 'password'}
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        placeholder="Password (min. 6 characters)"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 48px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        style={{
                                            position: 'absolute',
                                            right: '16px',
                                            top: '50%',
                                            transform: 'translateY(-50%)',
                                            background: 'none',
                                            border: 'none',
                                            color: 'rgba(255, 255, 255, 0.4)',
                                            cursor: 'pointer'
                                        }}
                                    >
                                        {showPassword ? '🙈' : '👁️'}
                                    </button>
                                </div>
                            </div>

                            <div style={{ marginBottom: '20px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>🔐</span>
                                    <input
                                        type="password"
                                        value={confirmPassword}
                                        onChange={(e) => setConfirmPassword(e.target.value)}
                                        placeholder="Confirm Password"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 16px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                </div>
                            </div>

                            <div style={{
                                padding: '14px',
                                borderRadius: '12px',
                                background: 'rgba(112, 0, 255, 0.1)',
                                border: '1px solid rgba(112, 0, 255, 0.2)',
                                marginBottom: '20px'
                            }}>
                                <p style={{ color: 'rgba(200, 180, 255, 0.8)', fontSize: '13px', margin: 0, textAlign: 'center' }}>
                                    🔐 All accounts start as standard users. Admin roles are assigned by administrators only.
                                </p>
                            </div>

                            {error && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(255, 59, 48, 0.1)',
                                    border: '1px solid rgba(255, 59, 48, 0.3)',
                                    color: '#ff6b6b',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    ⚠️ {error}
                                </div>
                            )}

                            {success && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(0, 255, 157, 0.1)',
                                    border: '1px solid rgba(0, 255, 157, 0.3)',
                                    color: '#00ff9d',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    ✅ {success}
                                </div>
                            )}

                            <button
                                type="submit"
                                disabled={loading}
                                style={{
                                    width: '100%',
                                    padding: '16px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: 'linear-gradient(135deg, #7000ff 0%, #ff0080 100%)',
                                    color: 'white',
                                    fontSize: '16px',
                                    fontWeight: 700,
                                    cursor: loading ? 'not-allowed' : 'pointer',
                                    opacity: loading ? 0.7 : 1,
                                    boxShadow: '0 10px 30px rgba(112, 0, 255, 0.3)'
                                }}
                            >
                                {loading ? 'Creating Account...' : '✨ Create Account'}
                            </button>
                        </form>
                    )}

                    {/* Forgot Password Form */}
                    {mode === 'forgot-password' && (
                        <form onSubmit={handleForgotPassword}>
                            <div style={{ textAlign: 'center', marginBottom: '24px' }}>
                                <div style={{
                                    width: '64px',
                                    height: '64px',
                                    borderRadius: '50%',
                                    background: 'rgba(0, 242, 255, 0.1)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    margin: '0 auto 16px',
                                    fontSize: '28px'
                                }}>📧</div>
                                <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: '14px', margin: 0 }}>
                                    Enter your email and we&apos;ll send you a reset link.
                                </p>
                            </div>

                            <div style={{ marginBottom: '20px' }}>
                                <div style={{
                                    position: 'relative',
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    borderRadius: '12px',
                                    border: '1px solid rgba(255, 255, 255, 0.1)'
                                }}>
                                    <span style={{
                                        position: 'absolute',
                                        left: '16px',
                                        top: '50%',
                                        transform: 'translateY(-50%)',
                                        color: 'rgba(255, 255, 255, 0.4)'
                                    }}>📧</span>
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        placeholder="Email Address"
                                        required
                                        style={{
                                            width: '100%',
                                            padding: '16px 16px 16px 48px',
                                            background: 'transparent',
                                            border: 'none',
                                            borderRadius: '12px',
                                            color: 'white',
                                            fontSize: '15px',
                                            outline: 'none'
                                        }}
                                    />
                                </div>
                            </div>

                            {error && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(255, 59, 48, 0.1)',
                                    border: '1px solid rgba(255, 59, 48, 0.3)',
                                    color: '#ff6b6b',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    ⚠️ {error}
                                </div>
                            )}

                            {success && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(0, 255, 157, 0.1)',
                                    border: '1px solid rgba(0, 255, 157, 0.3)',
                                    color: '#00ff9d',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    ✅ {success}
                                </div>
                            )}

                            <button
                                type="submit"
                                disabled={loading}
                                style={{
                                    width: '100%',
                                    padding: '16px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: 'linear-gradient(135deg, #00f2ff 0%, #7000ff 100%)',
                                    color: 'white',
                                    fontSize: '16px',
                                    fontWeight: 700,
                                    cursor: loading ? 'not-allowed' : 'pointer',
                                    opacity: loading ? 0.7 : 1
                                }}
                            >
                                {loading ? 'Sending...' : '📤 Send Reset Link'}
                            </button>
                        </form>
                    )}

                    {/* Email Verification */}
                    {mode === 'verify-email' && (
                        <div style={{ textAlign: 'center' }}>
                            <div style={{
                                width: '80px',
                                height: '80px',
                                borderRadius: '50%',
                                background: 'rgba(255, 200, 0, 0.1)',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                margin: '0 auto 20px',
                                fontSize: '40px'
                            }}>✉️</div>

                            <h3 style={{ color: 'white', fontSize: '20px', marginBottom: '12px' }}>
                                Verify Your Email
                            </h3>
                            <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: '14px', marginBottom: '24px' }}>
                                We&apos;ve sent a verification link to<br />
                                <span style={{ color: '#00f2ff', fontWeight: 600 }}>{email}</span>
                            </p>

                            {error && (
                                <div style={{
                                    padding: '14px 16px',
                                    borderRadius: '12px',
                                    background: 'rgba(255, 59, 48, 0.1)',
                                    border: '1px solid rgba(255, 59, 48, 0.3)',
                                    color: '#ff6b6b',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    {error}
                                </div>
                            )}

                            {success && (
                                <div style={{
                                    padding: '14px 16px',
                                    background: 'rgba(0, 255, 157, 0.1)',
                                    border: '1px solid rgba(0, 255, 157, 0.3)',
                                    borderRadius: '12px',
                                    color: '#00ff9d',
                                    fontSize: '14px',
                                    marginBottom: '20px'
                                }}>
                                    {success}
                                </div>
                            )}

                            <button
                                onClick={handleResendVerification}
                                disabled={resendingVerification}
                                style={{
                                    background: 'none',
                                    border: 'none',
                                    color: '#00f2ff',
                                    fontSize: '14px',
                                    cursor: 'pointer',
                                    marginBottom: '20px'
                                }}
                            >
                                {resendingVerification ? '⏳ Sending...' : '🔄 Resend Verification Email'}
                            </button>

                            <button
                                onClick={() => setMode('login')}
                                style={{
                                    width: '100%',
                                    padding: '16px',
                                    borderRadius: '12px',
                                    border: 'none',
                                    background: 'rgba(255, 255, 255, 0.1)',
                                    color: 'white',
                                    fontSize: '16px',
                                    fontWeight: 600,
                                    cursor: 'pointer'
                                }}
                            >
                                Back to Login
                            </button>
                        </div>
                    )}

                    {/* Footer */}
                    <div style={{
                        marginTop: '32px',
                        paddingTop: '24px',
                        borderTop: '1px solid rgba(255, 255, 255, 0.1)',
                        textAlign: 'center'
                    }}>
                        <p style={{ color: 'rgba(255, 255, 255, 0.4)', fontSize: '12px', margin: '0 0 12px' }}>
                            🔥 Powered by Firebase Authentication
                        </p>
                        <div style={{ display: 'flex', justifyContent: 'center', gap: '24px' }}>
                            <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'rgba(255,255,255,0.5)' }}>
                                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#00ff9d' }}></span>
                                256-bit SSL
                            </span>
                            <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'rgba(255,255,255,0.5)' }}>
                                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#00f2ff' }}></span>
                                Email Verified
                            </span>
                        </div>
                    </div>
                </div>
            </div>

            {/* CSS Animations */}
            <style jsx global>{`
                @keyframes pulse {
                    0%, 100% { opacity: 0.5; transform: scale(1); }
                    50% { opacity: 0.8; transform: scale(1.05); }
                }
                @keyframes spin {
                    to { transform: rotate(360deg); }
                }
                @keyframes floatParticle {
                    0%, 100% { transform: translateY(0) translateX(0); }
                    25% { transform: translateY(-20px) translateX(10px); }
                    50% { transform: translateY(0) translateX(20px); }
                    75% { transform: translateY(20px) translateX(10px); }
                }
                input::placeholder {
                    color: rgba(255, 255, 255, 0.3);
                }
                input:focus {
                    outline: none;
                }
            `}</style>
        </div>
    )
}
