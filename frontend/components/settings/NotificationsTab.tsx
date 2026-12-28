'use client'

import React from 'react'

interface NotificationsState {
    emailAlerts: boolean
    pushNotifications: boolean
    threatAlerts: boolean
    weeklyReport: boolean
}

interface NotificationsTabProps {
    notifications: NotificationsState
    setNotifications: React.Dispatch<React.SetStateAction<NotificationsState>>
    saving: boolean
    onSave: () => void
    theme: Record<string, string>
    cardStyle: React.CSSProperties
    toggleStyle: (active: boolean) => React.CSSProperties
    toggleKnobStyle: (active: boolean) => React.CSSProperties
}

export function NotificationsTab({
    notifications,
    setNotifications,
    saving,
    onSave,
    theme: t,
    cardStyle,
    toggleStyle,
    toggleKnobStyle,
}: NotificationsTabProps) {
    return (
        <div style={cardStyle}>
            <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                Notification Preferences
            </h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {[
                    { key: 'emailAlerts', label: 'Email Alerts', desc: 'Receive security alerts via email' },
                    { key: 'pushNotifications', label: 'Push Notifications', desc: 'Get real-time browser notifications' },
                    { key: 'threatAlerts', label: 'Threat Alerts', desc: 'Immediate notification of detected threats' },
                    { key: 'weeklyReport', label: 'Weekly Report', desc: 'Receive weekly security summary' }
                ].map((item) => (
                    <div key={item.key} style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '16px',
                        background: t.bgInput,
                        borderRadius: '12px'
                    }}>
                        <div>
                            <div style={{ color: t.textPrimary, fontWeight: 600, marginBottom: '4px' }}>
                                {item.label}
                            </div>
                            <div style={{ color: t.textMuted, fontSize: '13px' }}>
                                {item.desc}
                            </div>
                        </div>
                        <div
                            style={toggleStyle(notifications[item.key as keyof NotificationsState])}
                            onClick={() => setNotifications({
                                ...notifications,
                                [item.key]: !notifications[item.key as keyof NotificationsState]
                            })}
                        >
                            <div style={toggleKnobStyle(notifications[item.key as keyof NotificationsState])} />
                        </div>
                    </div>
                ))}
            </div>

            <button
                onClick={onSave}
                disabled={saving}
                style={{
                    marginTop: '24px',
                    padding: '14px 28px',
                    borderRadius: '12px',
                    border: 'none',
                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                    color: 'white',
                    fontSize: '14px',
                    fontWeight: 700,
                    cursor: saving ? 'not-allowed' : 'pointer',
                    opacity: saving ? 0.7 : 1
                }}
            >
                {saving ? '⏳ Saving...' : '💾 Save Preferences'}
            </button>
        </div>
    )
}
