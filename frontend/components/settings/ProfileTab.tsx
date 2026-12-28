'use client'

import React from 'react'

interface ProfileData {
    name: string
    email: string
    phone: string
    organization: string
}

interface ProfileTabProps {
    profileData: ProfileData
    setProfileData: React.Dispatch<React.SetStateAction<ProfileData>>
    isAdmin: boolean
    saving: boolean
    onSave: () => void
    theme: Record<string, string>
    cardStyle: React.CSSProperties
    inputStyle: React.CSSProperties
}

export function ProfileTab({
    profileData,
    setProfileData,
    isAdmin,
    saving,
    onSave,
    theme: t,
    cardStyle,
    inputStyle,
}: ProfileTabProps) {
    return (
        <div style={cardStyle}>
            <h3 style={{ color: t.textPrimary, fontSize: '20px', fontWeight: 700, marginBottom: '24px' }}>
                Profile Information
            </h3>

            <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '32px' }}>
                <div style={{
                    width: '80px',
                    height: '80px',
                    borderRadius: '20px',
                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '32px',
                    color: 'white',
                    fontWeight: 700
                }}>
                    {profileData.name.charAt(0).toUpperCase() || 'U'}
                </div>
                <div>
                    <div style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 600 }}>
                        {profileData.name || 'User'}
                    </div>
                    <div style={{
                        display: 'inline-block',
                        marginTop: '6px',
                        padding: '4px 12px',
                        borderRadius: '6px',
                        background: isAdmin ? `${t.secondary}20` : `${t.primary}20`,
                        color: isAdmin ? t.secondary : t.primary,
                        fontSize: '12px',
                        fontWeight: 600
                    }}>
                        {isAdmin ? '👑 Administrator' : '👤 User'}
                    </div>
                </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                <div>
                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                        Full Name
                    </label>
                    <input
                        type="text"
                        value={profileData.name}
                        onChange={(e) => setProfileData({ ...profileData, name: e.target.value })}
                        style={inputStyle}
                        placeholder="Your full name"
                    />
                </div>
                <div>
                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                        Email Address
                    </label>
                    <input
                        type="email"
                        value={profileData.email}
                        disabled
                        style={{ ...inputStyle, opacity: 0.6, cursor: 'not-allowed' }}
                    />
                    <p style={{ fontSize: '11px', color: t.textMuted, marginTop: '4px' }}>Email cannot be changed</p>
                </div>
                <div>
                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                        Phone Number
                    </label>
                    <input
                        type="tel"
                        value={profileData.phone}
                        onChange={(e) => setProfileData({ ...profileData, phone: e.target.value })}
                        placeholder="+1 (555) 000-0000"
                        style={inputStyle}
                    />
                </div>
                <div>
                    <label style={{ display: 'block', color: t.textMuted, fontSize: '13px', marginBottom: '8px' }}>
                        Organization
                    </label>
                    <input
                        type="text"
                        value={profileData.organization}
                        onChange={(e) => setProfileData({ ...profileData, organization: e.target.value })}
                        placeholder="Company Name"
                        style={inputStyle}
                    />
                </div>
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
                    opacity: saving ? 0.7 : 1,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px'
                }}
            >
                {saving ? '⏳ Saving...' : '💾 Save Changes'}
            </button>
        </div>
    )
}
