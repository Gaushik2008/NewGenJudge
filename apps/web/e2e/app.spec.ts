import { expect, test, type APIRequestContext, type Browser, type Page } from '@playwright/test'
import { execSync, spawn, type ChildProcess } from 'node:child_process'
import { readFileSync } from 'node:fs'

const API = `http://localhost:${process.env.NGJ_E2E_PORT ?? '8765'}`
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
  await expect.poll(async () => (await get(request, s.a, `/proceedings/${p.id}`)).status, { timeout: 30_000 }).toBe('completed')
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

test('ten screens never scroll the page sideways; courtroom is tabs on a phone, columns on a laptop', async ({ page, request }) => {
  test.setTimeout(120_000)
  const s = await seed(request)
  await as(page, s.b, '/')
  const paths = ['/', '/cases', `/cases/${s.caseId}`, `/proceedings/${s.proceedingId}`, '/evidence', '/library', '/replay', '/assessments', '/review', '/settings']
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
  await page.getByRole('link', { name: /, (p\. \d+|para [\d.]+)$/ }).first().click()
  await expect(source.getByRole('heading', { name: /^(SCR page|Page|Paragraph) [\d.]+/ })).toBeVisible()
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

// The argument graph exists only where advocates argued: the symbolic mode has none, which is why these assertions
// failed when they were first written inside the symbolic test.
test('an adversarial run shows which arguments still stand after the challenges, at three widths', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  const graph = (await (await request.get(`${API}/proceedings/${s.proceedingId}`, { headers: s.a.headers })).json()).state.argument_graph
  expect(graph.defensible.length + graph.defeated.length + graph.undecided.length).toBeGreaterThan(0)
  for (const width of [1440, 820, 390]) {
    await page.setViewportSize({ width, height: 900 })
    const panel = page.getByRole('region', { name: 'Standing of arguments' })
    await expect(panel.getByRole('heading', { name: 'Standing of arguments after the challenges' })).toBeVisible()
    await expect(panel).toContainText(`Still standing: ${graph.defensible.join(', ') || 'none'}.`)
    await expect(panel).toContainText(`Defeated: ${graph.defeated.join(', ') || 'none'}.`)
    await expect(panel).toContainText('Issues where the parties still materially disagree:')
    expect(await noOverflow(page), `overflow at ${width}px`).toBe(true)
  }
})

test('what-if without the only document is hypothetical and takes no view', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  await page.getByText('Start a what-if').click()
  await page.getByLabel(/#\d+ Final invoice/).first().check()
  await page.getByRole('button', { name: 'Run what-if' }).click()
  await expect(page.getByText(/HYPOTHETICAL/)).toBeVisible()
  await completed(page)
  await expect(page.getByText(/^No view taken: /).first()).toBeVisible()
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

// ---- interrupted runs ---------------------------------------------------------------------------
/** The mock finishes in about a second, so an unfinished run is served to the browser from a real
 * completed one with its status changed. Call the returned function to hand back to the real API. */
async function pretend(page: Page, request: APIRequestContext, u: User, id: string, patch: Record<string, unknown>) {
  const real = await get(request, u, `/proceedings/${id}`)
  const one = `**/api/proceedings/${id}`, events = `**/api/proceedings/${id}/events*`
  await page.route(one, (r) => r.fulfill({ json: { ...real, ...patch } }))
  await page.route(events, (r) => r.fulfill({ json: r.request().url().endsWith('after=0') ? [
    { id: 1, type: 'stage.started', payload: { stage: 'debate' }, at: '2026-01-01T00:00:00' },
    { id: 2, type: 'agent.completed', payload: { agent: 'AdvocateA', seconds: 3, tokens: 1234 }, at: '2026-01-01T00:00:03' },
  ] : [] }))
  return async () => { await page.unroute(one); await page.unroute(events) }
}

test('a run in progress shows its stage, time, tokens and events, and no export (intercepted)', async ({ page, request }) => {
  const s = await seed(request)
  const real = await pretend(page, request, s.a, s.proceedingId, { status: 'running', stage: 'debate' })
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  const live = page.getByRole('region', { name: 'Live status' })
  await expect(live.getByRole('status')).toHaveText('Now at the debate stage')
  await expect(live).toContainText(/Elapsed \d+ min \d+ s\. [\d,]+ tokens used\./)
  await expect(live).toContainText('AdvocateA finished in 3 s, 1,234 tokens')
  await expect(live).toContainText('stage started: debate')
  await expect(page.getByText('Export report')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'PDF', exact: true })).toHaveCount(0)
  await real()
  await completed(page)
  await expect(live).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'PDF', exact: true })).toBeVisible()
})

for (const [status, says, action] of [
  ['failed', /Failed at the debate stage/, 'Resume'],
  ['halted', /Halted at the debate stage\. This is final/, null],
  ['halted_budget', /token budget ran out at the debate stage/, 'budget'],
  ['cancelled', /Cancelled\. This is final/, null],
  ['waiting_consent', /Waiting for consent/, 'Resume'],
] as const) {
  test(`a ${status} run says what happened and offers the right action (intercepted)`, async ({ page, request }) => {
    const s = await seed(request)
    await pretend(page, request, s.a, s.proceedingId, { status, stage: 'debate', error: `Recorded reason for ${status}`, tokens_used: 4000 })
    let sent: unknown
    await page.route(`**/api/proceedings/${s.proceedingId}/resume`, (r) => { sent = r.request().postDataJSON(); return r.fulfill({ status: 202, json: {} }) })
    await as(page, s.a, `/proceedings/${s.proceedingId}`)
    await expect(page.getByText(says)).toBeVisible()
    await expect(page.getByRole('alert')).toHaveText(`Recorded reason for ${status}`)
    await expect(page.getByRole('button', { name: 'Resume' })).toHaveCount(action ? 1 : 0)
    if (status === 'cancelled') await expect(page.getByRole('button', { name: 'Cancel proceeding' })).toHaveCount(0)
    if (!action) return
    if (action === 'budget') {
      await expect(page.getByLabel('New token budget')).toHaveAttribute('min', '4001')
      await page.getByLabel('New token budget').fill('90000')
    }
    await page.getByRole('button', { name: 'Resume' }).click()
    await expect.poll(() => sent).toEqual(action === 'budget' ? { token_budget: 90000 } : {})
  })
}

test('a paused run shows the openings so far, can be cancelled, and another can go on without answers', async ({ page, request }) => {
  const s = await parties(request, ['The website agreement was signed on 03/04/2026 for Rs. 30,000.'])
  const start = async () => {
    await page.goto(`/cases/${s.caseId}?tab=Proceedings`)
    await page.getByRole('button', { name: 'Start proceeding' }).click()
    await expect(page.getByText(/Paused for answers/)).toBeVisible({ timeout: 30_000 })
  }
  await as(page, s.a, '/')
  await start()
  const own = page.getByRole('region', { name: 'Advocate A', exact: true })
  await expect(own.getByText(/Part of an unfinished proceeding \(waiting human\)/)).toBeVisible()
  await expect(own.getByRole('heading', { name: 'Opening' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'PDF', exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'Cancel proceeding' }).click()
  await page.getByRole('button', { name: 'Yes, Cancel proceeding' }).click()
  await expect(page.getByText(/Cancelled\. This is final/)).toBeVisible()
  await expect(page.getByText(/, cancelled, round/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Resume' })).toHaveCount(0)
  await start()
  await page.getByRole('button', { name: 'Continue without the remaining answers' }).click()
  await page.getByRole('button', { name: /^Yes, Continue/ }).click()
  await completed(page)
})

test('a completed run shows refused references, downgrades, source coverage and constitutional triage', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  await expect(page.getByRole('heading', { name: 'References the system refused' })).toBeVisible()
  await expect(page.getByText('Downgraded by reference checks').first()).toBeVisible()
  await expect(page.getByText(/^Article 141: Relevant\./)).toBeVisible()
  await expect(page.getByText(/^Article 14: /)).toHaveCount(0)
  const report = await get(request, s.a, `/proceedings/${s.proceedingId}/report`)
  const c = report.source_coverage
  const coverage = page.getByRole('region', { name: 'Source coverage' })
  await expect(coverage).toContainText(`Supported material assertions: ${c.with_validated_support} of ${c.material_assertions}`)
  await expect(coverage).toContainText(c.definition)
  await expect(coverage.getByRole('button')).toHaveCount(c.unsupported_refs.length)
  if (c.unsupported_refs.length) {
    await coverage.getByRole('button').first().click()
    await expect(page.locator(`[id="${c.unsupported_refs[0]}"]`)).toHaveAttribute('aria-current', 'true')
    await expect(page.locator(`[id="${c.unsupported_refs[0]}"]`)).toBeInViewport()
  }
})

// ---- legal library -------------------------------------------------------------------------------
test('paragraph citations open the paragraph; a quotation is found or reported missing', async ({ page, request }) => {
  const u = await user(request, 'Kavi')
  const para = await get(request, u, '/legal/judgments/pioneer-urban-2019/paragraphs/3.7')
  const quote = (para.text as string).split(/\s+/).slice(4, 18).join(' ')
  await page.setViewportSize({ width: 1440, height: 900 })
  await as(page, u, '/library?tab=Judgments&j=pioneer-urban-2019&view=Paragraphs')
  const source = page.getByRole('complementary', { name: 'Citation inspector' })
  await page.getByRole('link', { name: 'Paragraph 3.7', exact: true }).click()
  await expect(source.getByRole('heading', { name: 'Paragraph 3.7, p. 1174' })).toBeVisible()
  await expect(source).toContainText('Official report (e-SCR) obtained from a public mirror')
  const box = page.getByLabel(/Check a quotation/)
  await box.fill(quote)
  await page.getByRole('button', { name: 'Check quotation' }).click()
  await expect(page.getByRole('tabpanel').getByRole('status')).toHaveText('Quotation found (exact) at para 3.7, p. 1174')
  await box.fill('The purple giraffe solemnly agreed to repaint every lighthouse before breakfast.')
  await page.getByRole('button', { name: 'Check quotation' }).click()
  await expect(page.getByRole('tabpanel').getByRole('status')).toHaveText('Quotation NOT found in this judgment')
  // a citation that carries a quotation checks it in the inspector
  await page.goto(`/library?cite=${encodeURIComponent(`c~pioneer-urban-2019~1174~3.7~${quote}`)}`)
  await expect(source.getByRole('status').filter({ hasText: 'Quotation' })).toHaveText('Quotation found (exact) at para 3.7, p. 1174')
  await page.goto('/library?tab=Judgments&j=maula-bux-1969&view=Paragraphs')
  await expect(page.getByText('This judgment has no numbered paragraphs; it is cited by page.')).toBeVisible()
})

test('a judgment shows the headnote holdings and what later cases did with it', async ({ page, request }) => {
  const u = await user(request, 'Latha')
  // no headnote was read for fateh-chand, so holdings are shown on maula-bux
  await as(page, u, '/library?tab=Judgments&j=maula-bux-1969&view=What+the+Court+held')
  await expect(page.getByText(/Official reporter's headnote, not a lawyer-confirmed ratio/).first()).toBeVisible()
  await expect(page.getByText(/Party submissions, obiter dicta/)).toBeVisible()
  await page.goto('/library?tab=Judgments&j=fateh-chand-1963')
  await page.getByRole('tab', { name: 'What the Court held' }).click()
  await expect(page.getByText('No headnote was read for this judgment. Read the report itself.')).toBeVisible()
  await page.getByRole('tab', { name: 'Later treatment' }).click()
  await expect(page.getByText('Treated without adverse note')).toBeVisible()
  await expect(page.getByText(/later judgment\(s\) in this corpus only/)).toBeVisible()
  const note = page.getByRole('listitem').filter({ hasText: 'relied on' }).filter({ hasText: /maula bux/i })
  await expect(note.first()).toBeVisible()
  await expect(note.first()).toContainText('Review status:')
})

test('a provision is checked as of a date', async ({ page, request }) => {
  const u = await user(request, 'Mani')
  await as(page, u, '/library?tab=Acts&act=specific-relief-act-1963&prov=10')
  await expect(page.getByRole('cell', { name: 'substituted' })).toBeVisible()
  const check = async (date: string) => {
    await page.getByLabel('Dispute date').fill(date)
    await page.getByRole('button', { name: 'Check the date' }).click()
  }
  const asOf = page.getByRole('region', { name: 'As of a date' })
  await check('2017-05-01')
  await expect(asOf.locator('.notice')).toContainText('Warning: the text shown was amended after that date.')
  await expect(asOf.locator('.notice')).toContainText('2018-10-01')
  await check('2019-01-01')
  await expect(asOf.getByText('The text shown applied on that date.')).toBeVisible()
  await expect(asOf.locator('.notice')).toHaveCount(0)
})

test('the Constitution tab separates a private dispute from action by a public body', async ({ page, request }) => {
  const u = await user(request, 'Nila')
  await as(page, u, '/library?tab=Constitution')
  const assess = async (text: string) => {
    await page.getByLabel(/Describe the dispute/).fill(text)
    await page.getByRole('button', { name: 'Check applicability' }).click()
  }
  const row = (article: string) => page.getByRole('row').filter({ has: page.getByRole('cell', { name: `Article ${article}`, exact: true }) })
  await assess('My neighbour took an advance for painting work under our contract and has not returned it.')
  for (const a of ['14', '19', '21']) await expect(row(a).getByRole('cell', { name: 'Not applicable' })).toBeVisible()
  await expect(row('141').getByRole('cell', { name: 'Relevant', exact: true })).toBeVisible()
  await assess('The Municipal Corporation demolished my shop without notice; I seek a writ of mandamus')
  for (const a of ['14', '226', '300A']) await expect(row(a).getByRole('cell', { name: 'Relevant', exact: true })).toBeVisible()
})

// ---- reviewer workspace ----------------------------------------------------------------------------
test('a reviewer declares, approves a holding, then disputes it, and exports both', async ({ page, request }) => {
  const u = await user(request, 'Oviya')
  await as(page, u, '/review')
  await page.getByLabel(/^Judgment key/).fill('maula-bux-1969')
  await page.getByRole('button', { name: 'Filter' }).click()
  await expect(page.getByRole('tabpanel').getByRole('link', { name: /maula bux/i }).first()).toBeVisible()
  const first = page.getByRole('tabpanel').getByRole('listitem').first()
  const name = (await first.getAttribute('aria-label'))!
  const item = page.getByRole('listitem', { name, exact: true })
  await item.getByRole('button', { name: 'Approve' }).click()
  await expect(item.getByRole('alert')).toContainText('Record your declaration first')
  await page.getByLabel(/^Your qualification/).fill('Synthetic test reviewer, not a lawyer')
  await page.getByRole('button', { name: 'Record declaration' }).click()
  await expect(page.getByText(/self-declared by the reviewer and has not been verified/)).toBeVisible()
  await item.getByRole('button', { name: 'Approve' }).click()
  await expect(page.getByText(/^Recorded: approved, holding/)).toBeVisible()
  await expect(item).toHaveCount(0)
  await page.getByLabel('Review status').selectOption('reviewer_approved')
  await item.getByRole('button', { name: 'History' }).click()
  await expect(item.getByRole('list', { name: 'History' }).getByRole('listitem')).toHaveCount(1)
  await item.getByLabel('Note (optional)').fill('On reflection this is not the ratio.')
  await item.getByRole('button', { name: 'Dispute' }).click()
  await expect(item).toHaveCount(0)
  await page.getByLabel('Review status').selectOption('reviewer_disputed')
  const open = item.getByRole('button', { name: 'History' })
  if (await open.getAttribute('aria-expanded') !== 'true') await open.click()
  await expect(item.getByRole('list', { name: 'History' })).toContainText('replaces their earlier review')
  await page.reload()
  await expect(page.getByText('Declared:')).toBeVisible()
  const [d] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export all reviews' }).click()])
  const packet = JSON.parse(readFileSync(await d.path()).toString())
  const mine = packet.reviews.filter((r: { reviewer: string }) => r.reviewer === 'Oviya')
  expect(mine.map((r: { verdict: string }) => r.verdict)).toEqual(['approved', 'disputed'])
  expect(mine[1].supersedes_id).toBe(mine[0].id)
})

test('the system never calls its own output a verdict, ruling, decree or judgment', async ({ page, request }) => {
  const s = await seed(request)
  await as(page, s.a, `/proceedings/${s.proceedingId}`)
  const block = page.getByRole('region', { name: 'Assessment by issue' })
  await expect(block.getByRole('heading', { name: /^Assessment of issue I\d+ \(non-binding\)/ }).first()).toBeVisible()
  await expect(page.getByRole('region', { name: 'Source coverage' })).toBeVisible()
  expect(await page.locator('#main').innerText()).not.toMatch(/\b(verdict|ruling|decree)\b/i)
  // cited court cases are links; their names are not the system's words
  expect(await block.evaluate((el) => { const c = el.cloneNode(true) as HTMLElement; c.querySelectorAll('a').forEach((a) => a.remove()); return c.textContent }))
    .not.toMatch(/\bjudgment\b/i)
  await page.goto('/assessments')
  await expect(page.getByRole('cell', { name: TITLE }).first()).toBeVisible()
  await expect(page.locator('#main li').first()).toBeVisible()
  expect(await page.locator('#main').innerText()).not.toMatch(/\b(verdict|ruling|decree|judgment)\b/i)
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

test('the start form offers the experimental symbolic mode with its warning, and the run started from it completes', async ({ page, request }) => {
  const s = await parties(request)
  await as(page, s.a, `/cases/${s.caseId}?tab=Proceedings`)
  await expect(page.getByRole('alert')).toHaveCount(0)                 // no warning on the ordinary modes
  await page.getByRole('radio', { name: 'symbolic (experimental)' }).check()
  await expect(page.getByRole('alert')).toContainText('EXPERIMENTAL. The rule templates were drafted by the system\'s authors and have not been reviewed by a lawyer.')
  await expect(page.getByRole('region', { name: 'What this mode does' })).toContainText('Advocates\' openings and debate')     // what it omits
  await page.getByRole('button', { name: 'Start proceeding' }).click()
  await completed(page)
  await expect(page.getByRole('region', { name: 'Rule evaluation' })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Rule evaluation' }).getByRole('row', { name: /Respondent may show on who is bound N1\./ })).toBeVisible()
  // the form's default for this mode is adaptive advocacy; this table gives the controller no reason, so no advocate is called
  await expect(page.getByRole('group', { name: 'Adversarial review' })).toContainText('No reason to open argument was found, so the advocates were not called.')
  expect(await noOverflow(page)).toBe(true)
})

test('symbolic mode with both advocates shows why argument was opened, each challenge, disclosure against the client and what it changed', async ({ page, request }) => {
  test.setTimeout(120_000)
  const s = await parties(request)
  const p = await (await request.post(`${API}/cases/${s.caseId}/proceedings`, { headers: s.a.headers, data: { skip_human: true, mode: 'symbolic', advocacy: 'always' } })).json()
  await expect.poll(async () => (await get(request, s.a, `/proceedings/${p.id}`)).status, { timeout: 30_000 }).toBe('completed')
  await as(page, s.a, `/proceedings/${p.id}`)
  for (const width of [1440, 820, 390]) {
    await page.setViewportSize({ width, height: 900 })
    const review = page.getByRole('group', { name: 'Adversarial review' })
    await expect(review).toContainText('both advocates on the whole table; experimental')
    await expect(review).toContainText(/Opened on .*D1.*: adversarial analysis was requested for the whole table\./)
    await expect(review).not.toContainText(/Opened on [^:]*E2/)                       // the condition three readings could not settle is for a person, not for argument
    await expect(review).toContainText('Advocate B on D1: should be established. put to a fresh reading; after the fresh reading: unchanged.')
    await expect(review).toContainText('Advocate B on E1: disclosed against its own client. adverse material disclosed; put to a fresh reading')
    await expect(review).toContainText("Advocate A on E1: should be disputed. discarded: against the advocate's own client.")
    await expect(review).toContainText('A challenge is argument, not evidence')
    await expect(page.getByRole('region', { name: 'Rule evaluation' }).getByText(/For human review: conditions E2 could not be settled/)).toBeVisible()
    expect(await noOverflow(page), `overflow at ${width}px`).toBe(true)
  }
  expect((await (await request.post(`${API}/cases/${s.caseId}/proceedings`, { headers: s.a.headers, data: { mode: 'symbolic', advocacy: 'sometimes' } })).status())).toBe(422)
})

test('symbolic mode shows the rule evaluation, who is bound, what needs review and that the rule is provisional', async ({ page, request }) => {
  test.setTimeout(120_000)
  const s = await parties(request)
  const p = await (await request.post(`${API}/cases/${s.caseId}/proceedings`, { headers: s.a.headers, data: { skip_human: true, mode: 'symbolic' } })).json()
  await expect.poll(async () => (await get(request, s.a, `/proceedings/${p.id}`)).status, { timeout: 30_000 }).toBe('completed')
  await as(page, s.a, `/proceedings/${p.id}`)
  for (const width of [1440, 820, 390]) {      // laptop, tablet, phone
    await page.setViewportSize({ width, height: 900 })
    await page.goto(`/proceedings/${p.id}`)
    const rule = page.getByRole('region', { name: 'Rule evaluation' })
    await expect(rule).toBeVisible()
    await expect(rule.getByText(/Provisional rule template, not reviewed by a lawyer/)).toBeVisible()
    await expect(rule.getByText('Who is bound P1.')).toBeVisible()                           // party relationships come first
    await expect(rule.getByRole('row', { name: /Claimant must show E1\./ })).toContainText('Party A')      // burden
    await expect(rule.getByRole('row', { name: /Claimant must show E1\./ })).toContainText('INVOICE 17 dated 1 March 2026')   // the passage relied on
    await expect(rule.getByRole('row', { name: /Claimant must show E2\./ })).toContainText('readings differed')
    await expect(rule.getByText(/For human review: conditions E2 could not be settled/)).toBeVisible()
    await expect(page.getByRole('region', { name: 'Assessment by issue' })).toContainText(/legal review requi/)
    await expect(rule.getByRole('region', { name: 'Deterministic identity, authority and money checks' })).toBeVisible()
    await expect(rule.getByText(/Deterministic checks/)).toBeVisible()
    await expect(rule.getByText(/%/)).toHaveCount(0)                                         // no confidence figures
    expect(await noOverflow(page), `overflow at ${width}px`).toBe(true)
  }
  await page.screenshot({ path: `${SHOTS}/courtroom-rule-evaluation.png`, fullPage: true })
})
