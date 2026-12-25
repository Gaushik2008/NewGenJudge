import { expect, test, type APIRequestContext, type Browser, type Page } from '@playwright/test'
import { execSync, spawn, type ChildProcess } from 'node:child_process'
import { readFileSync } from 'node:fs'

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

const TITLE = 'Unpaid final milestone for a website'
const INVOICE = 'INVOICE 17 dated 1 March 2026. Final milestone Rs. 30,000 for building the website under the written contract.'
const get = async (request: APIRequestContext, u: User, path: string) => (await request.get(`${API}${path}`, { headers: u.headers })).json()

/** Two consenting parties with submissions; documents and proceeding as asked. */
async function parties(request: APIRequestContext, docs: string[] = [INVOICE]) {
  const a = await user(request, 'Asha'), b = await user(request, 'Bala')
  const c = await (await request.post(`${API}/cases`, { headers: a.headers, data: {
    title: TITLE, state: 'Tamil Nadu', dispute_date: '2026-03-15', amount_claimed: '30000.00',
    summary: 'A freelance developer built a website under a written contract; the final invoice of Rs 30,000 is unpaid.' } })).json()
  const inv = await (await request.post(`${API}/cases/${c.id}/invitations`, { headers: a.headers, data: { email: b.email, role: 'party_b' } })).json()
  await request.post(`${API}/invitations/accept`, { headers: b.headers, data: { token: inv.token } })
  for (const u of [a, b]) await request.post(`${API}/cases/${c.id}/consent`, { headers: u.headers, data: { process_case: true } })
  await request.post(`${API}/cases/${c.id}/submissions`, { headers: a.headers, data: { statement: 'I delivered the website under the contract and the final invoice is unpaid.' } })
  await request.post(`${API}/cases/${c.id}/submissions`, { headers: b.headers, data: { statement: 'The coupon feature in the contract was never delivered.' } })
  const ids: number[] = []
  for (const [i, text] of docs.entries()) {
    const up = await request.post(`${API}/cases/${c.id}/evidence`, { headers: a.headers, multipart: {
      title: i ? `Document ${i + 1}` : 'Final invoice', kind: 'invoice', file: { name: `doc${i}.txt`, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
    const ev = await up.json()
    ids.push(ev.id)
    await request.post(`${API}/cases/${c.id}/evidence/${ev.id}/stance`, { headers: b.headers, data: { stance: 'admitted' } })
  }
  return { a, b, caseId: c.id as string, evidenceId: ids[0] }
}

async function seed(request: APIRequestContext, docs?: string[]) {
  const s = await parties(request, docs)
  const p = await (await request.post(`${API}/cases/${s.caseId}/proceedings`, { headers: s.a.headers, data: { skip_human: true } })).json()
  await expect.poll(async () => (await get(request, s.a, `/proceedings/${p.id}`)).status).toBe('completed')
  return { ...s, proceedingId: p.id as string }
}

/** A second signed-in browser, for the other party. */
async function other(browser: Browser, u: User, path: string) {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 800 } })).newPage()
  await as(page, u, path)
  return page
}

const completed = (page: Page) => expect(page.getByText(/, completed, round/)).toBeVisible({ timeout: 30_000 })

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
  await page.getByRole('link', { name: /, s\. \d+/ }).first().click()
  await expect(page.getByText(/indiacode\.gov\.in/).first()).toBeVisible()
  await page.screenshot({ path: `${SHOTS}/inspector.png` })
})

test('nine screens never scroll the page sideways; courtroom is tabs on a phone, columns on a laptop', async ({ page, request }) => {
  test.setTimeout(120_000)
  const s = await seed(request)
  await as(page, s.b, '/')
  const paths = ['/', '/cases', `/cases/${s.caseId}`, `/proceedings/${s.proceedingId}`, '/evidence', '/library', '/replay', '/assessments', '/settings']
  for (const width of [375, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 })
    for (const path of paths) {
      await page.goto(path)
      await page.waitForLoadState('networkidle')
      expect(await noOverflow(page), `overflow at ${path}, ${width}px`).toBe(true)
    }
    await page.goto(`/proceedings/${s.proceedingId}`)
    const column = (name: string) => page.getByRole('region', { name, exact: true })
    if (width < 1024) {
      await expect(column('Bench')).toBeVisible()
      await expect(column('Advocate B')).toBeHidden()
      await page.getByRole('tab', { name: 'Advocate B' }).click()
      await expect(column('Advocate B')).toBeVisible()
      expect(await noOverflow(page)).toBe(true)
    } else {
      await expect(page.getByRole('tab')).toHaveCount(0)
      for (const name of ['Advocate A', 'Bench', 'Advocate B']) await expect(column(name)).toBeVisible()
    }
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
  for (const format of ['json', 'pdf'])
    expect((await request.get(`${API}/proceedings/${s.proceedingId}/report?format=${format}`, { headers: c.headers })).status()).toBe(404)
})

test('a signed-out visitor is sent to sign in from a private address', async ({ page, request }) => {
  const s = await seed(request)
  for (const path of [`/proceedings/${s.proceedingId}`, `/cases/${s.caseId}`]) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
    await expect(page.getByText(TITLE)).toHaveCount(0)
  }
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

test('two accounts register, sign out and sign back in through the forms', async ({ page }) => {
  const stamp = Date.now()
  await page.goto('/')
  const signOut = async () => {
    await page.getByRole('link', { name: 'Settings' }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  }
  for (const name of ['Devi', 'Eshan']) {
    await page.getByRole('button', { name: 'Create a new account' }).click()
    await page.getByLabel('Your name').fill(name)
    await page.getByLabel('Email').fill(`${name}-${stamp}@example.com`)
    await page.getByLabel(/^Password/).fill('correct horse 42')
    await page.getByRole('button', { name: 'Create account' }).click()
    await expect(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
    await signOut()
  }
  for (const name of ['Devi', 'Eshan']) {
    await page.getByLabel('Email').fill(`${name}-${stamp}@example.com`)
    await page.getByLabel(/^Password/).fill('correct horse 42')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await page.getByRole('link', { name: 'Settings' }).click()
    await expect(page.getByText(name, { exact: true })).toBeVisible()
    await signOut()
  }
})

test('a civil case is created by form; a criminal matter is refused with reasons and nothing is created', async ({ page, request }) => {
  const u = await user(request, 'Farah')
  await as(page, u, '/cases')
  const create = async (title: string, summary: string) => {
    await page.getByRole('button', { name: 'New case' }).click()
    await page.getByLabel('Title').fill(title)
    await page.getByLabel(/What happened/).fill(summary)
    await page.getByRole('button', { name: 'Create case' }).click()
  }
  await create('Arrest matter', 'Bail application after an FIR for theft was registered and I was arrested')
  await expect(page.getByRole('alert')).toContainText(/Refused \(.+\)\. .{20,}/)
  expect(await get(request, u, '/cases')).toEqual([])
  await page.getByRole('button', { name: 'New case' }).click()
  await create('Deposit not returned', 'My landlord has not returned the security deposit after I vacated the flat.')
  await expect(page.getByRole('heading', { name: 'Deposit not returned' })).toBeVisible()
})

test('invitation: A invites B, B accepts with the token and both consent', async ({ page, browser, request }) => {
  const a = await user(request, 'Gita'), b = await user(request, 'Hari')
  const c = await (await request.post(`${API}/cases`, { headers: a.headers, data: {
    title: 'Deposit not returned', summary: 'My landlord has not returned the security deposit after I vacated the flat.' } })).json()
  await as(page, a, `/cases/${c.id}`)
  await page.getByLabel('Their email').fill(b.email)
  await page.getByRole('combobox', { name: 'Role' }).selectOption('party_b')
  await page.getByRole('button', { name: 'Create invitation' }).click()
  const token = await page.getByRole('status').getByRole('button').textContent()
  const second = await other(browser, b, '/cases')
  await second.getByLabel(/Invitation token/).fill(token!)
  await second.getByRole('button', { name: 'Accept invitation' }).click()
  await expect(second.getByRole('heading', { name: 'Deposit not returned' })).toBeVisible()
  for (const p of [second, page]) {
    await p.reload()
    await p.getByLabel(/I consent to my material/).check()
    await p.getByRole('button', { name: 'Save consent' }).click()
    await expect(p.getByText('Consent is currently given')).toBeVisible()
  }
  await page.reload()
  await expect(page.getByRole('row', { name: /Hari party b given/ })).toBeVisible()
  await second.context().close()
})

test('evidence: upload shows the hash, the other side admits it, a program file is rejected', async ({ page, browser, request }) => {
  const s = await parties(request, [])
  await as(page, s.a, `/cases/${s.caseId}?tab=Evidence`)
  const upload = async (name: string, buffer: Buffer, title: string) => {
    await page.getByLabel(/^File/).setInputFiles({ name, mimeType: 'text/plain', buffer })
    await page.getByRole('textbox', { name: 'Title' }).fill(title)
    await page.getByRole('button', { name: 'Upload' }).click()
  }
  await upload('delivery.txt', Buffer.from('Delivery note: website handed over on 2 March 2026.'), 'Delivery note')
  await page.getByRole('link', { name: /#\d+ Delivery note/ }).click()
  await expect(page.getByRole('region', { name: 'Evidence detail' }).getByText(/^[0-9a-f]{64}$/)).toBeVisible()
  const second = await other(browser, s.b, page.url())
  await second.getByLabel('Stance').selectOption('admitted')
  await second.getByRole('button', { name: 'Record my stance' }).click()
  await expect(second.getByRole('row', { name: /Delivery note.*admitted/ })).toBeVisible()
  await second.context().close()
  await upload('tool.txt', Buffer.from([0x4d, 0x5a, 0x90, 0x00, 0x03, 0x00, 0x00, 0x00]), 'A program')
  await expect(page.getByRole('alert')).toHaveText('Only PDF, PNG, JPEG and plain-text files are accepted')
  expect(await get(request, s.a, `/cases/${s.caseId}/evidence`)).toHaveLength(1)
})

test('express mode: the form states what is omitted and the run completes', async ({ page, request }) => {
  const s = await parties(request)
  await as(page, s.a, `/cases/${s.caseId}?tab=Proceedings`)
  await page.getByRole('radio', { name: 'express' }).check()
  const about = page.getByRole('region', { name: 'What this mode does' })
  await expect(about).toContainText('ReverseTrial')
  await expect(about).toContainText('Always on')
  await page.getByRole('button', { name: 'Start proceeding' }).click()
  await completed(page)
  await expect(page.getByText(/express mode, completed/)).toBeVisible()
  await expect(page.getByText(/EXPRESS MODE: a shorter proceeding\. Omitted: .*ReverseTrial/)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'ReverseTrial', exact: true }).first()).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'Model usage' })).toBeVisible()
  await expect(page.getByText(/^(Evidence|Allegation)/).first()).toBeVisible()
})

test('citations open the statute text, the report page and the document', async ({ page, request }) => {
  const s = await seed(request)
  await page.setViewportSize({ width: 1440, height: 900 })
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  const source = page.getByRole('complementary', { name: 'Citation inspector' })
  await page.getByRole('link', { name: /, s\. \d+/ }).first().click()
  await expect(source.getByRole('heading', { name: /, s\. \d+:/ })).toBeVisible()
  await expect(source.getByRole('link', { name: /indiacode\.gov\.in/ })).toBeVisible()
  await source.getByRole('link', { name: 'Close' }).click()
  await page.getByRole('link', { name: /SCR p\.\d+/ }).first().click()
  await expect(source.getByRole('heading', { name: /^SCR page \d+/ })).toBeVisible()
  await source.getByRole('link', { name: 'Close' }).click()
  await page.getByRole('link', { name: `#${s.evidenceId}`, exact: true }).first().click()
  await expect(source).toContainText('INVOICE 17 dated 1 March 2026')
})

test('cross-examination: an unclear date is put to its party, who answers; the other cannot', async ({ page, browser, request }) => {
  const s = await parties(request, ['The website agreement was signed on 03/04/2026 for Rs. 30,000.'])
  await as(page, s.a, `/cases/${s.caseId}?tab=Chronology`)
  await expect(page.getByText('unclear: could also be 2026-03-04')).toBeVisible()
  await expect(page.getByRole('cell', { name: '03/04/2026', exact: true })).toBeVisible()
  await page.goto(`/cases/${s.caseId}?tab=Proceedings`)
  await page.getByRole('button', { name: 'Start proceeding' }).click()
  const asked = page.getByRole('listitem').filter({ hasText: 'to Party A, date clarification' })
  await expect(asked).toContainText('03/04/2026')
  await expect(page.getByText(/Paused for answers/)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Dates needing clarification' })).toBeVisible()

  const second = await other(browser, s.b, page.url())
  const same = second.getByRole('listitem').filter({ hasText: 'to Party A, date clarification' })
  await expect(same).toContainText('Not answered')
  await expect(same.getByLabel('Your answer')).toHaveCount(0)
  await expect(second.getByLabel('Your answer')).toHaveCount(1) // only the question put to Party B
  await second.context().close()

  await asked.getByLabel('Your answer').fill('It is 3 April 2026.')
  await asked.getByRole('button', { name: 'Send answer' }).click()
  await expect(asked).toContainText('Answer: It is 3 April 2026.')
  await page.getByRole('button', { name: 'Continue without the remaining answers' }).click()
  await page.getByRole('button', { name: /^Yes, Continue/ }).click()
  await completed(page)
})

test('a comprehensive run shows ReverseTrial and the bias audit', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  await expect(page.getByRole('heading', { name: 'ReverseTrial', exact: true }).first()).toBeVisible()
  await expect(page.getByText(/Escalated to the judge: (yes|no)/)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Bias audit' })).toBeVisible()
  await expect(page.getByText(/Label-swap test:/)).toBeVisible()
  const own = page.getByRole('region', { name: 'Advocate A', exact: true })
  await expect(own.getByRole('heading', { name: /^ReverseTrial: this case as prepared by the other advocate/ })).toBeVisible()
  await expect(own.getByRole('heading', { name: 'Opening' }).locator('..').getByText(/^R[AB]-open/)).toHaveCount(0)
})

test('what-if without the only document is hypothetical and takes no view', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  await page.getByText('Start a what-if').click()
  await page.getByLabel(/#\d+ Final invoice/).first().check()
  await page.getByRole('button', { name: 'Run what-if' }).click()
  await expect(page.getByText(/HYPOTHETICAL/)).toBeVisible()
  await completed(page)
  await expect(page.getByText('No view taken on this issue.').first()).toBeVisible()
  await expect(page.getByText(/better supported|partly supported/)).toHaveCount(0)
})

test('reconsideration makes a second proceeding with a review outcome', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.b, `/proceedings/${s.proceedingId}`)
  await page.locator('summary', { hasText: 'Ask for reconsideration' }).click()
  await page.getByLabel('missing evidence').check()
  await page.getByLabel(/Explain/).fill('The assessment did not consider the missing coupon feature.')
  await page.getByRole('button', { name: 'Ask for reconsideration' }).click()
  await expect(page.getByText(/reconsideration, comprehensive mode, completed/)).toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole('heading', { name: /^Review outcome: \w/ })).toBeVisible()
  const rows = await get(request, s.a, `/cases/${s.caseId}/proceedings`)
  expect(rows.map((r: { kind: string }) => r.kind)).toEqual(['trial', 'reconsideration'])
})

test('report downloads as PDF and Markdown, and its integrity verifies', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  const save = async (name: string) => {
    const [d] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name, exact: true }).click()])
    return readFileSync(await d.path())
  }
  expect((await save('PDF')).subarray(0, 4).toString()).toBe('%PDF')
  expect((await save('MD')).toString()).toContain('#')
  await page.getByRole('button', { name: 'Verify report integrity' }).click()
  await expect(page.getByText(/^Intact\. SHA-256 [0-9a-f]{64}$/)).toBeVisible()
})

test('settlement: A proposes, B approves; the overlap check says only whether the limits overlap', async ({ page, browser, request }) => {
  const s = await parties(request)
  await as(page, s.a, `/cases/${s.caseId}?tab=Settlement`)
  await page.getByLabel(/^Terms/).fill('Party B pays the sum in full within one month.')
  await page.getByLabel(/^Amount in rupees \(optional\)/).fill('28000')
  await page.getByRole('button', { name: 'Propose', exact: true }).click()
  await expect(page.getByText(/^proposed\. Approved by: Party A/)).toBeVisible()
  await page.getByLabel(/least you would accept/).fill('21777')
  await page.getByRole('button', { name: 'Record my limit' }).click()
  const second = await other(browser, s.b, `/cases/${s.caseId}?tab=Settlement`)
  await second.getByRole('button', { name: 'Approve' }).click()
  await expect(second.getByText(/^accepted\. Approved by: Party A, Party B/)).toBeVisible()
  await second.getByLabel(/most you would pay/).fill('26333')
  await second.getByRole('button', { name: 'Record my limit' }).click()
  const result = second.getByRole('status')
  await expect(result).toContainText('The two private limits overlap.')
  await expect(result).not.toContainText(/21,?777|26,?333/)
  await page.reload()
  await expect(page.getByText(/21,?777|26,?333/)).toHaveCount(0)
  await second.context().close()
})

test('historical replay runs, then reveals the actual outcome and its limitations', async ({ page, request }) => {
  const u = await user(request, 'Indu')
  await as(page, u, '/replay')
  await page.getByRole('row', { name: /MAULA BUX/i }).getByRole('button', { name: 'Start replay' }).click()
  await completed(page)
  await page.getByRole('link', { name: 'Compare with the actual judgment' }).click()
  await expect(page.getByText(/Appeal allowed/i)).toBeVisible()
  await expect(page.getByText('Limitations', { exact: true })).toBeVisible()
  await expect(page.locator('.notice li').first()).toBeVisible()
})

test.describe('provider failure', () => {
  // A second backend pointed at a closed port; the dev server proxies only the first, so this is checked at the API.
  const BROKEN = 'http://localhost:8767'
  let server: ChildProcess
  test.beforeAll(async ({ playwright }) => {
    const options = { cwd: '../..', env: { ...process.env, NGJ_DATABASE_URL: 'sqlite:///./var/e2e-broken.db', NGJ_MALWARE_SCAN: 'false',
      NGJ_STORAGE_DIR: './var/e2e-storage', PYTHONPATH: 'packages:apps/api:apps/worker', NGJ_LLM_PROVIDER: 'ollama',
      NGJ_LLM_BASE_URL: 'http://127.0.0.1:9/v1', NGJ_LLM_MODEL: 'none' } }
    execSync('rm -f var/e2e-broken.db && uv run alembic upgrade head', { ...options, stdio: 'ignore' })
    const probe = await playwright.request.newContext()
    expect(await probe.get(`${BROKEN}/ready`).then(() => true, () => false), 'port 8767 must be free').toBe(false)
    server = spawn('uv', ['run', 'uvicorn', 'e2e_api:app', '--app-dir', 'apps/web/e2e', '--port', '8767'], { ...options, stdio: 'ignore', detached: true })
    await expect.poll(() => probe.get(`${BROKEN}/ready`).then((r) => r.status(), () => 0), { timeout: 30_000 }).toBeGreaterThan(0)
    expect(server.exitCode, 'the second server is the one answering').toBeNull()
    await probe.dispose()
  })
  test.afterAll(() => { if (server?.pid) process.kill(-server.pid) })

  async function startAgainstBroken(request: APIRequestContext) {
    const r = await request.post(`${BROKEN}/auth/register`, { data: { email: `j${Date.now()}@example.com`, display_name: 'Jai', password: 'correct horse 42' } })
    const headers = { Authorization: `Bearer ${(await r.json()).token}` }
    const c = await (await request.post(`${BROKEN}/cases`, { headers, data: { title: 'Unpaid invoice', summary: 'The final invoice for website work under a contract is unpaid.' } })).json()
    const p = await (await request.post(`${BROKEN}/cases/${c.id}/proceedings`, { headers, data: {} })).json()
    return { headers, path: `${BROKEN}/proceedings/${p.id}` }
  }

  test('an unreachable model provider produces no report and the run can be resumed', async ({ request }) => {
    const { headers, path } = await startAgainstBroken(request)
    expect((await request.get(`${path}/report`, { headers })).status()).toBe(409)
    expect((await request.post(`${path}/resume`, { headers, data: {} })).status()).toBe(202)
  })

  test('an unreachable model provider marks the run failed and names the provider', async ({ request }) => {
    const { headers, path } = await startAgainstBroken(request)
    const read = async () => (await request.get(path, { headers })).json()
    await expect.poll(async () => (await read()).status, { timeout: 5_000 }).toBe('failed')
    expect((await read()).error).toMatch(/provider|127\.0\.0\.1:9/i)
  })
})
