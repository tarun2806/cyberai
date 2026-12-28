import { test, expect } from '@playwright/test'

test.describe('CyberAI Authentication & Tenant Isolation E2E', () => {
    test('unauthenticated visitor is redirected from /dashboard to /login', async ({ page }) => {
        await page.goto('/dashboard')
        await expect(page).toHaveURL(/\/login/)
    })

    test('unauthenticated visitor is redirected from /dashboard/workspace to /login', async ({ page }) => {
        await page.goto('/dashboard/workspace')
        await expect(page).toHaveURL(/\/login/)
    })

    test('manipulating localStorage cannot bypass AuthGuard or grant admin access', async ({ page }) => {
        await page.goto('/login')
        await page.evaluate(() => {
            window.localStorage.setItem('token', 'auth-bypass-token')
            window.localStorage.setItem('userRole', 'admin')
            window.localStorage.setItem('userId', 'admin-default')
        })
        await page.goto('/dashboard/workspace')
        await expect(page).toHaveURL(/\/login/)
    })
})
