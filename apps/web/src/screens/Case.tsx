import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { api } from '../api'
import { EvidenceCite } from '../inspector'
import type { Case, Mode, Modes, Summary } from '../types'
import { Act, Check, Copy, Empty, Facts, Field, Form, Load, Notice, ProceedingLink, Table, Tabs, isLive, isParty, money, sideOf, useGet, useTab, when, words } from '../ui'
import { EvidencePanel } from './Evidence'
import { Calculations, Settlement } from './Resolution'

const TABS = ['Summary', 'Submissions', 'Evidence', 'Chronology', 'Proceedings', 'Calculations', 'Settlement', 'Audit trail']

export function CaseWorkspace() {
  const { id = '' } = useParams()
  const q = useGet<Case>(`/cases/${id}`)
  const [tab, setTab] = useTab(TABS)
  return (
    <Load q={q}>{(c) => (
      <div className="max-w-5xl" key={c.id}>
        <h1>{c.title}</h1>
        <Tabs tabs={TABS} value={tab} onChange={setTab} />
        <div role="tabpanel" aria-labelledby={`tab-${tab}`}>
          {tab === 'Summary' && <SummaryTab c={c} />}
          {tab === 'Submissions' && <Submissions c={c} />}
          {tab === 'Evidence' && <EvidencePanel c={c} />}
          {tab === 'Chronology' && <Chronology c={c} />}
          {tab === 'Proceedings' && <Proceedings c={c} />}
          {tab === 'Calculations' && <Calculations c={c} />}
          {tab === 'Settlement' && <Settlement c={c} />}
          {tab === 'Audit trail' && <Audit c={c} />}
        </div>
      </div>
    )}</Load>
  )
}

function SummaryTab({ c }: { c: Case }) {
  const navigate = useNavigate()
  const mySide = sideOf(c.my_role)
  const [invite, setInvite] = useState<{ token: string; role: string; expires_in_days: number } | null>(null)
  const roles = ['party_b', 'representative_a', 'lawyer_a', 'representative_b', 'lawyer_b', 'mediator', 'reviewer']
    .filter((r) => (r === 'party_b' ? c.one_sided : sideOf(r) === mySide || sideOf(r) === null))
  const removable = (role: string) =>
    isParty(c.my_role) && !isParty(role) && (sideOf(role) === mySide || (sideOf(role) === null && c.my_role === 'party_a'))
  return (
    <>
      {c.one_sided && <Notice>One-sided: Party B has not joined. Their silence proves nothing.</Notice>}
      <Facts items={[
        ['Summary', <p className="whitespace-pre-wrap">{c.summary}</p>], ['Category', words(c.category)], ['Status', words(c.status)],
        ['Scope', `${words(c.scope_status)}. ${c.scope_reasons.join(' ')}`], ['State', c.state ?? 'not stated'],
        ['Dispute date', c.dispute_date ?? 'not stated'], ['Amount claimed', money(c.amount_claimed)], ['My role', words(c.my_role)], ['Created', when(c.created_at)],
      ]} />
      <h2>People on this case</h2>
      <Table head={['Name', 'Role', 'Consent', '']} empty="Nobody is on this case."
        rows={c.members.map((m) => ({
          key: m.user_id,
          cells: [m.display_name, words(m.role), m.consented ? 'given' : 'not given',
            removable(m.role) ? <Act variant="btn-danger" confirm="Remove their access?" run={() => api(`/cases/${c.id}/members/${m.user_id}`, 'DELETE')}>Remove</Act> : null],
        }))} />
      <h2>My consent</h2>
      <p className="mb-2">Consent is currently <strong>{c.my_consent ? 'given' : 'not given'}</strong>. It is needed before you can add submissions or evidence.</p>
      <Form submit="Save consent" reset={false} onSubmit={(d) => api(`/cases/${c.id}/consent`, 'POST', { process_case: d.has('process_case'), external_ai: d.has('external_ai') })}>
        <Check name="process_case" defaultChecked={c.my_consent} label="I consent to my material in this case being processed" />
        <Check name="external_ai" defaultChecked={c.my_external_ai_consent} label="I also consent to it being sent to an external AI provider" />
      </Form>
      {isParty(c.my_role) && (
        <>
          <h2>Invite someone</h2>
          <Form submit="Create invitation" onSubmit={async (d) =>
            setInvite(await api(`/cases/${c.id}/invitations`, 'POST', Object.fromEntries(d)))}>
            <Field label="Their email"><input name="email" type="email" required /></Field>
            <Field label="Role"><select name="role">{roles.map((r) => <option key={r} value={r}>{words(r)}</option>)}</select></Field>
          </Form>
          {invite && (
            <div className="mt-3" role="status">
              <p>Invitation for {words(invite.role)}. This token is shown once and expires in {invite.expires_in_days} days. Send it to them yourself.</p>
              <p><Copy value={invite.token} short={invite.token} /></p>
            </div>
          )}
          <h2>Delete case</h2>
          <p className="muted mb-2">Once Party B has joined, both parties must ask before anything is deleted.</p>
          <Act variant="btn-danger" confirm="This cannot be undone." run={async () => {
            const r = await api<{ deleted: boolean }>(`/cases/${c.id}`, 'DELETE')
            if (r.deleted) navigate('/cases')
            else throw new Error('Your request is recorded. The case is deleted when the other party asks too.')
          }}>Delete case</Act>
        </>
      )}
    </>
  )
}

interface Submission { id: number; side: string; statement: string; relief_sought: string; confidential: boolean; created_at: string }
function Submissions({ c }: { c: Case }) {
  const q = useGet<Submission[]>(`/cases/${c.id}/submissions`)
  return (
    <>
      <Load q={q}>{(rows) => !rows.length ? <Empty>Each side's account of the dispute will appear here once a party adds one below.</Empty> : (
        <ul className="ruled">
          {rows.map((s) => (
            <li key={s.id}>
              <p className="muted">Party {s.side}, {when(s.created_at)}{s.confidential ? ', confidential to this side' : ''}</p>
              <p className="whitespace-pre-wrap">{s.statement}</p>
              {s.relief_sought && <p><strong>Relief sought:</strong> {s.relief_sought}</p>}
            </li>
          ))}
        </ul>
      )}</Load>
      {sideOf(c.my_role) && (
        <>
          <h2>Add a submission</h2>
          <Form submit="Add submission" onSubmit={(d) => api(`/cases/${c.id}/submissions`, 'POST', {
            statement: d.get('statement'), relief_sought: d.get('relief_sought'), confidential: d.has('confidential'),
          })}>
            <Field label="Statement (at least 10 characters)"><textarea name="statement" required minLength={10} maxLength={50000} /></Field>
            <Field label="Relief sought (optional)"><textarea name="relief_sought" maxLength={5000} /></Field>
            <Check name="confidential" label="Confidential to my side" />
            <p className="muted">No AI agent ever sees a confidential submission.</p>
          </Form>
        </>
      )}
    </>
  )
}

const dateNote = (r: { problem: string | null; alternative: string | null }) =>
  r.alternative ? `unclear: could also be ${r.alternative}`
    : r.problem === 'two_digit_year' ? 'two-digit year: cannot be fixed'
      : r.problem === 'invalid_date' ? 'not a real calendar date'
        : `unclear: ${words(r.problem)}`

function Chronology({ c }: { c: Case }) {
  const q = useGet<{ date: string | null; raw: string | null; role: string | null; problem: string | null; alternative: string | null; evidence_id: number; evidence_title: string; side: string; snippet: string }[]>(`/cases/${c.id}/chronology`)
  return (
    <Load q={q}>{(rows) => (
      <Table head={['Date', 'As written', 'Role', 'Evidence', 'Side', 'Passage']} empty="Dates found in uploaded evidence will appear here. Upload a document under Evidence."
        rows={rows.map((r, i) => ({ key: i, cells: [
          <>
            <span className="whitespace-nowrap">{r.date ?? 'not fixed'}</span>
            {r.problem && <p className="error">{dateNote(r)}</p>}
          </>,
          <span className="whitespace-nowrap">{r.raw ?? ''}</span>, r.role && r.role !== 'unspecified' ? r.role : 'not stated',
          <><EvidenceCite caseId={c.id} id={r.evidence_id} /> {r.evidence_title}</>, <span className="whitespace-nowrap">Party {r.side}</span>,
          <p className="min-w-56">{r.snippet}</p>] }))} />
    )}</Load>
  )
}

function Proceedings({ c }: { c: Case }) {
  const q = useGet<Summary[]>(`/cases/${c.id}/proceedings`)
  return (
    <>
      <Load q={q}>{(rows) => (
        <Table head={['Started', 'Kind', 'Mode', 'Status', 'Stage', '']} empty="Proceedings will appear here once a party starts one below."
          rows={[...rows].reverse().map((p) => ({ key: p.id, cells: [when(p.created_at), words(p.kind), p.mode,
            isLive(p.status) ? `${words(p.status)}…` : words(p.status), words(p.stage) || 'not started', <ProceedingLink p={p.id}>Open in Courtroom</ProceedingLink>] }))} />
      )}</Load>
      {isParty(c.my_role) && (
        <>
          <h2>Start a proceeding</h2>
          <StartForm caseId={c.id} />
        </>
      )}
    </>
  )
}

function StartForm({ caseId }: { caseId: string }) {
  const navigate = useNavigate()
  const modes = useGet<Modes>('/modes')
  const [mode, setMode] = useState<Mode>('comprehensive')
  return (
    <Load q={modes}>{({ modes: listed, always_on, experimental }) => { const all = { ...listed, ...experimental }; return (
      <Form submit="Start proceeding" reset={false} onSubmit={async (d) => {
        const p = await api<Summary>(`/cases/${caseId}/proceedings`, 'POST', { mode, max_rounds: Number(d.get('max_rounds') ?? 2), skip_human: d.has('skip_human'), advocacy: mode === 'symbolic' ? String(d.get('advocacy') ?? 'off') : 'off' })
        navigate(`/proceedings/${p.id}`)
      }}>
        <fieldset>
          <legend className="muted mb-1">Mode</legend>
          <div className="flex flex-wrap gap-x-4">
            {(Object.keys(all) as Mode[]).map((m) => (
              <label key={m} className="flex items-start gap-2"><input type="radio" name="mode" value={m} checked={mode === m} onChange={() => setMode(m)} />{m}{m in (experimental ?? {}) ? ' (experimental)' : ''}</label>
            ))}
          </div>
        </fieldset>
        <section aria-label="What this mode does">
          {all[mode].warning && <p role="alert" className="error">{all[mode].warning}</p>}
          <Facts items={[
            ['Target', all[mode].target], ['Model calls', all[mode].model_calls],
            ['Performs', <ul>{all[mode].performs.map((x) => <li key={x}>{x}</li>)}</ul>],
            ['Omits', all[mode].omits.length ? <ul>{all[mode].omits.map((x) => <li key={x}>{x}</li>)}</ul> : 'Nothing'],
            ['Always on', <ul>{always_on.map((x) => <li key={x}>{x}</li>)}</ul>],
          ]} />
        </section>
        {mode === 'symbolic' && (
          <Field label="Advocates (experimental)">
            <select name="advocacy" defaultValue="adaptive">
              <option value="adaptive">Adaptive: both advocates argue only where a rule finds a reason</option>
              <option value="always">Always: both advocates may challenge every condition</option>
              <option value="off">Off: two independent readings only</option>
            </select>
          </Field>
        )}
        {mode === 'comprehensive' && (
          <>
            <Field label="Maximum debate rounds"><select name="max_rounds" defaultValue="2">{[1, 2, 3, 4].map((n) => <option key={n}>{n}</option>)}</select></Field>
            <Check name="skip_human" label="Do not wait for answers to cross-examination questions" />
          </>
        )}
      </Form>
    ) }}</Load>
  )
}

function Audit({ c }: { c: Case }) {
  const q = useGet<{ id: number; type: string; actor_id: string | null; data: Record<string, unknown>; at: string; hash: string }[]>(`/cases/${c.id}/audit`)
  const who = (id: string | null) => c.members.find((m) => m.user_id === id)?.display_name ?? (id ? id.slice(0, 8) : 'system')
  return (
    <Load q={q}>{(rows) => (
      <Table head={['When', 'Event', 'By', 'Detail', 'Hash']} empty="Every action on this case is recorded here."
        rows={rows.map((e) => ({ key: e.id, cells: [<span className="whitespace-nowrap">{when(e.at)}</span>, words(e.type.replaceAll('.', ': ')), who(e.actor_id),
          Object.entries(e.data ?? {}).map(([k, v]) => `${words(k)}: ${typeof v === 'object' ? JSON.stringify(v) : /^[0-9a-f]{64}$/.test(String(v)) ? `${String(v).slice(0, 12)}…` : words(String(v))}`).join(', '),
          <Copy value={e.hash} />] }))} />
    )}</Load>
  )
}
