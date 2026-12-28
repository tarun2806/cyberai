import { test, expect, Page } from '@playwright/test'

const LIVE = process.env.E2E_LIVE_STACK === '1'
const API_BASE = process.env.E2E_API_URL || 'http://127.0.0.1:8000'

const USER_A = {
    email: process.env.E2E_USER_A_EMAIL || 'analyst-a@cyberai.test',
    password: process.env.E2E_USER_A_PASSWORD || 'CyberAiE2E!123',
    tenantId: 'e2e-tenant-a',
    tenantName: 'Acme E2E',
    incidentId: 'INC-E2E-A1',
}

const USER_B = {
    email: process.env.E2E_USER_B_EMAIL || 'analyst-b@cyberai.test',
    password: process.env.E2E_USER_B_PASSWORD || 'CyberAiE2E!123',
    tenantId: 'e2e-tenant-b',
    tenantName: 'Beta E2E',
    incidentId: 'INC-E2E-B1',
}

async function loginViaUI(page: Page, email: string, password: string) {
    await page.goto('/')
    await page.locator('input[type="email"]').fill(email)
    await page.locator('input[type="password"]').fill(password)
    await page.locator('button[type="submit"]').click()
}

async function getEmulatorToken(email: string, password: string): Promise<string> {
    const res = await fetch(
        'http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-api-key',
        {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password, returnSecureToken: true }),
        },
    )
    const body = (await res.json()) as { idToken?: string }
    if (!res.ok || !body.idToken) {
        throw new Error(`Failed to obtain emulator ID token for ${email}: HTTP ${res.status}`)
    }
    return body.idToken
}

test.describe('Live Authenticated Multi-Tenant Browser Acceptance (22 Scenarios)', () => {
    test.skip(!LIVE, 'Set E2E_LIVE_STACK=1 with Auth Emulator, FastAPI, and Next dev running')

    // --- 1-4: Unauthenticated & Auth Entry ---
    test('01: /login redirects cleanly to single landing/login page at /', async ({ page }) => {
        await page.goto('/login')
        await expect(page).toHaveURL(/\/$/, { timeout: 10000 })
        await expect(page.getByText(/Access Terminal/i).first()).toBeVisible()
    })

    test('02: unauthenticated direct access to /dashboard redirects to /', async ({ page }) => {
        await page.goto('/dashboard')
        await expect(page).toHaveURL(/\/($|login)/, { timeout: 10000 })
    })

    test('03: unauthenticated direct access to /dashboard/workspace redirects to /', async ({ page }) => {
        await page.goto('/dashboard/workspace')
        await expect(page).toHaveURL(/\/($|login)/, { timeout: 10000 })
    })

    test('04: invalid credentials rejected via real Firebase Auth Emulator UI', async ({ page }) => {
        await loginViaUI(page, USER_A.email, 'DefinitelyWrongPass!9')
        await expect(page).toHaveURL(/\/$/)
        await expect(page.getByText(/incorrect|invalid|wrong|failed|error|credential/i).first()).toBeVisible({ timeout: 10000 })
    })

    // --- 5-14: User A Authenticated Flows & Tenant A Isolation ---
    test('05: User A logs in via UI and lands on /dashboard', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
    })

    test('06: User A session persists across full page reload', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.reload()
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
    })

    test('07: User A sees only Tenant A workspace and incident INC-E2E-A1', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/dashboard/workspace')
        await expect(page.getByText(USER_A.tenantName).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_A.incidentId).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_B.tenantName)).toHaveCount(0)
        await expect(page.getByText(USER_B.incidentId)).toHaveCount(0)
    })

    test('08: User A incidents page shows INC-E2E-A1 and never leaks INC-E2E-B1', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/dashboard/incidents')
        await expect(page.getByText(USER_A.incidentId).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_B.incidentId)).toHaveCount(0)
    })

    test('09: User A logs page does not leak Tenant B incidents', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/dashboard/logs')
        await page.waitForTimeout(1000)
        await expect(page.getByText(USER_B.incidentId)).toHaveCount(0)
    })

    test('10: User A can view Tenant A incident detail page', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto(`/dashboard/incidents/${USER_A.incidentId}`)
        await expect(page).toHaveURL(new RegExp(USER_A.incidentId), { timeout: 15000 })
        await expect(page.getByText(USER_B.incidentId)).toHaveCount(0)
    })

    test('11: User A direct URL IDOR attempt to Tenant B incident does not expose Tenant B data', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto(`/dashboard/incidents/${USER_B.incidentId}`)
        await page.waitForTimeout(1500)
        await expect(page.getByText('10.20.1.5')).toHaveCount(0)
        await expect(page.getByText(USER_B.tenantName)).toHaveCount(0)
    })

    test('12: User A can navigate to phishing, malware, and network modules without crashing', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        for (const route of ['/dashboard/phishing', '/dashboard/malware', '/dashboard/network']) {
            await page.goto(route)
            await expect(page).toHaveURL(new RegExp(route), { timeout: 15000 })
            await expect(page.getByText('Beta E2E')).toHaveCount(0)
        }
    })

    test('13: User A can navigate to agent, ai-autopilot, and settings views without crashing', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        for (const route of ['/dashboard/agent', '/dashboard/ai-autopilot', '/dashboard/settings']) {
            await page.goto(route)
            await expect(page).toHaveURL(new RegExp(route), { timeout: 15000 })
        }
    })

    test('14: User A logout clears session and blocks subsequent protected route access', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        const disconnectBtn = page.getByRole('button', { name: /disconnect/i })
        await expect(disconnectBtn).toBeVisible({ timeout: 15000 })
        await disconnectBtn.click()
        await page.waitForTimeout(500)
        await page.goto('/dashboard/workspace')
        await expect(page).toHaveURL(/\/($|login)/, { timeout: 15000 })
    })

    // --- 15-18: User B Authenticated Flows & Tenant B Isolation ---
    test('15: User B logs in via UI and lands on /dashboard', async ({ page }) => {
        await loginViaUI(page, USER_B.email, USER_B.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
    })

    test('16: User B sees only Tenant B workspace and incident INC-E2E-B1', async ({ page }) => {
        await loginViaUI(page, USER_B.email, USER_B.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/dashboard/workspace')
        await expect(page.getByText(USER_B.tenantName).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_B.incidentId).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_A.tenantName)).toHaveCount(0)
        await expect(page.getByText(USER_A.incidentId)).toHaveCount(0)
    })

    test('17: User B incidents page shows INC-E2E-B1 and never leaks INC-E2E-A1', async ({ page }) => {
        await loginViaUI(page, USER_B.email, USER_B.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/dashboard/incidents')
        await expect(page.getByText(USER_B.incidentId).first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText(USER_A.incidentId)).toHaveCount(0)
    })

    test('18: User B direct URL IDOR attempt to Tenant A incident does not expose Tenant A data', async ({ page }) => {
        await loginViaUI(page, USER_B.email, USER_B.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto(`/dashboard/incidents/${USER_A.incidentId}`)
        await page.waitForTimeout(1500)
        await expect(page.getByText('10.10.1.5')).toHaveCount(0)
        await expect(page.getByText(USER_A.tenantName)).toHaveCount(0)
    })

    // --- 19-22: Forged Headers, Token Boundary & Cross-Tenant API / WS Isolation ---
    test('19: forged X-Tenant-ID header from User A targeting Tenant B is rejected with 403', async () => {
        const tokenA = await getEmulatorToken(USER_A.email, USER_A.password)
        const res = await fetch(`${API_BASE}/api/tenants/${USER_B.tenantId}/incidents`, {
            headers: {
                Authorization: `Bearer ${tokenA}`,
                'X-Tenant-ID': USER_B.tenantId,
            },
        })
        expect([401, 403]).toContain(res.status)
    })

    test('20: forged X-Tenant-ID header from User B targeting Tenant A is rejected with 403', async () => {
        const tokenB = await getEmulatorToken(USER_B.email, USER_B.password)
        const res = await fetch(`${API_BASE}/api/tenants/${USER_A.tenantId}/incidents`, {
            headers: {
                Authorization: `Bearer ${tokenB}`,
                'X-Tenant-ID': USER_A.tenantId,
            },
        })
        expect([401, 403]).toContain(res.status)
    })

    test('21: authenticated User A navigating directly to / after login redirects to /dashboard', async ({ page }) => {
        await loginViaUI(page, USER_A.email, USER_A.password)
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
        await page.goto('/')
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })
    })

    test('22: unauthenticated browser localStorage spoof tokens cannot bypass AuthGuard', async ({ page }) => {
        await page.goto('/')
        await page.evaluate(() => {
            window.localStorage.setItem('token', 'forged-token')
            window.localStorage.setItem('auth-bypass-token', 'true')
            window.localStorage.setItem('userRole', 'admin')
        })
        await page.goto('/dashboard')
        await expect(page).toHaveURL(/\/($|login)/, { timeout: 10000 })
    })
})
