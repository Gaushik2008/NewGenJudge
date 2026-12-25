import { useState } from 'react'
import { api } from '../api'
import type { Case } from '../types'
import { Act, Empty, Facts, Field, Form, Load, Table, isParty, money, sideOf, useGet, when, words } from '../ui'

interface Calc { name: string; formula: string; inputs: Record<string, unknown>; steps: string[]; assumptions: string[]; result: string; note: string; basis?: string }
const KINDS = ['outstanding', 'simple_interest', 'compound_interest', 'deposit_refund']
const list = (s: string) => s.split(/[,\s]+/).filter(Boolean)

export function Calculations({ c }: { c: Case }) {
  const q = useGet<Calc[]>(`/cases/${c.id}/calculations`)
  const [kind, setKind] = useState(KINDS[0])
  const interest = kind.endsWith('interest')
  return (
    <>
      <Form submit="Calculate" onSubmit={async (d) => {
        const v = (k: string) => (d.get(k) as string | null) ?? ''
        const deductions = Object.fromEntries(v('deductions').split('\n').filter((l) => l.trim()).map((l) => {
          const i = l.lastIndexOf('=')
          if (i < 1) throw new Error(`Write each deduction as "name = amount". Could not read: ${l}`)
          return [l.slice(0, i).trim(), l.slice(i + 1).trim()]
        }))
        await api(`/cases/${c.id}/calculations`, 'POST', {
          kind, amount: v('amount'), basis: v('basis'), payments: list(v('payments')), deductions,
          evidence_ids: list(v('evidence_ids')).map((x) => Number(x.replace('#', ''))),
          ...(interest && { annual_rate_percent: v('rate'), start: v('start'), end: v('end') }),
          ...(kind === 'compound_interest' && { periods_per_year: Number(v('periods')) }),
        })
      }}>
        <Field label="Kind"><select value={kind} onChange={(e) => setKind(e.target.value)}>{KINDS.map((k) => <option key={k} value={k}>{words(k)}</option>)}</select></Field>
        <Field label="Amount in rupees"><input name="amount" type="number" min="0" step="0.01" required /></Field>
        {kind === 'outstanding' && <Field label="Payments already made (separate with commas or spaces)"><input name="payments" /></Field>}
        {kind === 'deposit_refund' && <Field label="Deductions, one per line as name = amount"><textarea name="deductions" /></Field>}
        {interest && (
          <>
            <Field label="Annual rate, percent"><input name="rate" type="number" min="0" max="100" step="0.01" required /></Field>
            <Field label="From"><input name="start" type="date" required /></Field>
            <Field label="To"><input name="end" type="date" required /></Field>
          </>
        )}
        {kind === 'compound_interest' && <Field label="Compounding periods per year"><input name="periods" type="number" min="1" max="365" defaultValue="12" required /></Field>}
        {interest && <Field label="Basis for the rate (optional)"><input name="basis" maxLength={500} /></Field>}
        <Field label="Supporting evidence numbers (optional, e.g. 1, 2)"><input name="evidence_ids" /></Field>
      </Form>
      <h2>Saved calculations</h2>
      <Load q={q}>{(rows) => !rows.length ? <Empty>Results with their formula and steps will appear here after you calculate.</Empty> : (
        <>
          {rows.map((r, i) => (
            <section key={i} className="mb-4">
              <h3>{r.name}: {money(r.result)}</h3>
              <Facts items={[
                ['Formula', r.formula],
                ['Inputs', Object.entries(r.inputs).map(([k, v]) => `${words(k)}: ${typeof v === 'object' ? JSON.stringify(v) : String(v)}`).join(', ')],
                ['Steps', <ul>{r.steps.map((s, n) => <li key={n}>{s}</li>)}</ul>],
                ['Assumptions', <ul>{r.assumptions.map((s, n) => <li key={n}>{s}</li>)}</ul>],
                ['Result', r.result], ['Note', r.note],
              ]} />
            </section>
          ))}
        </>
      )}</Load>
    </>
  )
}

interface Obligation { id: number; by_side: string; description: string; due: string | null; done_at: string | null; confirmed_at: string | null }
interface Proposal { id: number; kind: string; terms: string; amount: string | null; status: string; approved_by_sides: string[]; obligations: Obligation[]; created_at: string; note: string }
const PROPOSALS = ['partial_payment', 'instalments', 'refund', 'replacement', 'repair', 'contract_completion', 'other']

export function Settlement({ c }: { c: Case }) {
  const base = `/cases/${c.id}`
  const q = useGet<Proposal[]>(`${base}/settlements`)
  const zone = useGet<{ both_recorded: boolean; overlap: boolean | null; meaning?: string }>(`${base}/settlement-zone`)
  const side = sideOf(c.my_role)
  const party = isParty(c.my_role)
  const [obligations, setObligations] = useState(0)
  return (
    <>
      <Load q={q}>{(rows) => !rows.length ? <Empty>Proposals will appear here once a party or mediator makes one below.</Empty> : (
        <ul className="ruled">
          {rows.map((s) => (
            <li key={s.id}>
              <h3>{words(s.kind)}{s.amount !== null && `, ${money(s.amount)}`}</h3>
              <p className="muted">{s.status}. Approved by: {s.approved_by_sides.map((x) => `Party ${x}`).join(', ') || 'neither side'}. {when(s.created_at)}</p>
              <p className="whitespace-pre-wrap">{s.terms}</p>
              <p className="muted">{s.note}</p>
              {party && s.status === 'proposed' && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {!s.approved_by_sides.includes(side!) && <Act variant="btn-primary" run={() => api(`${base}/settlements/${s.id}/decision`, 'POST', { approve: true })}>Approve</Act>}
                  <Act variant="btn-danger" confirm="Reject this proposal?" run={() => api(`${base}/settlements/${s.id}/decision`, 'POST', { approve: false })}>Reject</Act>
                </div>
              )}
              {!!s.obligations.length && (
                <Table head={['Owed by', 'Obligation', 'Due', 'Done', '']} empty=""
                  rows={s.obligations.map((o) => {
                    const mine = side === o.by_side
                    const can = party && s.status === 'accepted' && (mine ? !o.done_at : !!o.done_at && !o.confirmed_at)
                    return { key: o.id, cells: [`Party ${o.by_side}`, o.description, o.due ?? 'no date',
                      o.confirmed_at ? 'confirmed' : o.done_at ? 'done, unconfirmed' : 'open',
                      can ? <Act run={() => api(`${base}/settlements/${s.id}/obligations/${o.id}`, 'POST')}>{mine ? 'Mark done' : 'Confirm'}</Act> : null] }
                  })} />
              )}
            </li>
          ))}
        </ul>
      )}</Load>
      {(party || c.my_role === 'mediator') && (
        <>
          <h2>Propose terms</h2>
          <Form submit="Propose" onSubmit={async (d) => {
            const due = d.getAll('due'), by = d.getAll('by_side'), what = d.getAll('description')
            await api(`${base}/settlements`, 'POST', {
              kind: d.get('kind'), terms: d.get('terms'), amount: d.get('amount') || null,
              obligations: what.map((description, i) => ({ by_side: by[i], description, due: due[i] || null })),
            })
            setObligations(0)
          }}>
            <Field label="Kind"><select name="kind">{PROPOSALS.map((k) => <option key={k} value={k}>{words(k)}</option>)}</select></Field>
            <Field label="Terms (at least 10 characters)"><textarea name="terms" required minLength={10} maxLength={5000} /></Field>
            <Field label="Amount in rupees (optional)"><input name="amount" type="number" min="0" step="0.01" /></Field>
            {Array.from({ length: obligations }, (_, i) => (
              <fieldset key={i} className="grid gap-2 border-t border-rule pt-2 sm:grid-cols-[6rem_1fr_10rem]">
                <legend className="muted">Obligation {i + 1}</legend>
                <Field label="Owed by"><select name="by_side"><option value="A">Party A</option><option value="B">Party B</option></select></Field>
                <Field label="What must be done"><input name="description" required minLength={3} maxLength={500} /></Field>
                <Field label="Due (optional)"><input name="due" type="date" /></Field>
              </fieldset>
            ))}
            <div className="flex gap-2">
              <button type="button" className="btn" disabled={obligations >= 24} onClick={() => setObligations(obligations + 1)}>Add obligation</button>
              {obligations > 0 && <button type="button" className="btn" onClick={() => setObligations(obligations - 1)}>Remove last</button>}
            </div>
          </Form>
        </>
      )}
      <h2>Private settlement limit</h2>
      {party && (
        <Form submit="Record my limit" onSubmit={(d) => api(`${base}/settlement-range`, 'PUT', { amount: d.get('amount') })}>
          <Field label={side === 'A' ? 'The least you would accept, in rupees (private)' : 'The most you would pay, in rupees (private)'}>
            <input name="amount" type="number" min="0" step="0.01" required />
          </Field>
        </Form>
      )}
      <Load q={zone}>{(z) => (
        <p className="mt-2" role="status">
          {!z.both_recorded ? 'Both parties have not yet recorded a limit, so no overlap check is possible.'
            : `${z.overlap ? 'The two private limits overlap.' : 'The two private limits do not overlap.'} ${z.meaning ?? ''}`}
        </p>
      )}</Load>
    </>
  )
}
