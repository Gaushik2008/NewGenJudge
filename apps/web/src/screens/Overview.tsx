import { Link } from 'react-router'
import type { Case, Summary } from '../types'
import { Copy, ErrorText, Empty, Facts, Load, ProceedingLink, Skeleton, Table, sideOf, useGet, usePerCase, when, words } from '../ui'
import { CaseTable } from './Cases'

interface Corpus { acts: number; provisions: number; judgments: number; judgment_pages: number; lock_sha256: Record<string, string>; not_in_corpus: string[] }

export function Overview() {
  const cases = useGet<Case[]>('/cases')
  const procs = usePerCase<Summary>(cases.data, 'proceedings')
  const corpus = useGet<Corpus>('/legal/corpus')
  const consent = (cases.data ?? []).filter((c) => !c.my_consent)
  const asked = procs.rows.filter(({ item: p, case: c }) =>
    p.status === 'waiting_human' && p.questions.some((q) => q.to_side === sideOf(c.my_role) && !q.answer))
  const done = procs.rows.filter((r) => r.item.status === 'completed')
    .sort((a, b) => b.item.updated_at.localeCompare(a.item.updated_at)).slice(0, 5)

  return (
    <div className="max-w-5xl">
      <h1>Overview</h1>
      <h2>Waiting on you</h2>
      {procs.pending && !cases.error ? <Skeleton /> : !consent.length && !asked.length ? (
        <Empty>Cases that need your consent and questions put to your side will appear here.</Empty>
      ) : (
        <ul className="ruled">
          {consent.map((c) => <li key={c.id}>Consent not given: <Link to={`/cases/${c.id}`}>{c.title}</Link></li>)}
          {asked.map(({ item: p, case: c }) => <li key={p.id}>Questions for your side: <ProceedingLink p={p.id}>{c.title}</ProceedingLink></li>)}
        </ul>
      )}
      <h2>My cases</h2>
      <Load q={cases}>{(rows) => <CaseTable rows={rows} />}</Load>
      <h2>Recently completed proceedings</h2>
      <ErrorText error={procs.error} />
      {procs.pending && !cases.error ? <Skeleton /> : (
        <Table head={['Case', 'Kind', 'Completed']} empty="Completed proceedings will appear here once you start one from a case."
          rows={done.map(({ item: p, case: c }) => ({ key: p.id, cells: [<ProceedingLink p={p.id}>{c.title}</ProceedingLink>, `${words(p.kind)}, ${p.mode}`, when(p.updated_at)] }))} />
      )}
      <h2>Legal corpus</h2>
      <Load q={corpus}>{(c) => (
        <Facts items={[
          ['Acts', c.acts], ['Provisions', c.provisions], ['Judgments', c.judgments], ['Judgment pages', c.judgment_pages],
          ...Object.entries(c.lock_sha256).map(([k, v]): [string, React.ReactNode] => [k, <Copy value={v} />]),
          ['Not in the corpus', <ul>{c.not_in_corpus.map((x) => <li key={x}>{x}</li>)}</ul>],
        ]} />
      )}</Load>
    </div>
  )
}
