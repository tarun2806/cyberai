import React, { useState } from 'react';
import { View, Text, ScrollView, StyleSheet, RefreshControl, Dimensions, TouchableOpacity } from 'react-native';
import { useTheme } from '../theme/ThemeContext';
import { LucideShieldAlert, LucideActivity, LucideGlobe, LucideBug, LucideSearch } from 'lucide-react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useAuth } from '../context/AuthContext';

const { width } = Dimensions.get('window');

const StatCard = ({ title, value, color, icon: Icon }: any) => {
    const { colors, theme } = useTheme();
    return (
        <View style={[styles.statCard, { backgroundColor: colors.bgCard }]}>
            <View style={[styles.iconBox, { backgroundColor: `${color}20` }]}>
                <Icon size={24} color={color} />
            </View>
            <View>
                <Text style={[styles.statValue, { color: colors.textPrimary }]}>{value}</Text>
                <Text style={[styles.statTitle, { color: colors.textSecondary }]}>{title}</Text>
            </View>
        </View>
    );
};

export default function DashboardScreen() {
    const { colors, theme } = useTheme();
    const { user, logout } = useAuth();
    const [refreshing, setRefreshing] = useState(false);

    const onRefresh = React.useCallback(() => {
        setRefreshing(true);
        setTimeout(() => setRefreshing(false), 2000);
    }, []);

    return (
        <View style={[styles.container, { backgroundColor: colors.bgPrimary }]}>
            <LinearGradient
                colors={theme === 'dark' ? ['#0f172a', '#1e293b'] : ['#f1f5f9', '#ffffff']}
                style={StyleSheet.absoluteFill}
            />

            <View style={[styles.header, { borderBottomColor: colors.border }]}>
                <View>
                    <Text style={[styles.greeting, { color: colors.textSecondary }]}>Welcome Back,</Text>
                    <Text style={[styles.username, { color: colors.textPrimary }]}>{user?.username || 'Commander'}</Text>
                </View>
                <TouchableOpacity onPress={logout} style={[styles.logoutBtn, { backgroundColor: `${colors.danger}20` }]}>
                    <Text style={{ color: colors.danger, fontWeight: '700', fontSize: 12 }}>LOGOUT</Text>
                </TouchableOpacity>
            </View>

            <ScrollView
                contentContainerStyle={styles.scrollContent}
                refreshControl={
                    <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.primary} />
                }
            >
                <View style={styles.statusDisplay}>
                    <View style={[styles.statusDot, { backgroundColor: colors.success }]} />
                    <Text style={[styles.statusText, { color: colors.success }]}>SYSTEMS OPERATIONAL</Text>
                </View>

                <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Threat Overview</Text>

                <View style={styles.grid}>
                    <StatCard title="Threats Detected" value="47" color={colors.danger} icon={LucideShieldAlert} />
                    <StatCard title="Phishing Attempts" value="1,847" color={colors.warning} icon={LucideSearch} />
                    <StatCard title="Malware Blocked" value="12" color={colors.primary} icon={LucideBug} />
                    <StatCard title="Network Load" value="23%" color={colors.success} icon={LucideGlobe} />
                </View>

                <Text style={[styles.sectionTitle, { color: colors.textPrimary, marginTop: 24 }]}>Recent Activity</Text>

                <View style={[styles.alertCard, { backgroundColor: colors.bgCard }]}>
                    <View style={styles.alertHeader}>
                        <View style={[styles.badge, { backgroundColor: `${colors.danger}20` }]}>
                            <Text style={[styles.badgeText, { color: colors.danger }]}>CRITICAL</Text>
                        </View>
                        <Text style={[styles.time, { color: colors.textMuted }]}>2m ago</Text>
                    </View>
                    <Text style={[styles.alertTitle, { color: colors.textPrimary }]}>Malware Detected</Text>
                    <Text style={[styles.alertDesc, { color: colors.textSecondary }]}>Trojan.Win32.Generic blocked in invoice.exe</Text>
                </View>

                <View style={[styles.alertCard, { backgroundColor: colors.bgCard }]}>
                    <View style={styles.alertHeader}>
                        <View style={[styles.badge, { backgroundColor: `${colors.warning}20` }]}>
                            <Text style={[styles.badgeText, { color: colors.warning }]}>HIGH</Text>
                        </View>
                        <Text style={[styles.time, { color: colors.textMuted }]}>15m ago</Text>
                    </View>
                    <Text style={[styles.alertTitle, { color: colors.textPrimary }]}>Phishing URL Blocked</Text>
                    <Text style={[styles.alertDesc, { color: colors.textSecondary }]}>Access to secure-login-paypal.com denied</Text>
                </View>

                <View style={[styles.alertCard, { backgroundColor: colors.bgCard }]}>
                    <View style={styles.alertHeader}>
                        <View style={[styles.badge, { backgroundColor: `${colors.primary}20` }]}>
                            <Text style={[styles.badgeText, { color: colors.primary }]}>INFO</Text>
                        </View>
                        <Text style={[styles.time, { color: colors.textMuted }]}>1h ago</Text>
                    </View>
                    <Text style={[styles.alertTitle, { color: colors.textPrimary }]}>System Update</Text>
                    <Text style={[styles.alertDesc, { color: colors.textSecondary }]}>Threat signatures database updated v2.4.5</Text>
                </View>

            </ScrollView>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
    },
    header: {
        paddingTop: 60,
        paddingHorizontal: 20,
        paddingBottom: 20,
        borderBottomWidth: 1,
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center'
    },
    greeting: {
        fontSize: 14,
        fontWeight: '500'
    },
    username: {
        fontSize: 24,
        fontWeight: '800'
    },
    logoutBtn: {
        paddingVertical: 8,
        paddingHorizontal: 16,
        borderRadius: 8,
    },
    scrollContent: {
        padding: 20,
    },
    statusDisplay: {
        flexDirection: 'row',
        alignItems: 'center',
        backgroundColor: 'rgba(16, 185, 129, 0.1)',
        alignSelf: 'flex-start',
        paddingVertical: 6,
        paddingHorizontal: 12,
        borderRadius: 20,
        marginBottom: 24
    },
    statusDot: {
        width: 8,
        height: 8,
        borderRadius: 4,
        marginRight: 8
    },
    statusText: {
        fontSize: 10,
        fontWeight: '700',
        letterSpacing: 1
    },
    sectionTitle: {
        fontSize: 18,
        fontWeight: '700',
        marginBottom: 16
    },
    grid: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: 12,
    },
    statCard: {
        width: (width - 52) / 2,
        padding: 16,
        borderRadius: 16,
        gap: 12
    },
    iconBox: {
        width: 40,
        height: 40,
        borderRadius: 10,
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: 8
    },
    statValue: {
        fontSize: 24,
        fontWeight: '800',
    },
    statTitle: {
        fontSize: 12,
        fontWeight: '500',
    },
    alertCard: {
        padding: 16,
        borderRadius: 16,
        marginBottom: 12
    },
    alertHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 8
    },
    badge: {
        paddingVertical: 4,
        paddingHorizontal: 8,
        borderRadius: 6
    },
    badgeText: {
        fontSize: 10,
        fontWeight: '700'
    },
    time: {
        fontSize: 12
    },
    alertTitle: {
        fontSize: 16,
        fontWeight: '700',
        marginBottom: 4
    },
    alertDesc: {
        fontSize: 14,
        lineHeight: 20
    }
});
