import { test, expect } from '@playwright/test'

const LIVE = process.env.E2E_LIVE_STACK === '1'

test.describe('Live Authenticated Multi-Tenant Browser E2E (Firebase Emulator + Redis + FastAPI)', () => {
    test.skip(!LIVE, 'Set E2E_LIVE_STACK=1 with Redis, Auth Emulator, FastAPI, and Next dev running')

    async function loginViaUI(page: any, email: string, password: string) {
        await page.goto('/login')
        await page.locator('input[type="email"]').fill(email)
        await page.locator('input[type="password"]').fill(password)
        await page.locator('button[type="submit"]').click()
    }

    test('rejects invalid credentials via real Firebase Auth Emulator UI', async ({ page }) => {
        await loginViaUI(page, 'usera@e2e.test', 'DefinitelyWrongPass!9')
        await expect(page).toHaveURL(/\/login/)
        await expect(page.getByText(/incorrect|invalid|wrong|failed|error|credential/i).first()).toBeVisible({ timeout: 10000 })
    })

    test('User A logs in, persists session, sees ONLY Tenant A data, and logs out', async ({ page }) => {
        await loginViaUI(page, 'usera@e2e.test', 'E2ePasswordA!1')
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })

        // Session persists across reload
        await page.reload()
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })

        // Workspace shows Tenant A only
        await page.goto('/dashboard/workspace')
        await expect(page.getByText('Acme E2E').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('INC-E2E-A1').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('Beta E2E')).toHaveCount(0)
        await expect(page.getByText('INC-E2E-B1')).toHaveCount(0)

        // Incidents page shows Tenant A incident only
        await page.goto('/dashboard/incidents')
        await expect(page.getByText('INC-E2E-A1').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('INC-E2E-B1')).toHaveCount(0)

        // Logs page does not leak Tenant B
        await page.goto('/dashboard/logs')
        await expect(page.getByText('INC-E2E-B1')).toHaveCount(0)

        // Logout clears session & blocks protected route
        await page.getByRole('button', { name: /disconnect/i }).click()
        await page.waitForTimeout(500)
        await page.goto('/dashboard/workspace')
        await expect(page).toHaveURL(/\/login/, { timeout: 15000 })
    })

    test('User B logs in and sees ONLY Tenant B data', async ({ page }) => {
        await loginViaUI(page, 'userb@e2e.test', 'E2ePasswordB!1')
        await expect(page).toHaveURL(/\/dashboard/, { timeout: 15000 })

        await page.goto('/dashboard/workspace')
        await expect(page.getByText('Beta E2E').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('INC-E2E-B1').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('Acme E2E')).toHaveCount(0)
        await expect(page.getByText('INC-E2E-A1')).toHaveCount(0)

        await page.goto('/dashboard/incidents')
        await expect(page.getByText('INC-E2E-B1').first()).toBeVisible({ timeout: 15000 })
        await expect(page.getByText('INC-E2E-A1')).toHaveCount(0)
    })
})
