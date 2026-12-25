import { Link, useNavigate, useSearchParams } from 'react-router'
import { api } from '../api'
import { CaseCite, StatuteCite } from '../inspector'
import type { Case, Summary } from '../types'
import { Act, ErrorText, Facts, Load, Notice, ProceedingLink, STATE_TEXT, Skeleton, Table, useGet, usePerCase, when, words } from '../ui'

interface Packet { key: string; title: string; citation: string; decision_date: string; packet_title: string; issues: number; documents: number }
interface Comparison {
  label: string; target: { title: string; citation: string; decision_date: string }
  actual_outcome: { disposition: string; summary: string }
  issues: { id: string; question: string; court_held: string; court_favoured: string; our_state: string; comparison: string }[]
  statutes: { act_key: string; number: string; used_by_us: boolean }[]
  authorities: { key: string; scr_pages: number[]; used_by_us: boolean; available_at_the_time: boolean }[]
  contamination_controls: Record<string, unknown>; our_recommendation: string; limitations: string[]; packet_note: string
}
const yes = (b: unknown) => (b ? 'yes' : 'no')

export function Replay() {
  const [params] = useSearchParams()
  const p = params.get('p')
  return (
    <div className="max-w-5xl">
      <h1>Historical Replay</h1>
      {p ? <Compare id={p} /> : <Packets />}
    </div>
  )
}

function Packets() {
  const navigate = useNavigate()
  const q = useGet<Packet[]>('/replay')
  const cases = useGet<Case[]>('/cases')
  const runs = usePerCase<Summary>(cases.data?.filter((c) => c.status === 'replay'), 'proceedings')
  return (
    <>
      <p className="mb-3">A decided case is argued again from a written packet, with law frozen before the decision. The actual judgment is shown only after the replay finishes.</p>
      <Load q={q}>{(rows) => (
        <Table head={['Packet', 'From the case', 'Decided', 'Issues', 'Documents', '']} num={[3, 4]} empty="Replay packets appear here once the judgment corpus is loaded on the server."
          rows={rows.map((r) => ({ key: r.key, cells: [r.packet_title, `${r.title}, ${r.citation}`, r.decision_date, r.issues, r.documents,
            <Act variant="btn-primary" run={async () => navigate(`/proceedings/${(await api<Summary>(`/replay/${r.key}`, 'POST')).id}`)}>Start replay</Act>] }))} />
      )}</Load>
      <h2>My replays</h2>
      <ErrorText error={cases.error ?? runs.error} />
      {cases.error ? null : runs.pending ? <Skeleton /> : (
        <Table head={['Replay', 'Status', 'Started', 'Comparison']} empty="Replays you start will be listed here."
          rows={runs.rows.map(({ item: p, case: c }) => ({ key: p.id, cells: [<ProceedingLink p={p.id}>{c.title}</ProceedingLink>, words(p.status), when(p.created_at),
            p.status === 'completed' && p.kind === 'replay' ? <Link to={`/replay?p=${p.id}`}>Compare</Link> : 'not available'] }))} />
      )}
    </>
  )
}

function Compare({ id }: { id: string }) {
  const q = useGet<Comparison>(`/proceedings/${id}/replay`)
  return (
    <>
      <p className="mb-3"><Link to="/replay">All replays</Link> . <ProceedingLink p={id}>Courtroom for this replay</ProceedingLink></p>
      <Load q={q}>{(r) => (
        <>
          <Notice><strong>{r.label}</strong></Notice>
          <Notice>
            <strong>Limitations</strong>
            <ul className="list-disc pl-5">{r.limitations.map((l, i) => <li key={i}>{l}</li>)}</ul>
          </Notice>
          <p className="muted">{r.packet_note}</p>
          <h2>{r.target.title}</h2>
          <Facts items={[['Citation', r.target.citation], ['Decided', r.target.decision_date], ['Court outcome', `${r.actual_outcome.disposition}. ${r.actual_outcome.summary}`], ['Our recommendation', r.our_recommendation]]} />
          <h2>Issue by issue</h2>
          <Table head={['Issue', 'Court held', 'Court favoured', 'Our state', 'Comparison']} empty="The packet records no issues."
            rows={r.issues.map((i) => ({ key: i.id, cells: [<p>{i.id}: {i.question}</p>, <p>{i.court_held}</p>, `Party ${i.court_favoured}`, STATE_TEXT[i.our_state] ?? words(i.our_state), i.comparison] }))} />
          <h2>Statutes the court applied</h2>
          <Table head={['Provision', 'Used by us']} empty="None recorded."
            rows={r.statutes.map((s) => ({ key: s.act_key + s.number, cells: [<StatuteCite s={s} />, yes(s.used_by_us)] }))} />
          <h2>Authorities the court relied on</h2>
          <Table head={['Judgment', 'Used by us', 'Available at the time']} empty="None recorded."
            rows={r.authorities.map((a) => ({ key: a.key, cells: [<CaseCite j={{ key: a.key, scr_page: a.scr_pages[0] }} />, yes(a.used_by_us), yes(a.available_at_the_time)] }))} />
          <h2>Contamination controls</h2>
          <Facts items={Object.entries(r.contamination_controls).map(([k, v]) => [words(k), Array.isArray(v) ? v.join(', ') || 'none' : typeof v === 'boolean' ? yes(v) : String(v)])} />
        </>
      )}</Load>
    </>
  )
}
