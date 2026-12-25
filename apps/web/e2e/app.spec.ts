import { expect, test, type APIRequestContext, type Page } from '@playwright/test'

const API = 'http://localhost:8765'
const SHOTS = '../../var/shots'
type User = { token: string; email: string; headers: { Authorization: string } }

async function user(request: APIRequestContext, name: string): Promise<User> {
  const email = `${name}-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`
  const r = await request.post(`${API}/auth/register`, { data: { email, display_name: name, password: 'correct horse 42' } })
  expect(r.status()).toBe(201)
  const token = (await r.json()).token
  return { token, email, headers: { Authorization: `Bearer ${token}` } }
}

async function as(page: Page, u: User, path: string) {
  await page.addInitScript((t) => sessionStorage.setItem('ngj.token', t), u.token)
  await page.goto(path)
}

async function seed(request: APIRequestContext) {
  const a = await user(request, 'Asha'), b = await user(request, 'Bala')
  const c = await (await request.post(`${API}/cases`, { headers: a.headers, data: {
    title: 'Unpaid final milestone for a website', state: 'Tamil Nadu', dispute_date: '2026-03-15', amount_claimed: '30000.00',
    summary: 'A freelance developer built a website under a written contract; the final invoice of Rs 30,000 is unpaid.' } })).json()
  const inv = await (await request.post(`${API}/cases/${c.id}/invitations`, { headers: a.headers, data: { email: b.email, role: 'party_b' } })).json()
  await request.post(`${API}/invitations/accept`, { headers: b.headers, data: { token: inv.token } })
  for (const u of [a, b]) await request.post(`${API}/cases/${c.id}/consent`, { headers: u.headers, data: { process_case: true } })
  await request.post(`${API}/cases/${c.id}/submissions`, { headers: a.headers, data: { statement: 'I delivered the website under the contract and the final invoice is unpaid.' } })
  await request.post(`${API}/cases/${c.id}/submissions`, { headers: b.headers, data: { statement: 'The coupon feature in the contract was never delivered.' } })
  const up = await request.post(`${API}/cases/${c.id}/evidence`, { headers: a.headers, multipart: {
    title: 'Final invoice', kind: 'invoice', file: { name: 'invoice.txt', mimeType: 'text/plain', buffer: Buffer.from('INVOICE 17 dated 01/03/2026. Final milestone Rs. 30,000.') } } })
  const ev = await up.json()
  await request.post(`${API}/cases/${c.id}/evidence/${ev.id}/stance`, { headers: b.headers, data: { stance: 'admitted' } })
  const p = await (await request.post(`${API}/cases/${c.id}/proceedings`, { headers: a.headers, data: { skip_human: true } })).json()
  await expect.poll(async () => (await (await request.get(`${API}/proceedings/${p.id}`, { headers: a.headers })).json()).status).toBe('completed')
  return { a, b, caseId: c.id as string, proceedingId: p.id as string }
}

const noOverflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

test('signed-out visitor sees sign in, not data', async ({ page }) => {
  await page.goto('/cases')
  await expect(page.getByRole('button', { name: /sign in/i }).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/signin.png` })
})

test('overview, case workspace and courtroom show the real case', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, '/')
  await expect(page.getByText('Unpaid final milestone for a website').first()).toBeVisible()
  await expect(page.getByText(/non-binding/i).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/overview.png`, fullPage: true })
  await page.goto(`/cases/${s.caseId}`)
  await expect(page.getByRole('heading', { name: 'Unpaid final milestone for a website' })).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/case.png`, fullPage: true })
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/proceedings/${s.proceedingId}`)
  await expect(page.getByText(/MOCK RUN/).first()).toBeVisible()
  await expect(page.getByRole('heading', { name: /Advocate A/ }).first()).toBeVisible()
  await expect(page.getByRole('heading', { name: /Advocate B/ }).first()).toBeVisible()
  await expect(page.getByText(/better supported/i).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/courtroom.png` })
  // a citation opens the inspector with the verified source text
  await page.getByRole('link', { name: /s\.\d+/ }).first().click()
  await expect(page.getByText(/indiacode\.gov\.in/).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/inspector.png` })
})

test('courtroom becomes tabs on a phone and nothing overflows', async ({ page, request }) => {
  const s = await seed(request)
  await page.setViewportSize({ width: 375, height: 800 })
  await as(page, s.b, `/proceedings/${s.proceedingId}`)
  await expect(page.getByRole('tab', { name: /Advocate A/ })).toBeVisible()
  await page.getByRole('tab', { name: /Advocate B/ }).click()
  expect(await noOverflow(page)).toBe(true)
  await page.screenshot({ path: `${SHOTS}/courtroom-phone.png` })
  for (const path of ['/', '/cases', `/cases/${s.caseId}`, '/library', '/replay', '/assessments', '/settings']) {
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    expect(await noOverflow(page), `overflow at ${path}`).toBe(true)
  }
})

test('a third user cannot open someone else\'s case or proceeding', async ({ page, request }) => {
  const s = await seed(request)
  const c = await user(request, 'Chitra')
  await as(page, c, `/proceedings/${s.proceedingId}`)
  await expect(page.getByText(/not found/i).first()).toBeVisible()
  await expect(page.getByText('Advocate A')).toHaveCount(0)
  await page.goto(`/cases/${s.caseId}`)
  await expect(page.getByText(/not found/i).first()).toBeVisible()
  await expect(page.getByText('Unpaid final milestone')).toHaveCount(0)
})

test('legal library shows verified statute text and replay lists the packet', async ({ page, request }) => {
  const u = await user(request, 'Reader')
  await as(page, u, '/library')
  await expect(page.getByText('The Indian Contract Act, 1872').first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/library.png`, fullPage: true })
  await page.goto('/replay')
  await expect(page.getByText(/MAULA BUX/i).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/replay.png`, fullPage: true })
})

test('pages are keyboard reachable with a skip link', async ({ page, request }) => {
  const u = await user(request, 'Keys')
  await as(page, u, '/')
  await page.keyboard.press('Tab')
  await expect(page.locator(':focus')).toHaveText(/skip to content/i)
})
