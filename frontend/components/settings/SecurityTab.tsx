'use client'

import React from 'react'

interface SecurityState {
    twoFactorEnabled: boolean
    sessionTimeout: string
    loginAlerts: boolean
}

interface PasswordFields {
    currentPassword: string
    newPassword: string
    confirmPassword: string
}

interface SecurityTabProps {
    security: SecurityState
    setSecurity: React.Dispatch<React.SetStateAction<SecurityState>>
    passwordFields: PasswordFields
    setPasswordFields: React.Dispatch<React.SetStateAction<PasswordFields>>
    saving: boolean
    onSaveSecurity: () => void
    onChangePassword: () => void
    theme: Record<string, string>
    cardStyle: React.CSSProperties
    inputStyle: React.CSSProperties
    toggleStyle: (active: boolean) => React.CSSProperties
    toggleKnobStyle: (active: boolean) => React.CSSProperties
}

export function SecurityTab({
    security,
    setSecurity,
    passwordFields,
    setPasswordFields,
    saving,
    onSaveSecurity,
    onChangePassword,
    theme: t,
    cardStyle,
    inputStyle,
    toggleStyle,
    toggleKnobStyle,
}: SecurityTabProps) {
    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div style={cardStyle}>
                <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                    Security Settings
                </h3>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                    <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '16px',
                        background: t.bgInput,
                        borderRadius: '12px'
                    }}>
                        <div>
                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                Two-Factor Authentication
                            </div>
                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                Add an extra layer of security to your account
                            </div>
                        </div>
                        <span style={{
                            color: '#e2e8f0',
                            background: '#334155',
                            padding: '6px 12px',
                            borderRadius: '6px',
                            fontSize: '12px',
                            fontWeight: 'bold',
                            textTransform: 'uppercase',
                            letterSpacing: '0.05em'
                        }}>
                            Coming Soon
                        </span>
                    </div>

                    <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '16px',
                        background: t.bgInput,
                        borderRadius: '12px'
                    }}>
                        <div>
                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                Login Alerts
                            </div>
                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                Get notified of new sign-ins
                            </div>
                        </div>
                        <div
                            style={toggleStyle(security.loginAlerts)}
                            onClick={() => setSecurity({ ...security, loginAlerts: !security.loginAlerts })}
                        >
                            <div style={toggleKnobStyle(security.loginAlerts)} />
                        </div>
                    </div>

                    <div style={{
                        padding: '16px',
                        background: t.bgInput,
                        borderRadius: '12px'
                    }}>
                        <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                            Session Timeout
                        </div>
                        <div style={{ color: t.textMuted, fontSize: '13px', marginBottom: '12px' }}>
                            Automatically log out after inactivity
                        </div>
                        <select
                            value={security.sessionTimeout}
                            onChange={(e) => setSecurity({ ...security, sessionTimeout: e.target.value })}
                            style={{ ...inputStyle, width: '200px', cursor: 'pointer' }}
                        >
                            <option value="15">15 minutes</option>
                            <option value="30">30 minutes</option>
                            <option value="60">1 hour</option>
                            <option value="240">4 hours</option>
                        </select>
                    </div>
                </div>
                <button
                    onClick={onSaveSecurity}
                    disabled={saving}
                    style={{
                        marginTop: '24px',
                        padding: '14px 28px',
                        borderRadius: '12px',
                        border: 'none',
                        background: t.primary,
                        color: 'white',
                        fontSize: '14px',
                        fontWeight: 700,
                        cursor: saving ? 'not-allowed' : 'pointer',
                        opacity: saving ? 0.7 : 1
                    }}
                >
                    {saving ? '⏳ Saving...' : 'Save Security Settings'}
                </button>
            </div>

            <div style={cardStyle}>
                <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, marginBottom: '16px' }}>
                    🔑 Change Password
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    <input
                        type="password"
                        placeholder="Current Password"
                        style={inputStyle}
                        value={passwordFields.currentPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, currentPassword: e.target.value })}
                    />
                    <input
                        type="password"
                        placeholder="New Password"
                        style={inputStyle}
                        value={passwordFields.newPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, newPassword: e.target.value })}
                    />
                    <input
                        type="password"
                        placeholder="Confirm New Password"
                        style={inputStyle}
                        value={passwordFields.confirmPassword}
                        onChange={(e) => setPasswordFields({ ...passwordFields, confirmPassword: e.target.value })}
                    />
                    <button
                        onClick={onChangePassword}
                        disabled={saving || !passwordFields.newPassword}
                        style={{
                            padding: '14px 28px',
                            borderRadius: '12px',
                            border: `1px solid ${t.border}`,
                            background: t.bgInput,
                            color: t.textPrimary,
                            fontSize: '14px',
                            fontWeight: 600,
                            cursor: saving ? 'not-allowed' : 'pointer',
                            width: 'fit-content'
                        }}
                    >
                        {saving ? '⏳ Updating...' : 'Update Password'}
                    </button>
                </div>
            </div>
        </div>
    )
}
