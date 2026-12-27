"use client"
import { useState, useEffect } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { 
    ShieldAlert, 
    Activity, 
    Users, 
    ArrowUpRight,
    Search,
    Lock,
    LucideIcon
} from 'lucide-react'
import { motion } from 'framer-motion'
import { ForensicBadge } from '@/components/ForensicBadge'
import { api } from '@/lib/api'
import { useSocket } from '@/contexts/SocketContext'

// Unused colors object removed

interface DashboardStats {
  threats_count: number
  quarantined_count: number
  scans_today: number
  users_protected: number
  pie_data?: Array<{ name: string, value: number, color: string }>
  trend_data?: Array<{ date: string, threats: number, blocked: number }>
}

interface StatCardProps {
    title: string
    value: number | string
    icon: LucideIcon
    color: 'cyan' | 'indigo' | 'emerald' | 'red' | 'orange' | 'amber'
    change: string
    delay: number
}

const StatCard = ({ title, value, icon: Icon, color, change, delay }: StatCardProps) => (
    <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay, duration: 0.5 }}
        className="relative group overflow-hidden bg-slate-900/50 backdrop-blur-md border border-slate-800 p-6 rounded-2xl hover:border-cyan-500/30 transition-all duration-300"
    >
        <div className={`absolute -right-6 -top-6 w-32 h-32 bg-${color}-500/10 rounded-full blur-2xl group-hover:bg-${color}-500/20 transition-all`} />
        
        <div className="flex justify-between items-start mb-4">
            <div className={`p-3 rounded-lg bg-${color}-500/10 border border-${color}-500/20`}>
                <Icon className={`w-6 h-6 text-${color}-500`} />
            </div>
            <div className="flex items-center gap-1 text-xs font-mono font-medium text-emerald-400 bg-emerald-500/10 px-2 py-1 rounded border border-emerald-500/20">
                <ArrowUpRight className="w-3 h-3" />
                {change}
            </div>
        </div>
        
        <div className="relative z-10">
            <h3 className="text-3xl font-black text-white mb-1 tracking-tight">{value}</h3>
            <p className="text-slate-400 text-sm font-medium">{title}</p>
        </div>
    </motion.div>
)

export const dynamic = 'force-dynamic'

export default function Dashboard() {
  const [mounted, setMounted] = useState(false)
  const [stats, setStats] = useState<DashboardStats>({
    threats_count: 0,
    quarantined_count: 0,
    scans_today: 0,
    users_protected: 0
  })
  const [threats, setThreats] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setMounted(true)
    async function fetchData() {
        try {
            const [statsData, historyData] = await Promise.all([
                api.get<DashboardStats>('/api/agent/status'),
                api.get<any[]>('/api/history?limit=5')
            ])
            setStats(statsData)
            setThreats(historyData || [])
            setError(null)
        } catch (err: any) {
            console.error("Dashboard fetch error:", err)
            setError(err.message || "Failed to load dashboard data")
        } finally {
            setLoading(false)
        }
    }
    fetchData()
  }, [])

  const { isConnected, lastEvent } = useSocket()
  
  useEffect(() => {
      if (lastEvent) {
          setThreats(prev => {
              // Avoid duplicates if eventId matches
              if (prev.some(t => t.id === lastEvent.id)) return prev;
              return [lastEvent, ...prev].slice(0, 50);
          })
      }
  }, [lastEvent])

  const pieData = stats.pie_data && stats.pie_data.length > 0 ? stats.pie_data : []
  const trendData = stats.trend_data && stats.trend_data.length > 0 ? stats.trend_data : []

  // Severity Helper
  const getSeverityStyle = (severity: string) => {
      switch(severity) {
          case 'critical': return 'text-red-500 bg-red-500/10 border-red-500/20'
          case 'high': return 'text-orange-500 bg-orange-500/10 border-orange-500/20'
          case 'medium': return 'text-amber-500 bg-amber-500/10 border-amber-500/20'
          default: return 'text-emerald-500 bg-emerald-500/10 border-emerald-500/20'
      }
  }

  return (
    <div className="space-y-8 pb-10">
        {/* Header Section */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
            <div>
                <h1 className="text-3xl font-black text-white tracking-tight leading-none mb-2">
                    Security <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-indigo-500">Overview</span>
                </h1>
                <p className="text-slate-400 font-medium">Real-time threat intelligence analysis</p>
            </div>
            
            <div className="flex items-center gap-4">
                <ForensicBadge />
                
                <div className="flex items-center gap-3 px-4 py-2 bg-slate-900/50 border border-slate-800 rounded-lg backdrop-blur-sm">
                    {isConnected ? (
                        <>
                            <span className="relative flex h-3 w-3">
                              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                              <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
                            </span>
                            <span className="text-sm font-bold text-slate-300">Connected</span>
                        </>
                    ) : (
                        <>
                            <span className="relative flex h-3 w-3">
                              <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                            </span>
                            <span className="text-sm font-bold text-slate-300">Disconnected</span>
                        </>
                    )}
                </div>
            </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <StatCard 
                title="Threats Neutralized" 
                value={stats.threats_count} 
                icon={ShieldAlert} 
                color="red" 
                change="+12%" 
                delay={0} 
            />
            <StatCard 
                title="Quarantined Files" 
                value={stats.quarantined_count} 
                icon={Lock} 
                color="orange" 
                change="+5%" 
                delay={0.1} 
            />
            <StatCard 
                title="Active Scans" 
                value={stats.scans_today.toLocaleString()} 
                icon={Search} 
                color="cyan" 
                change="+18%" 
                delay={0.2} 
            />
            <StatCard 
                title="Protected endpoints" 
                value={stats.users_protected} 
                icon={Users} 
                color="emerald" 
                change="+8%" 
                delay={0.3} 
            />
        </div>

        {/* Charts Section */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Trend Chart */}
            <motion.div 
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 }}
                className="lg:col-span-2 bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6 relative overflow-hidden group"
            >
                <div className="flex items-center justify-between mb-6">
                    <div>
                        <h3 className="text-lg font-bold text-white mb-1">Threat Detection Trends</h3>
                        <p className="text-sm text-slate-400">7-day rolling analysis</p>
                    </div>
                </div>
                
                <div className="h-[300px] w-full flex items-center justify-center">
                    {mounted && trendData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={trendData}>
                                <defs>
                                    <linearGradient id="colorThreats" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="colorBlocked" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                                <XAxis 
                                    dataKey="date" 
                                    stroke="#475569" 
                                    axisLine={false}
                                    tickLine={false}
                                    fontSize={12}
                                    dy={10}
                                />
                                <YAxis 
                                    stroke="#475569" 
                                    axisLine={false} 
                                    tickLine={false}
                                    fontSize={12}
                                />
                                <Tooltip
                                    contentStyle={{
                                        backgroundColor: '#0f172a',
                                        borderColor: '#1e293b',
                                        borderRadius: '12px',
                                        boxShadow: '0 10px 40px rgba(0,0,0,0.5)'
                                    }}
                                    itemStyle={{ color: '#bae6fd' }}
                                />
                                <Area 
                                    type="monotone" 
                                    dataKey="threats" 
                                    stroke="#6366f1" 
                                    strokeWidth={3}
                                    fillOpacity={1} 
                                    fill="url(#colorThreats)" 
                                />
                                <Area 
                                    type="monotone" 
                                    dataKey="blocked" 
                                    stroke="#06b6d4" 
                                    strokeWidth={3}
                                    fillOpacity={1} 
                                    fill="url(#colorBlocked)" 
                                />
                            </AreaChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="text-slate-500 font-medium">No data available</div>
                    )}
                </div>
            </motion.div>

            {/* Distribution Chart */}
            <motion.div 
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 }}
                className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl p-6 flex flex-col"
            >
                <h3 className="text-lg font-bold text-white mb-6">Attack Vectors</h3>
                <div className="flex-1 min-h-[200px] relative">
                    {mounted && pieData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                                <Pie
                                    data={pieData}
                                    innerRadius={60}
                                    outerRadius={80}
                                    paddingAngle={5}
                                    dataKey="value"
                                    stroke="none"
                                >
                                    {pieData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Pie>
                                <Tooltip 
                                    contentStyle={{
                                        backgroundColor: '#0f172a',
                                        borderColor: '#1e293b',
                                        borderRadius: '8px'
                                    }}
                                />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="absolute inset-0 flex items-center justify-center text-slate-500 font-medium">No data available</div>
                    )}
                    {pieData.length > 0 && (
                        <div className="absolute inset-0 flex items-center justify-center flex-col pointer-events-none">
                            <span className="text-3xl font-black text-white">100%</span>
                            <span className="text-xs text-slate-500 uppercase tracking-widest font-bold">Blocked</span>
                        </div>
                    )}
                </div>
                
                <div className="mt-8 space-y-3">
                    {pieData.map((item, i) => (
                        <div key={i} className="flex items-center gap-3">
                            <div className="w-2 h-2 rounded-full" style={{ backgroundColor: item.color }} />
                            <span className="text-slate-300 text-sm">{item.name}</span>
                            <div className="flex-1 h-px bg-slate-800 border-dashed border-b border-slate-600 mx-2 opacity-30" />
                            <span className="text-white font-bold text-sm">{item.value}%</span>
                        </div>
                    ))}
                </div>
            </motion.div>
        </div>

        {/* Recent Alerts */}
        <motion.div 
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="bg-slate-900/50 backdrop-blur-md border border-slate-800 rounded-2xl overflow-hidden"
        >
            <div className="p-6 border-b border-slate-800 flex items-center justify-between">
                <h3 className="text-lg font-bold text-white flex items-center gap-2">
                    <ShieldAlert className="w-5 h-5 text-red-500" />
                    Threat Feed
                </h3>
                <button className="text-xs font-mono font-bold text-cyan-400 hover:text-cyan-300 uppercase tracking-wide">
                    View Full Log →
                </button>
            </div>
            <div className="divide-y divide-slate-800/50">
                {loading ? (
                    <div className="p-8 text-center text-slate-400 font-mono">Loading active threats...</div>
                ) : error ? (
                    <div className="p-8 text-center text-red-400 font-mono">{error}</div>
                ) : threats.length === 0 ? (
                    <div className="p-8 text-center text-slate-400 font-mono">No threat events detected. System secure.</div>
                ) : threats.map((threat, i) => {
                    const isPhish = threat.explanation && threat.explanation.some((e: string) => e.toLowerCase().includes('phish') || e.toLowerCase().includes('url'));
                    const isMalware = threat.explanation && threat.explanation.some((e: string) => e.toLowerCase().includes('malware') || e.toLowerCase().includes('process') || e.toLowerCase().includes('file'));
                    const type = isPhish ? 'Phishing' : isMalware ? 'Malware' : 'Network';
                    const title = threat.action || 'Anomaly Detected';
                    const desc = threat.explanation && threat.explanation.length > 0 ? threat.explanation.join(' | ') : 'Behavioral anomaly detected';
                    const severity = (threat.severity || 'low').toLowerCase();
                    const time = new Date(threat.timestamp).toLocaleTimeString();
                    return (
                        <div key={threat.id || i} className="p-4 hover:bg-slate-800/30 transition-colors flex items-center gap-4 group">
                            <div className={`p-3 rounded-lg ${getSeverityStyle(severity)} bg-opacity-10`}>
                                <Activity className="w-5 h-5" />
                            </div>
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-3 mb-1">
                                    <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded border ${getSeverityStyle(severity)} bg-opacity-10 bg-transparent`}>
                                        {severity}
                                    </span>
                                    <span className="text-slate-400 text-xs font-medium">{type}</span>
                                    <span className="text-slate-600 text-xs ml-auto font-mono">{time}</span>
                                </div>
                                <h4 className="text-slate-200 font-bold text-sm truncate group-hover:text-cyan-400 transition-colors">{title}</h4>
                                <p className="text-slate-500 text-xs truncate">{desc}</p>
                            </div>
                        </div>
                    );
                })}
            </div>
        </motion.div>
    </div>
  )
}
