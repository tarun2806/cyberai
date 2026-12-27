import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator, Image, KeyboardAvoidingView, Platform, Dimensions } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { StatusBar } from 'expo-status-bar';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../theme/ThemeContext';
import { LucideShield, LucideLock, LucideUser, LucideArrowRight } from 'lucide-react-native';

const { width } = Dimensions.get('window');

export default function LoginScreen() {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const { login, isLoading } = useAuth();
    const { colors, theme } = useTheme();

    const handleLogin = async () => {
        try {
            await login(username, password);
        } catch (e) {
            alert('Login Failed: ' + e);
        }
    };

    return (
        <View style={styles.container}>
            <StatusBar style="light" />
            <LinearGradient
                colors={theme === 'dark' ? ['#0f172a', '#1e293b'] : ['#f1f5f9', '#ffffff']}
                style={styles.background}
            />

            <KeyboardAvoidingView
                behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
                style={styles.keyboardView}
            >
                <View style={styles.logoContainer}>
                    <View style={[styles.iconCircle, { shadowColor: colors.accent }]}>
                        <LinearGradient
                            colors={['#00f2ff', '#7000ff']}
                            style={styles.iconGradient}
                        >
                            <LucideShield color="#fff" size={40} />
                        </LinearGradient>
                    </View>
                    <Text style={[styles.title, { color: colors.textPrimary }]}>THREATFORGE</Text>
                    <Text style={[styles.subtitle, { color: colors.textMuted }]}>AI-POWERED CYBER DEFENSE</Text>
                </View>

                <View style={[styles.formContainer, { backgroundColor: colors.bgCard }]}>
                    <Text style={[styles.header, { color: colors.textPrimary }]}>Welcome Back</Text>

                    <View style={[styles.inputContainer, { backgroundColor: colors.bgPrimary, borderColor: colors.border }]}>
                        <LucideUser size={20} color={colors.textMuted} style={{ marginLeft: 12 }} />
                        <TextInput
                            placeholder="Username"
                            placeholderTextColor={colors.textMuted}
                            style={[styles.input, { color: colors.textPrimary }]}
                            value={username}
                            onChangeText={setUsername}
                            autoCapitalize="none"
                        />
                    </View>

                    <View style={[styles.inputContainer, { backgroundColor: colors.bgPrimary, borderColor: colors.border }]}>
                        <LucideLock size={20} color={colors.textMuted} style={{ marginLeft: 12 }} />
                        <TextInput
                            placeholder="Password"
                            placeholderTextColor={colors.textMuted}
                            style={[styles.input, { color: colors.textPrimary }]}
                            value={password}
                            onChangeText={setPassword}
                            secureTextEntry
                        />
                    </View>

                    <TouchableOpacity
                        style={[styles.loginButton, { shadowColor: colors.primary }]}
                        onPress={handleLogin}
                        disabled={isLoading}
                    >
                        {isLoading ? (
                            <ActivityIndicator color="#fff" />
                        ) : (
                            <LinearGradient
                                colors={['#2563eb', '#7000ff']}
                                start={{ x: 0, y: 0 }}
                                end={{ x: 1, y: 0 }}
                                style={styles.buttonGradient}
                            >
                                <Text style={styles.buttonText}>LOGIN SYSTEM</Text>
                                <LucideArrowRight size={20} color="#fff" />
                            </LinearGradient>
                        )}
                    </TouchableOpacity>

                    <View style={styles.footer}>
                        <Text style={[styles.footerText, { color: colors.textMuted }]}>
                            Use 'admin' / '123' for demo access
                        </Text>
                    </View>
                </View>
            </KeyboardAvoidingView>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        alignItems: 'center',
        justifyContent: 'center',
    },
    background: {
        position: 'absolute',
        left: 0,
        right: 0,
        top: 0,
        bottom: 0,
    },
    keyboardView: {
        width: '100%',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 20
    },
    logoContainer: {
        alignItems: 'center',
        marginBottom: 40
    },
    iconCircle: {
        width: 80,
        height: 80,
        borderRadius: 25,
        marginBottom: 20,
        shadowOffset: { width: 0, height: 10 },
        shadowOpacity: 0.5,
        shadowRadius: 20,
        elevation: 10,
    },
    iconGradient: {
        flex: 1,
        borderRadius: 25,
        alignItems: 'center',
        justifyContent: 'center'
    },
    title: {
        fontSize: 28,
        fontWeight: '900',
        letterSpacing: 2,
    },
    subtitle: {
        fontSize: 10,
        fontWeight: '600',
        letterSpacing: 4,
        marginTop: 5,
    },
    formContainer: {
        width: '100%',
        maxWidth: 400,
        padding: 30,
        borderRadius: 24,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 20 },
        shadowOpacity: 0.1,
        shadowRadius: 30,
        elevation: 5,
    },
    header: {
        fontSize: 22,
        fontWeight: 'bold',
        marginBottom: 25,
    },
    inputContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        borderRadius: 12,
        borderWidth: 1,
        marginBottom: 16,
        height: 56,
    },
    input: {
        flex: 1,
        paddingHorizontal: 15,
        fontSize: 16,
        height: '100%',
    },
    loginButton: {
        marginTop: 10,
        height: 56,
        borderRadius: 14,
        shadowOffset: { width: 0, height: 8 },
        shadowOpacity: 0.3,
        shadowRadius: 15,
        elevation: 8,
    },
    buttonGradient: {
        flex: 1,
        borderRadius: 14,
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 10
    },
    buttonText: {
        color: 'white',
        fontSize: 16,
        fontWeight: '700',
        letterSpacing: 1
    },
    footer: {
        marginTop: 20,
        alignItems: 'center'
    },
    footerText: {
        fontSize: 12
    }
});
