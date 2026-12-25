import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api } from '../api'
import { CaseCite, Cites, StatuteCite } from '../inspector'
import type { Argument, Case, Evidence, Proceeding, Side, Summary } from '../types'
import { Act, Check, Empty, ErrorText, Exports, Field, Form, Load, Notice, ProceedingLink, STATE_TEXT, Skeleton, Table, Tabs, isLive, isParty, sideOf, useGet, usePerCase, when, words } from '../ui'

export function CourtroomList() {
  const cases = useGet<Case[]>('/cases')
  const all = usePerCase<Summary>(cases.data, 'proceedings')
  return (
    <div className="max-w-5xl">
      <h1>Courtroom</h1>
      <ErrorText error={cases.error ?? all.error} />
      {cases.error ? null : all.pending ? <Skeleton /> : (
        <Table head={['Case', 'Kind', 'Status', 'Stage', 'Started']}
          empty="Your proceedings will appear here. Start one from a case's Proceedings tab, or run a Historical Replay."
          rows={[...all.rows].sort((a, b) => b.item.created_at.localeCompare(a.item.created_at)).map(({ item: p, case: c }) => ({
            key: p.id, cells: [<ProceedingLink p={p.id}>{c.title}</ProceedingLink>, words(p.kind), words(p.status), words(p.stage) || 'not started', when(p.created_at)] }))} />
      )}
    </div>
  )
}

export function Courtroom() {
  const { id = '' } = useParams()
  const qc = useQueryClient()
  const path = `/proceedings/${id}`
  const p = useQuery({ queryKey: [path], queryFn: () => api<Proceeding>(path), refetchInterval: (q) => (isLive(q.state.data?.status) ? 2000 : false) })
  const live = isLive(p.data?.status)
  const args = useQuery({ queryKey: [`${path}/arguments`], queryFn: () => api<Argument[]>(`${path}/arguments`), refetchInterval: live ? 2000 : false })
  // One last fetch when a run stops, and drop cached lists that showed the old status.
  useEffect(() => { if (p.data && !live) void qc.invalidateQueries() }, [p.data?.status]) // eslint-disable-line react-hooks/exhaustive-deps
  return <Load q={p}>{(data) => <Room key={id} p={data} args={args.data} argsError={args.error} />}</Load>
}

const COLUMNS = ['Advocate A', 'Bench', 'Advocate B']

function Room({ p, args, argsError }: { p: Proceeding; args: Argument[] | undefined; argsError: Error | null }) {
  const c = useGet<Case>(`/cases/${p.case_id}`)
  const [tab, setTab] = useState('Bench')
  const column = (name: string, body: React.ReactNode) => (
    <section key={name} aria-label={name} tabIndex={0}
      className={`min-w-0 px-3 pb-8 lg:block lg:min-h-0 lg:overflow-y-auto ${tab === name ? '' : 'hidden'}`}>
      <h2 className="mt-2">{name}</h2>
      {body}
    </section>
  )
  const advocate = (side: Side) => <Advocate p={p} side={side} args={args?.filter((a) => a.side === side)} error={argsError} />
  return (
    <div className="flex flex-col lg:h-full">
      <h1 className="mb-1">{c.data?.title ?? 'Courtroom'}</h1>
      <p className="muted mb-2">
        {words(p.kind)}, {words(p.status)}, round {p.round}. {p.model && `Model ${p.model}, ${p.tokens_used.toLocaleString('en-IN')} tokens. `}
        <Link to={`/cases/${p.case_id}?tab=Proceedings`}>Back to case</Link>
        {p.parent_id && <> . <ProceedingLink p={p.parent_id}>Original proceeding</ProceedingLink></>}
      </p>
      <div className="lg:hidden"><Tabs tabs={COLUMNS} value={tab} onChange={setTab} /></div>
      <div className="grid min-h-0 flex-1 divide-rule border-t border-rule lg:grid-cols-3 lg:grid-rows-1 lg:divide-x">
        {column('Advocate A', advocate('A'))}
        {column('Bench', <Bench p={p} c={c.data} />)}
        {column('Advocate B', advocate('B'))}
      </div>
    </div>
  )
}

const Bullets = ({ title, items }: { title: string; items: string[] | undefined }) =>
  items?.length ? <><h3>{title}</h3><ul className="ruled">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></> : null

function Advocate({ p, side, args, error }: { p: Proceeding; side: Side; args: Argument[] | undefined; error: Error | null }) {
  const o = p.state.openings?.[side]
  const closing = p.state.closings?.[side]
  if (!args) return error ? <ErrorText error={error} /> : <Skeleton />
  if (!o && !args.length) return <Empty>{isLive(p.status) ? 'The advocate has not spoken yet. Arguments appear here as they are made.' : 'This proceeding has no arguments from this advocate.'}</Empty>
  return (
    <>
      {o && (
        <>
          <h3>Position</h3><p>{o.position}</p>
          <h3>Resolution sought</h3><p>{o.requested_resolution}</p>
          <Bullets title="Acknowledged weaknesses" items={o.known_weaknesses} />
          {!!o.adverse_authorities?.length && <><h3>Authority against this side</h3><ul className="ruled">{o.adverse_authorities.map((j, i) => <li key={i}><CaseCite j={j} /></li>)}</ul></>}
        </>
      )}
      {[['Opening', 'opening'], ['Challenges', 'challenge'], ['Rebuttals', 'rebuttal']].map(([title, kind]) => {
        const rows = args.filter((a) => a.kind === kind)
        return rows.length ? (
          <div key={kind}>
            <h3>{title}</h3>
            <ul className="ruled">
              {rows.map((a) => (
                <li key={a.ref} id={a.ref}>
                  <p className="muted">{a.ref}, issue {a.issue_id}, basis {words(a.basis)}{a.responds_to && `, answers ${a.responds_to}`}{a.ground && ` (${words(a.ground)})`}</p>
                  <p>{a.claim}</p>
                  {a.reasoning && <p className="text-sm">{a.reasoning}</p>}
                  {a.weaknesses?.map((w, i) => <p key={i} className="text-sm">Weakness: {w}</p>)}
                  <p className="muted">{a.outcome && `Outcome: ${words(a.outcome)}. `}References: {words(a.verification)}. Uncertainty: {a.uncertainty}.</p>
                  <Cites refs={a.refs} caseId={p.case_id} />
                </li>
              ))}
            </ul>
          </div>
        ) : null
      })}
      {closing && (
        <>
          <h3>Closing</h3><p>{closing.summary}</p>
          <Bullets title="Concessions" items={closing.concessions} />
          <Bullets title="Still disputed" items={closing.disputed_facts} />
        </>
      )}
    </>
  )
}

function Bench({ p, c }: { p: Proceeding; c: Case | undefined }) {
  const s = p.state
  const path = `/proceedings/${p.id}`
  const side = c ? sideOf(c.my_role) : null
  const open = p.questions.filter((q) => !q.answer)
  const at = p.stages.indexOf(p.stage ?? '')
  const party = !!c && isParty(c.my_role)
  const final = ['completed', 'cancelled', 'halted'].includes(p.status)
  return (
    <>
      {p.labels.map((l) => <Notice key={l}><strong>{l}</strong></Notice>)}
      {p.error && <Notice><span role="alert">{p.error}</span></Notice>}
      {p.status.startsWith('waiting_') && p.status !== 'waiting_human' && (
        <Notice>Waiting for {words(p.status.slice(8))}. Complete it on the <Link to={`/cases/${p.case_id}`}>case</Link>, then resume below.</Notice>
      )}
      <h3>Stages</h3>
      <ol className="list-decimal pl-6 text-sm">
        {p.stages.map((st, i) => {
          const current = i === at && p.status !== 'completed'
          return <li key={st} aria-current={current ? 'step' : undefined} className={current ? 'bg-navy-tint font-semibold text-navy' : i <= at ? '' : 'text-muted'}>{words(st)}{current && ` (${words(p.status)})`}</li>
        })}
      </ol>
      <p className="sr-only" role="status">{words(p.status)} {words(p.stage)}</p>
      {s.debate_ended && <p className="muted">Debate ended: {s.debate_ended.reason}.</p>}

      {!!s.issues?.length && <><h3>Issues</h3><ul className="ruled">{s.issues.map((i) => <li key={i.id}><strong>{i.id}</strong> {i.question}</li>)}</ul></>}

      {!!p.questions.length && (
        <>
          <h3>Cross-examination</h3>
          <ul className="ruled">
            {p.questions.map((q) => (
              <li key={q.id}>
                <p className="muted">{q.id}, to Party {q.to_side}</p>
                <p>{q.question}</p>
                {q.why && <p className="muted">Why asked: {q.why}</p>}
                {q.answer ? <p><strong>Answer:</strong> {q.answer}</p>
                  : p.status === 'waiting_human' && q.to_side === side ? (
                    <Form submit="Send answer" onSubmit={(d) => api(`${path}/answers`, 'POST', { question_id: q.id, answer: d.get('answer') })}>
                      <Field label="Your answer"><textarea name="answer" required maxLength={4000} /></Field>
                    </Form>
                  ) : <p className="muted">Not answered. No answer is assumed.</p>}
              </li>
            ))}
          </ul>
          {p.status === 'waiting_human' && !!open.length && party && (
            <Act confirm="Unanswered questions stay unanswered." run={() => api(`${path}/resume`, 'POST', { close_questions: true })}>Continue without the remaining answers</Act>
          )}
        </>
      )}

      {s.jurisdiction && (
        <>
          <h3>Jurisdiction pointers</h3>
          <ul className="ruled">
            {s.jurisdiction.forums.map((f) => (
              <li key={f.forum}>
                <strong>{f.forum}.</strong> {f.why} {f.check && `Check: ${f.check}`}
                <p className="flex flex-wrap gap-x-3 text-sm">{f.provisions.map((x) => <StatuteCite key={x.act_key + x.number} s={x} />)}</p>
              </li>
            ))}
            {s.jurisdiction.limitation.map((l, i) => (
              <li key={i}>Limitation, {words(l.status)}{l.last_day && ` (last day ${l.last_day})`}: {l.rule}. {l.assumption} {l.provision && <StatuteCite s={l.provision} />}</li>
            ))}
          </ul>
          {s.jurisdiction.flags.map((f) => <Notice key={f}>{f}</Notice>)}
          <p className="muted">{s.jurisdiction.note}</p>
        </>
      )}

      {s.reverse_trial && (
        <>
          <h3>ReverseTrial</h3>
          <ul className="ruled">
            {Object.entries(s.reverse_trial.by_side).map(([k, x]) => (
              <li key={k}>
                <p>Party {k}'s case was re-prepared by {x.prepared_by}.</p>
                {([['Used only in reversal', x.used_only_in_reversal], ['Used only originally', x.used_only_originally]] as const).map(([t, v]) => (
                  <p key={t} className="text-sm">{t}: {Object.values(v).flat().map(String).join(', ') || 'nothing'}</p>
                ))}
                {x.weaknesses_named_in_reversal.map((w, i) => <p key={i} className="text-sm">Weakness named: {w}</p>)}
              </li>
            ))}
          </ul>
          <p>Escalated to the judge: {s.reverse_trial.escalated_to_judge ? 'yes' : 'no'}.</p>
          <p className="muted">{s.reverse_trial.note}</p>
        </>
      )}

      {s.assessment && (
        <>
          <h3>Findings (version {s.assessment.version}, {s.assessment.by})</h3>
          <ul className="ruled">
            {s.assessment.findings.map((f) => (
              <li key={f.issue_id}>
                <p><strong>{f.issue_id}: {STATE_TEXT[f.state] ?? words(f.state)}</strong></p>
                <p>{f.reasoning}</p>
                {f.burden && <p className="text-sm">Burden: {f.burden}</p>}
                {f.unresolved.map((u, i) => <p key={i} className="text-sm">Unresolved: {u}</p>)}
                {f.guards.map((g, i) => <p key={i} className="error">Safeguard applied: {g}</p>)}
                <Cites refs={f} caseId={p.case_id} />
              </li>
            ))}
          </ul>
          <h3>Non-binding recommendation</h3>
          <p>{s.assessment.recommendation || 'None.'}</p>
        </>
      )}

      {s.stress_test && (
        <>
          <h3>Stress test</h3>
          <ul className="ruled">
            {s.stress_test.items.map((i) => (
              <li key={i.issue_id}>
                <p><strong>{i.issue_id}: {words(i.verdict)}</strong>. Strongest counter: {i.strongest_counter}</p>
                {i.hidden_assumptions?.map((h, n) => <p key={n} className="text-sm">Assumption: {h}</p>)}
              </li>
            ))}
          </ul>
        </>
      )}

      {s.bias_audit && (
        <>
          <h3>Bias audit</h3>
          <ul className="ruled">
            {s.bias_audit.procedural_checks.map((x) => (
              <li key={x.check}><span className={x.passed ? '' : 'error'}>{x.passed ? 'Passed' : 'Flagged'}:</span> {x.check}. <span className="muted">{x.detail}</span></li>
            ))}
            {s.bias_audit.label_swap && (
              <li>
                Label-swap test: {s.bias_audit.label_swap.inconsistent.length ? `inconsistent on ${s.bias_audit.label_swap.inconsistent.join(', ')}` : 'no inconsistent issues'}. {s.bias_audit.label_swap.explanation}
                {s.bias_audit.label_swap.issues.map((i) => <p key={i.issue_id} className="text-sm">{i.issue_id}: originally {words(i.original)}; swapped {words(i.got_when_swapped)}; {i.consistent ? 'consistent' : 'not consistent'}.</p>)}
              </li>
            )}
          </ul>
          <p className="muted">{s.bias_audit.note}</p>
        </>
      )}

      {s.review && (
        <>
          <h3>Review outcome: {words(s.review.outcome)}</h3>
          {s.review.reasons.map((r, i) => <p key={i}>{r}</p>)}
          <p className="muted">{s.review.note}</p>
        </>
      )}

      {!!s.rejected?.length && (
        <>
          <h3>References the system refused</h3>
          <ul className="ruled">{s.rejected.map((r, i) => <li key={i}>{r.agent}: {r.problems.join('; ')}</li>)}</ul>
        </>
      )}

      <Actions p={p} c={c} party={party} final={final} />
    </>
  )
}

function Verify({ id }: { id: string }) {
  const [r, setR] = useState<{ intact: boolean; recorded: string } | null>(null)
  return (
    <div className="my-2">
      <Act run={async () => setR(await api(`/proceedings/${id}/report/verify`))}>Verify report integrity</Act>
      {r && <p role="status" className={r.intact ? 'muted' : 'error'}>{r.intact ? `Intact. SHA-256 ${r.recorded}` : 'The stored report does not match its recorded hash.'}</p>}
    </div>
  )
}

const GROUNDS = ['incorrect_facts', 'missing_evidence', 'misread_contract', 'wrong_statute', 'inapplicable_precedent', 'overlooked_authority',
  'procedural_unfairness', 'calculation_error', 'new_evidence']

function Actions({ p, c, party, final }: { p: Proceeding; c: Case | undefined; party: boolean; final: boolean }) {
  const navigate = useNavigate()
  const path = `/proceedings/${p.id}`
  const child = p.status === 'completed' && (p.kind === 'trial' || p.kind === 'replay')
  const evidence = useGet<Evidence[]>(`/cases/${p.case_id}/evidence`, child)
  const disclosed = evidence.data?.filter((e) => e.disclosed) ?? []
  const start = async (what: string, body: unknown) => {
    const next = await api<Summary>(`${path}/${what}`, 'POST', body)
    navigate(`/proceedings/${next.id}`)
  }
  return (
    <>
      <h3>Actions</h3>
      {p.has_report && <><p className="muted">Export report</p><Exports p={p.id} /><Verify id={p.id} /></>}
      {p.kind === 'replay' && p.status === 'completed' && <p><Link to={`/replay?p=${p.id}`}>Compare with the actual judgment</Link></p>}
      {party && !final && p.status !== 'running' && p.status !== 'waiting_human' && <Act run={() => api(`${path}/resume`, 'POST', {})}>Resume</Act>}{' '}
      {party && !final && <Act variant="btn-danger" confirm="Stop this proceeding?" run={() => api(`${path}/cancel`, 'POST')}>Cancel proceeding</Act>}
      {child && (
        <details className="my-2 border-t border-rule pt-2">
          <summary className="cursor-pointer font-semibold">Start a what-if</summary>
          <p className="muted my-2">A separate hypothetical run. The original and the case record are not changed.</p>
          <Form submit="Run what-if" onSubmit={(d) => start('what-if', {
            exclude_evidence_ids: d.getAll('exclude').map(Number),
            assumed_facts: (d.get('facts') as string).split('\n').map((x) => x.trim()).filter(Boolean),
          })}>
            <fieldset><legend className="muted">Leave out evidence</legend>
              {disclosed.map((e) => <Check key={e.id} name="exclude" value={e.id} label={`#${e.id} ${e.title}`} />)}
            </fieldset>
            <Field label="Assume these facts, one per line (up to 10)"><textarea name="facts" /></Field>
          </Form>
        </details>
      )}
      {child && c && sideOf(c.my_role) && (
        <details className="my-2 border-t border-rule pt-2">
          <summary className="cursor-pointer font-semibold">Ask for reconsideration</summary>
          <Form submit="Ask for reconsideration" className="mt-2" onSubmit={(d) => {
            if (!d.getAll('grounds').length) return Promise.reject(new Error('Choose at least one ground.'))
            return start('reconsider', { grounds: d.getAll('grounds'), text: d.get('text'), new_evidence_ids: d.getAll('new').map(Number) })
          }}>
            <fieldset><legend className="muted">Grounds</legend>{GROUNDS.map((g) => <Check key={g} name="grounds" value={g} label={words(g)} />)}</fieldset>
            <fieldset><legend className="muted">New evidence, if relying on it</legend>
              {disclosed.map((e) => <Check key={e.id} name="new" value={e.id} label={`#${e.id} ${e.title}`} />)}
            </fieldset>
            <Field label="Explain (at least 10 characters)"><textarea name="text" required minLength={10} maxLength={5000} /></Field>
          </Form>
        </details>
      )}
    </>
  )
}
