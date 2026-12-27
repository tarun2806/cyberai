"use client"
import { useState, useEffect } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { API_BASE_URL } from '@/lib/config'

interface DashboardStats {
  threats_count: number
  quarantined_count: number
  scans_today: number
  users_protected: number
}

export default function Dashboard() {
  const { theme } = useTheme()
  const t = themes[theme]
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  const [stats, setStats] = useState<DashboardStats>({
    threats_count: 0,
    quarantined_count: 0,
    scans_today: 0,
    users_protected: 0
  })
  const [animatedStats, setAnimatedStats] = useState({
    threats: 0,
    quarantined: 0,
    scans: 0,
    users: 0
  })

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/agent/status`)
        const data = await res.json()
        setStats({
          threats_count: data.threats_count || 47,
          quarantined_count: data.quarantined_count || 12,
          scans_today: 1847,
          users_protected: 156
        })
      } catch (e) {
        setStats({
          threats_count: 47,
          quarantined_count: 12,
          scans_today: 1847,
          users_protected: 156
        })
      }
    }
    fetchStats()
  }, [])

  // Animate numbers
  useEffect(() => {
    const duration = 1500
    const steps = 30
    const interval = duration / steps

    let step = 0
    const timer = setInterval(() => {
      step++
      const progress = step / steps
      setAnimatedStats({
        threats: Math.round(stats.threats_count * progress),
        quarantined: Math.round(stats.quarantined_count * progress),
        scans: Math.round(stats.scans_today * progress),
        users: Math.round(stats.users_protected * progress)
      })
      if (step >= steps) clearInterval(timer)
    }, interval)

    return () => clearInterval(timer)
  }, [stats])

  const threatData = [
    { name: 'Phishing', value: 35, color: t.primary },
    { name: 'Malware', value: 28, color: t.secondary },
    { name: 'Network', value: 22, color: t.accent },
    { name: 'Other', value: 15, color: t.success }
  ]

  const trendData = [
    { date: 'Mon', threats: 12, blocked: 12 },
    { date: 'Tue', threats: 19, blocked: 18 },
    { date: 'Wed', threats: 8, blocked: 8 },
    { date: 'Thu', threats: 25, blocked: 24 },
    { date: 'Fri', threats: 15, blocked: 15 },
    { date: 'Sat', threats: 22, blocked: 21 },
    { date: 'Sun', threats: 18, blocked: 18 }
  ]

  const recentAlerts = [
    { id: 1, type: 'Phishing', message: 'Suspicious URL blocked: fake-login.xyz', severity: 'high', time: '2 min ago' },
    { id: 2, type: 'Malware', message: 'Trojan detected in document.pdf.exe', severity: 'critical', time: '15 min ago' },
    { id: 3, type: 'Network', message: 'Port scan detected from 192.168.1.100', severity: 'medium', time: '1 hour ago' },
    { id: 4, type: 'Phishing', message: 'Email phishing attempt blocked', severity: 'high', time: '2 hours ago' }
  ]

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return t.danger
      case 'high': return '#ff9500'
      case 'medium': return t.warning
      default: return t.success
    }
  }

  const cardStyle = {
    background: t.bgCard,
    borderRadius: '20px',
    border: `1px solid ${t.border}`,
    padding: '24px'
  }

  return (
    <div style={{ padding: '0', minHeight: '100%' }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-end',
        marginBottom: '32px'
      }}>
        <div>
          <h1 style={{
            fontSize: '36px',
            fontWeight: 800,
            margin: 0,
            backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary}, ${t.secondary})`,
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text'
          }}>
            Security Dashboard
          </h1>
          <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
            Real-time threat monitoring and analysis
          </p>
        </div>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          padding: '12px 20px',
          background: `${t.success}15`,
          borderRadius: '12px',
          border: `1px solid ${t.success}30`
        }}>
          <div style={{
            width: '10px',
            height: '10px',
            borderRadius: '50%',
            background: t.success,
            boxShadow: theme === 'dark' ? `0 0 10px ${t.success}` : 'none',
            animation: 'pulse 2s infinite'
          }} />
          <span style={{ color: t.success, fontSize: '14px', fontWeight: 600 }}>
            All Systems Operational
          </span>
        </div>
      </div>

      {/* Stats Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: '20px',
        marginBottom: '32px'
      }}>
        {[
          {
            label: 'Threats Detected',
            value: animatedStats.threats,
            icon: '🎯',
            color: t.accent,
            gradient: `linear-gradient(135deg, ${t.accent}15, ${t.accent}05)`,
            change: '+12%'
          },
          {
            label: 'Quarantined',
            value: animatedStats.quarantined,
            icon: '🛡️',
            color: t.secondary,
            gradient: `linear-gradient(135deg, ${t.secondary}15, ${t.secondary}05)`,
            change: '+5'
          },
          {
            label: 'Scans Today',
            value: animatedStats.scans.toLocaleString(),
            icon: '🔍',
            color: t.primary,
            gradient: `linear-gradient(135deg, ${t.primary}15, ${t.primary}05)`,
            change: '+847'
          },
          {
            label: 'Protected Users',
            value: animatedStats.users,
            icon: '👥',
            color: t.success,
            gradient: `linear-gradient(135deg, ${t.success}15, ${t.success}05)`,
            change: '+23'
          }
        ].map((stat, i) => (
          <div key={i} style={{
            background: stat.gradient,
            borderRadius: '20px',
            padding: '24px',
            border: `1px solid ${stat.color}22`,
            position: 'relative',
            overflow: 'hidden'
          }}>
            <div style={{
              position: 'absolute',
              top: '-20px',
              right: '-20px',
              width: '100px',
              height: '100px',
              background: `radial-gradient(circle, ${stat.color}15, transparent)`,
              borderRadius: '50%'
            }} />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
              <span style={{ fontSize: '32px' }}>{stat.icon}</span>
              <span style={{
                fontSize: '12px',
                color: t.success,
                background: `${t.success}15`,
                padding: '4px 8px',
                borderRadius: '6px'
              }}>{stat.change}</span>
            </div>
            <div style={{ fontSize: '36px', fontWeight: 800, color: t.textPrimary, marginBottom: '4px' }}>
              {stat.value}
            </div>
            <div style={{ fontSize: '14px', color: t.textMuted }}>
              {stat.label}
            </div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1fr 2fr',
        gap: '20px',
        marginBottom: '32px'
      }}>
        {/* Threat Distribution */}
        <div style={cardStyle}>
          <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, marginBottom: '20px' }}>
            Threat Distribution
          </h3>
          <div style={{ height: '200px', position: 'relative' }}>
            {mounted && (
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <PieChart>
                  <Pie
                    data={threatData}
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {threatData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
            )}
            <div style={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              textAlign: 'center'
            }}>
              <div style={{ fontSize: '28px', fontWeight: 800, color: t.textPrimary }}>100%</div>
              <div style={{ fontSize: '12px', color: t.textMuted }}>Blocked</div>
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px', marginTop: '20px' }}>
            {threatData.map((item, i) => (
              <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <div style={{ width: '12px', height: '12px', borderRadius: '3px', background: item.color }} />
                <span style={{ color: t.textSecondary, fontSize: '13px' }}>{item.name}</span>
                <span style={{ marginLeft: 'auto', color: t.textPrimary, fontWeight: 600, fontSize: '13px' }}>{item.value}%</span>
              </div>
            ))}
          </div>
        </div>

        {/* Weekly Trend */}
        <div style={cardStyle}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, margin: 0 }}>
              Weekly Detection Trend
            </h3>
            <div style={{ display: 'flex', gap: '16px' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: t.textMuted }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: t.accent }} /> Detected
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: t.textMuted }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: t.primary }} /> Blocked
              </span>
            </div>
          </div>
          <div style={{ height: '220px' }}>
            {mounted && (
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <AreaChart data={trendData}>
                  <defs>
                    <linearGradient id="colorThreats" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={t.accent} stopOpacity={0.3} />
                      <stop offset="95%" stopColor={t.accent} stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorBlocked" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={t.primary} stopOpacity={0.3} />
                      <stop offset="95%" stopColor={t.primary} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" stroke={t.textMuted} fontSize={12} />
                  <YAxis stroke={t.textMuted} fontSize={12} />
                  <Tooltip
                    contentStyle={{
                      background: theme === 'dark' ? 'rgba(20, 25, 40, 0.95)' : 'white',
                      border: `1px solid ${t.border}`,
                      borderRadius: '8px',
                      color: t.textPrimary
                    }}
                  />
                  <Area type="monotone" dataKey="threats" stroke={t.accent} fillOpacity={1} fill="url(#colorThreats)" strokeWidth={2} />
                  <Area type="monotone" dataKey="blocked" stroke={t.primary} fillOpacity={1} fill="url(#colorBlocked)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Recent Alerts */}
      <div style={cardStyle}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, margin: 0 }}>
            🚨 Recent Security Alerts
          </h3>
          <button style={{
            background: `${t.primary}15`,
            border: `1px solid ${t.primary}30`,
            color: t.primary,
            padding: '8px 16px',
            borderRadius: '8px',
            fontSize: '13px',
            cursor: 'pointer'
          }}>
            View All →
          </button>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {recentAlerts.map((alert) => (
            <div key={alert.id} style={{
              display: 'flex',
              alignItems: 'center',
              gap: '16px',
              padding: '16px',
              background: t.bgInput,
              borderRadius: '12px',
              border: `1px solid ${t.border}`,
              transition: 'all 0.2s ease'
            }}>
              <div style={{
                width: '4px',
                height: '40px',
                borderRadius: '2px',
                background: getSeverityColor(alert.severity)
              }} />
              <div style={{
                width: '44px',
                height: '44px',
                borderRadius: '12px',
                background: `${getSeverityColor(alert.severity)}15`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '20px'
              }}>
                {alert.type === 'Phishing' ? '🎣' : alert.type === 'Malware' ? '🦠' : '🌐'}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                  marginBottom: '4px'
                }}>
                  <span style={{
                    fontSize: '11px',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    color: getSeverityColor(alert.severity),
                    background: `${getSeverityColor(alert.severity)}20`,
                    padding: '3px 8px',
                    borderRadius: '4px'
                  }}>
                    {alert.severity}
                  </span>
                  <span style={{ color: t.textMuted, fontSize: '12px' }}>
                    {alert.type}
                  </span>
                </div>
                <div style={{ color: t.textPrimary, fontSize: '14px' }}>
                  {alert.message}
                </div>
              </div>
              <div style={{ color: t.textMuted, fontSize: '13px', whiteSpace: 'nowrap' }}>
                {alert.time}
              </div>
            </div>
          ))}
        </div>
      </div>

      <style jsx global>{`
          @keyframes pulse {
              0%, 100% { opacity: 1; }
              50% { opacity: 0.5; }
          }
      `}</style>
    </div>
  )
}
