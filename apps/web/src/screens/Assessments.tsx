import { useQueries } from '@tanstack/react-query'
import { api } from '../api'
import type { Case, Proceeding, Summary } from '../types'
import { ErrorText, Exports, ProceedingLink, STATE_TEXT, Skeleton, Table, useGet, usePerCase, when, words } from '../ui'

export function Assessments() {
  const cases = useGet<Case[]>('/cases')
  const all = usePerCase<Summary>(cases.data, 'proceedings')
  const done = all.rows.filter((r) => r.item.status === 'completed').sort((a, b) => b.item.updated_at.localeCompare(a.item.updated_at))
  // shortcut: one request per completed proceeding for its assessment; add a list endpoint if a user has hundreds.
  const details = useQueries({ queries: done.map((r) => ({ queryKey: [`/proceedings/${r.item.id}`], queryFn: () => api<Proceeding>(`/proceedings/${r.item.id}`) })) })
  const findings = (i: number) => {
    const d = details[i]
    if (d.error) return <ErrorText error={d.error} />
    if (!d.data) return 'Loading…'
    const f = d.data.state.assessment?.findings
    return f?.length ? <ul>{f.map((x) => <li key={x.issue_id}>{x.issue_id}: {STATE_TEXT[x.state] ?? words(x.state)}</li>)}</ul> : 'No assessment recorded'
  }
  return (
    <div className="max-w-6xl">
      <h1>Assessments</h1>
      <ErrorText error={cases.error ?? all.error} />
      {cases.error ? null : all.pending ? <Skeleton /> : (
        <Table head={['Case', 'Kind', 'Completed', 'Assessment by issue', 'Export']} empty="Completed assessments will appear here once a proceeding you start has finished."
          rows={done.map(({ item: p, case: c }, i) => ({ key: p.id, cells: [<ProceedingLink p={p.id}>{c.title}</ProceedingLink>, `${words(p.kind)}, ${p.mode}`, when(p.updated_at), findings(i),
            p.has_report ? <Exports p={p.id} /> : 'No report'] }))} />
      )}
    </div>
  )
}
