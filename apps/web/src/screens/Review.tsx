import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, download } from '../api'
import type { User } from '../types'
import { Act, Empty, ErrorText, Field, Form, Load, Tabs, useGet, useTab, when, words } from '../ui'

const TABS = ['Holdings', 'Treatment']
const STATUSES = ['unreviewed', 'reviewer_approved', 'reviewer_disputed', 'reviewer_corrected', 'reviewer_needs_more_work']
const VERDICTS = [['approved', 'Approve'], ['disputed', 'Dispute'], ['corrected', 'Correct'], ['needs_more_work', 'Needs more work']]
interface Item {
  target_type: string; target_id: string; review_status: string; question: string
  judgment?: string; title?: string; citation?: string | null; kind?: string; text?: string; report_pages?: number[]
  citing?: string; citing_title?: string; cited?: string | null; cited_text?: string; treatment?: string; passage?: string
}
interface Entry { id: number; verdict: string; note: string; correction: string; supersedes_id: number | null; created_at: string; reviewer: string; declared_qualification: string; qualification_note: string }

export function Review() {
  const [tab, setTab] = useTab(TABS)
  const [status, setStatus] = useState(STATUSES[0])
  const [judgment, setJudgment] = useState('')
  const [recorded, setRecorded] = useState('')
  const type = tab === 'Holdings' ? 'holding' : 'treatment'
  const query = new URLSearchParams({ type, status })
  if (judgment) query.set('judgment', judgment)
  const q = useGet<{ items: Item[] }>(`/review/queue?${query}`)
  return (
    <div className="max-w-5xl">
      <h1>Review</h1>
      <p className="mb-3">Record your own view of machine-read holdings and treatment notes. A review is one person's view; it certifies nothing.</p>
      <Declaration />
      <h2>Queue</h2>
      <Tabs tabs={TABS} value={tab} onChange={setTab} />
      <div className="mb-2 flex flex-wrap items-end gap-3">
        <Form submit="Filter" reset={false} className="!flex-row flex-wrap items-end" onSubmit={async (d) => setJudgment((d.get('judgment') as string).trim())}>
          <Field label="Judgment key, for example maula-bux-1969"><input name="judgment" /></Field>
        </Form>
        <div><Field label="Review status"><select value={status} onChange={(e) => setStatus(e.target.value)}>{STATUSES.map((s) => <option key={s} value={s}>{words(s)}</option>)}</select></Field></div>
      </div>
      {recorded && <p role="status" className="mb-2 font-semibold">{recorded}</p>}
      <div role="tabpanel" aria-labelledby={`tab-${tab}`}>
        <Load q={q}>{({ items }) => !items.length ? <Empty>Nothing {words(status)} here. Change the status or the judgment filter.</Empty> : (
          <>
            <p className="muted">{items.length === 50 ? 'First 50 items; filter by judgment to see others.' : `${items.length} items`}</p>
            <ul className="ruled">{items.map((i) => <Row key={`${i.target_type}${i.target_id}`} item={i} onRecorded={setRecorded} />)}</ul>
          </>
        )}</Load>
      </div>
      <h2>Export</h2>
      <Act run={() => download('/review/export', 'newgenjudge-reviews.json')}>Export all reviews</Act>
    </div>
  )
}

function Declaration() {
  const me = useGet<User>('/auth/me')
  return <Load q={me}>{(u) => <DeclarationFor key={u.id} id={u.id} />}</Load>
}
function DeclarationFor({ id }: { id: string }) {
  // shortcut: the API cannot read a declaration back, so it is remembered for this browser session only.
  const store = `ngj.declaration.${id}`
  const [d, setD] = useState<{ declaration: string; note: string } | null>(() => JSON.parse(sessionStorage.getItem(store) ?? 'null'))
  return (
    <section aria-label="Your declaration">
      <h2>Your declaration</h2>
      {d ? (
        <div className="mb-3">
          <p><strong>Declared:</strong> {d.declaration}</p>
          <p className="error">{d.note}</p>
        </div>
      ) : <p className="muted mb-2">Required before your first review. It is shown beside every review you make. A declaration from an earlier session cannot be shown here.</p>}
      <Form submit={d ? 'Replace declaration' : 'Record declaration'} onSubmit={async (data) => {
        const r = await api<{ declaration: string; note: string }>('/review/declaration', 'PUT', { declaration: data.get('declaration') })
        sessionStorage.setItem(store, JSON.stringify(r))
        setD(r)
      }}>
        <Field label="Your qualification, in your own words (10 to 500 characters)"><input name="declaration" required minLength={10} maxLength={500} /></Field>
      </Form>
    </section>
  )
}

function Row({ item: i, onRecorded }: { item: Item; onRecorded: (s: string) => void }) {
  const qc = useQueryClient()
  const [note, setNote] = useState('')
  const [correction, setCorrection] = useState('')
  const [open, setOpen] = useState(false)
  const m = useMutation({
    mutationFn: (verdict: string) => api('/review', 'POST', { target_type: i.target_type, target_id: i.target_id, verdict, note, correction }),
    onSuccess: (_, verdict) => {
      onRecorded(`Recorded: ${words(verdict)}, ${i.target_type} ${i.target_id}.`)
      setNote('')
      setCorrection('')
      void qc.invalidateQueries()
    },
  })
  const key = (i.judgment ?? i.citing)!
  const link = <Link to={`/library?tab=Judgments&j=${key}`}>{i.title ?? i.citing_title}</Link>
  const needsDeclaration = m.error?.message.startsWith('Record your qualification')
  return (
    <li aria-label={`${i.target_type} ${i.target_id}`}>
      <p className="muted">{i.target_type === 'holding' ? words(i.kind) : `${words(i.treatment)}: ${i.cited ?? i.cited_text}`}, {words(i.review_status)}</p>
      <p>{link}{i.citation ? `, ${i.citation}` : ''}{!!i.report_pages?.length && `, pages ${i.report_pages.join(', ')}`}</p>
      <p className="my-2 whitespace-pre-wrap font-serif">{i.text ?? i.passage}</p>
      <p className="font-semibold">{i.question}</p>
      <div className="mt-2 grid max-w-3xl gap-2 sm:grid-cols-2">
        <Field label="Note (optional)"><textarea value={note} onChange={(e) => setNote(e.target.value)} maxLength={4000} /></Field>
        <Field label="Correction text (required for Correct)"><textarea value={correction} onChange={(e) => setCorrection(e.target.value)} maxLength={8000} /></Field>
      </div>
      <div className="mt-2 flex flex-wrap gap-2">
        {VERDICTS.map(([v, label]) => <button key={v} type="button" className="btn" disabled={m.isPending} onClick={() => m.mutate(v)}>{label}</button>)}
        <button type="button" className="btn" aria-expanded={open} onClick={() => setOpen(!open)}>History</button>
      </div>
      {needsDeclaration ? <p className="error" role="alert">Record your declaration first, in the form at the top of this page.</p> : <ErrorText error={m.error} />}
      {open && <History type={i.target_type} id={i.target_id} />}
    </li>
  )
}

function History({ type, id }: { type: string; id: string }) {
  const q = useGet<Entry[]>(`/review/history/${type}/${id}`)
  return (
    <Load q={q}>{(rows) => !rows.length ? <Empty>No review has been recorded for this item.</Empty> : (
      <ol className="ruled mt-2" aria-label="History">
        {rows.map((r) => (
          <li key={r.id}>
            <p><strong>{words(r.verdict)}</strong> by {r.reviewer}, {when(r.created_at)}{r.supersedes_id && ', replaces their earlier review'}</p>
            <p className="muted">{r.declared_qualification}. {r.qualification_note}</p>
            {r.note && <p>Note: {r.note}</p>}
            {r.correction && <p>Correction: {r.correction}</p>}
          </li>
        ))}
      </ol>
    )}</Load>
  )
}
