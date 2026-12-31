import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api } from '../api'
import { CaseCite, Cites, EvidenceCite, StatuteCite } from '../inspector'
import type { Argument, Case, Evidence, Proceeding, ProceedingEvent, Report, Side, Summary, Symbolic } from '../types'
import { Act, Check, Empty, ErrorText, Exports, Field, Form, Load, Notice, ProceedingLink, RELEVANCE, STATE_TEXT, Skeleton, Table, Tabs, instant, isLive, isParty, sideOf, useGet, usePerCase, when, words } from '../ui'

export function CourtroomList() {
  const cases = useGet<Case[]>('/cases')
  const all = usePerCase<Summary>(cases.data, 'proceedings')
  return (
    <div className="max-w-5xl">
      <h1>Courtroom</h1>
      <ErrorText error={cases.error ?? all.error} />
      {cases.error ? null : all.pending ? <Skeleton /> : (
        <Table head={['Case', 'Kind', 'Mode', 'Status', 'Stage', 'Started']}
          empty="Your proceedings will appear here. Start one from a case's Proceedings tab, or run a Historical Replay."
          rows={[...all.rows].sort((a, b) => b.item.created_at.localeCompare(a.item.created_at)).map(({ item: p, case: c }) => ({
            key: p.id, cells: [<ProceedingLink p={p.id}>{c.title}</ProceedingLink>, words(p.kind), p.mode, words(p.status), words(p.stage) || 'not started', when(p.created_at)] }))} />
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
  const [focus, setFocus] = useState<{ ref: string } | null>(null)
  useEffect(() => { if (focus) document.getElementById(focus.ref)?.scrollIntoView({ block: 'center' }) }, [focus])
  const show = (ref: string) => {
    const side = args?.find((a) => a.ref === ref)?.side
    if (side) setTab(`Advocate ${side}`)
    setFocus({ ref })
  }
  const column = (name: string, body: React.ReactNode) => (
    <section key={name} aria-label={name} tabIndex={0}
      className={`min-w-0 px-3 pb-8 lg:block lg:min-h-0 lg:overflow-y-auto ${tab === name ? '' : 'hidden'}`}>
      <h2 className="mt-2">{name}</h2>
      {body}
    </section>
  )
  const advocate = (side: Side) => <Advocate p={p} side={side} args={args?.filter((a) => a.side === side)} error={argsError} focus={focus?.ref} />
  return (
    <div className="flex flex-col lg:h-full">
      <h1 className="mb-1">{c.data?.title ?? 'Courtroom'}</h1>
      <p className="muted mb-2 max-w-none">
        {words(p.kind)}, {p.mode} mode, {words(p.status)}, round {p.round}. {p.model && `Model ${p.model}, ${p.tokens_used.toLocaleString('en-IN')} tokens. `}
        <Link to={`/cases/${p.case_id}?tab=Proceedings`}>Back to case</Link>
        {p.parent_id && <> . <ProceedingLink p={p.parent_id}>Original proceeding</ProceedingLink></>}
      </p>
      {isLive(p.status) ? <Live p={p} /> : <Stopped p={p} party={!!c.data && isParty(c.data.my_role)} />}
      <div className="lg:hidden"><Tabs tabs={COLUMNS} value={tab} onChange={setTab} /></div>
      <div className="grid min-h-0 flex-1 divide-rule border-t border-rule lg:grid-cols-3 lg:grid-rows-1 lg:divide-x">
        {column('Advocate A', advocate('A'))}
        {column('Bench', <Bench p={p} c={c.data} show={show} />)}
        {column('Advocate B', advocate('B'))}
      </div>
    </div>
  )
}

/** Shown while queued or running: the stage in words, elapsed time, tokens and the latest events. */
function Live({ p }: { p: Proceeding }) {
  const qc = useQueryClient()
  const key = [`/proceedings/${p.id}/events`]
  const events = useQuery({
    queryKey: key, refetchInterval: 2000,
    queryFn: async () => {
      const seen = qc.getQueryData<ProceedingEvent[]>(key) ?? []
      const more = await api<ProceedingEvent[]>(`${key[0]}?after=${seen.at(-1)?.id ?? 0}`)
      return [...seen, ...more].slice(-4)
    },
  })
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t) }, [])
  const s = Math.max(0, Math.floor((now - instant(p.created_at).getTime()) / 1000))
  return (
    <section aria-label="Live status" className="mb-2 border-t border-rule pt-1 text-sm">
      <p>
        <strong role="status">{p.status === 'running' ? `Now at the ${words(p.stage)} stage` : words(p.status)}</strong>.
        {' '}Elapsed {Math.floor(s / 60)} min {s % 60} s. {p.tokens_used.toLocaleString('en-IN')} tokens used.
      </p>
      <ul className="muted">{events.data?.map((e) => <li key={e.id}>{eventText(e)}</li>)}</ul>
      <ErrorText error={events.error} />
    </section>
  )
}

function eventText({ type, payload: x }: ProceedingEvent) {
  if (type === 'agent.completed') return `${x.agent} finished in ${x.seconds} s, ${x.tokens?.toLocaleString('en-IN')} tokens`
  if (type === 'reference.rejected') return `Reference refused: ${x.problems?.join('; ')}`
  return `${words(type.replaceAll('.', ' '))}${x.stage ? `: ${words(x.stage)}` : ''}`
}

/** Why a run is not moving, and the action that helps. */
function Stopped({ p, party }: { p: Proceeding; party: boolean }) {
  const caseLink = <Link to={`/cases/${p.case_id}`}>case</Link>
  const stage = words(p.stage)
  const minBudget = Math.max(1000, p.tokens_used + 1)
  const text: Record<string, React.ReactNode> = {
    failed: <>Failed at the {stage} stage. Nothing was invented for the failed stage, and earlier stages are kept. Resume tries that stage again.</>,
    halted: <>Halted at the {stage} stage. This is final. Put right what is described on the {caseLink}, then start a new proceeding.</>,
    halted_budget: <>The token budget ran out at the {stage} stage, after {p.tokens_used.toLocaleString('en-IN')} tokens. Earlier stages are kept. Resume with a larger budget.</>,
    waiting_consent: <>Waiting for consent. Every party must give it on the {caseLink}, then resume.</>,
    waiting_submission: <>Waiting for Party A's submission. Add it on the {caseLink}, then resume.</>,
    waiting_human: <>Paused for answers to cross-examination questions, under Cross-examination in the Bench column.</>,
    cancelled: <>Cancelled. This is final. Start a new proceeding from the {caseLink}.</>,
  }
  if (!text[p.status]) return null
  return (
    <Notice>
      <p><strong>{text[p.status]}</strong></p>
      {p.error && <p role="alert">{p.error}</p>}
      {party && ['failed', 'waiting_consent', 'waiting_submission'].includes(p.status) && (
        <p className="mt-1"><Act run={() => api(`/proceedings/${p.id}/resume`, 'POST', {})}>Resume</Act></p>
      )}
      {party && p.status === 'halted_budget' && (
        <Form submit="Resume" reset={false} className="mt-2 max-w-60" onSubmit={(d) => api(`/proceedings/${p.id}/resume`, 'POST', { token_budget: Number(d.get('budget')) })}>
          <Field label="New token budget"><input type="number" name="budget" required min={minBudget} max={5000000} defaultValue={Math.min(5000000, Math.max(250000, p.tokens_used * 2))} /></Field>
        </Form>
      )}
    </Notice>
  )
}

const basisLabel = (a: Argument) => {
  const level = a.refs.support?.level ?? 'no_evidence_cited'
  if (a.basis === 'allegation') return level === 'no_evidence_cited' ? 'Allegation: no evidence cited' : 'Allegation: cited documents do not appear to address it'
  if (a.basis === 'evidence') return {
    lexical_support: 'Evidence-based: cited documents address the claim', partial: 'Evidence cited, support only partly shown',
    not_shown: 'Evidence cited, support not shown', no_evidence_cited: 'Stated as evidence, but no evidence cited',
  }[level]
  return a.basis === 'law' ? 'Point of law: authority cited' : 'Inference: not stated by any document or authority'
}

const Bullets = ({ title, items }: { title: string; items: string[] | undefined }) =>
  items?.length ? <><h3>{title}</h3><ul className="ruled">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></> : null

function Advocate({ p, side, args, error, focus }: { p: Proceeding; side: Side; args: Argument[] | undefined; error: Error | null; focus?: string }) {
  const o = p.state.openings?.[side]
  const closing = p.state.closings?.[side]
  if (!args) return error ? <ErrorText error={error} /> : <Skeleton />
  if (!o && !args.length) return <Empty>{isLive(p.status) ? 'The advocate has not spoken yet. Arguments appear here as they are made.' : 'This proceeding has no arguments from this advocate.'}</Empty>
  return (
    <>
      {p.status !== 'completed' && <p className="muted">Part of an unfinished proceeding ({words(p.status)}). What is shown here may change or stay incomplete.</p>}
      {o && (
        <>
          <h3>Position</h3><p>{o.position}</p>
          <h3>Resolution sought</h3><p>{o.requested_resolution}</p>
          <Bullets title="Acknowledged weaknesses" items={o.known_weaknesses} />
          {!!o.adverse_authorities?.length && <><h3>Authority against this side</h3><ul className="ruled">{o.adverse_authorities.map((j, i) => <li key={i}><CaseCite j={j} /></li>)}</ul></>}
        </>
      )}
      {[['Opening', 'opening'], ['Challenges', 'challenge'], ['Rebuttals', 'rebuttal'], ['ReverseTrial: this case as prepared by the other advocate', 'reverse']].map(([title, kind]) => {
        // reversed openings are a test of the case, not this advocate's own words
        const rows = args.filter((a) => (kind === 'reverse' ? a.stage === 'reverse' : a.stage !== 'reverse' && a.kind === kind))
        return rows.length ? (
          <div key={kind}>
            <h3>{title}</h3>
            <ul className="ruled">
              {rows.map((a) => (
                <li key={a.ref} id={a.ref} aria-current={focus === a.ref || undefined} className={focus === a.ref ? 'bg-navy-tint' : ''}>
                  <p className="muted">{a.ref}, issue {a.issue_id}{a.responds_to && `, answers ${a.responds_to}`}{a.ground && ` (${words(a.ground)})`}</p>
                  <p className={`font-semibold ${a.basis === 'evidence' || a.basis === 'law' ? '' : 'text-burgundy'}`}>{basisLabel(a)}</p>
                  {a.verification === 'downgraded' && <p className="font-semibold text-burgundy">Downgraded by reference checks <span className="muted font-normal">(reasons: References the system refused, in Bench)</span></p>}
                  {a.refs.support?.flags.map((x, i) => <p key={i} className="error">{x}</p>)}
                  <p>{a.claim}</p>
                  {a.reasoning && <p className="text-sm">{a.reasoning}</p>}
                  {a.weaknesses?.map((w, i) => <p key={i} className="text-sm">Weakness: {w}</p>)}
                  <p className="muted">{a.outcome && `Outcome: ${words(a.outcome)}. `}Uncertainty: {a.uncertainty}.</p>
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

function Bench({ p, c, show }: { p: Proceeding; c: Case | undefined; show: (ref: string) => void }) {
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
      <h3>Stages</h3>
      <ol className="list-inside list-decimal gap-x-3 text-sm sm:columns-2">
        {p.stages.map((st, i) => {
          const done = p.status === 'completed' || i < at
          const current = !done && i === at
          return <li key={st} aria-current={current ? 'step' : undefined} className={current ? 'bg-navy-tint font-semibold text-navy' : done ? '' : 'text-muted'}>{words(st)}: {done ? 'done' : current ? `current (${words(p.status)})` : 'pending'}</li>
        })}
      </ol>
      {s.debate_ended && <p className="muted">Debate ended: {s.debate_ended.reason}.</p>}

      {!!s.issues?.length && <><h3>Issues</h3><ul className="ruled">{s.issues.map((i) => <li key={i.id}><strong>{i.id}</strong> {i.question}</li>)}</ul></>}

      {!!s.timeline?.contradictions.length && <><h3>Date contradictions</h3><ul className="ruled">{s.timeline.contradictions.map((x, i) => <li key={i} className="text-burgundy">{x}</li>)}</ul></>}
      <Bullets title="Dates needing clarification" items={s.timeline?.clarifications} />

      {!!p.questions.length && (
        <>
          <h3>Cross-examination</h3>
          <ul className="ruled">
            {p.questions.map((q) => (
              <li key={q.id}>
                <p className="muted">{q.id}, to Party {q.to_side}{q.source === 'temporal_engine' && ', date clarification'}</p>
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

      {s.constitutional && (
        <>
          <h3>Constitution</h3>
          <p>Nature of the dispute: {words(s.constitutional.nature)}.</p>
          <ul className="ruled">
            {s.constitutional.articles.filter((a) => a.relevance !== 'not_applicable').map((a) => (
              <li key={a.article}><strong>Article {a.article}: {RELEVANCE[a.relevance] ?? words(a.relevance)}.</strong> {a.why}</li>
            ))}
          </ul>
          <p className="muted">{s.constitutional.note}</p>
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
                  <div key={t} className="text-sm">{t}: <Used v={v} caseId={p.case_id} /></div>
                ))}
                {x.weaknesses_named_in_reversal.map((w, i) => <p key={i} className="text-sm">Weakness named: {w}</p>)}
              </li>
            ))}
          </ul>
          <p>Escalated to the judge: {s.reverse_trial.escalated_to_judge ? 'yes' : 'no'}.</p>
          <p className="muted">{s.reverse_trial.note}</p>
        </>
      )}

      {s.argument_graph && (
        <section aria-label="Standing of arguments">
          <h3>Standing of arguments after the challenges</h3>
          <p className="text-sm">Still standing: {s.argument_graph.defensible.join(', ') || 'none'}. Defeated: {s.argument_graph.defeated.join(', ') || 'none'}. Undecided: {s.argument_graph.undecided.join(', ') || 'none'}.</p>
          <p className="text-sm">Issues where the parties still materially disagree: {s.argument_graph.issues_with_material_disagreement.join(', ') || 'none'}.</p>
          <p className="muted">{s.argument_graph.note}</p>
        </section>
      )}

      {s.assessment && (
        <section aria-label="Assessment by issue">
          <h3>Assessment by issue (version {s.assessment.version}, {s.assessment.by})</h3>
          <ul className="ruled">
            {s.assessment.findings.map((f) => (
              <li key={f.issue_id}>
                <h4 className="font-semibold">Assessment of issue {f.issue_id} (non-binding)</h4>
                <p className={ABSTAIN.includes(f.state) ? 'font-semibold text-burgundy' : 'font-semibold'}>{STATE_TEXT[f.state] ?? words(f.state)}</p>
                {f.support?.level === 'not_shown' && <p className="error">Evidence cited, support not shown</p>}
                <p>{f.reasoning}</p>
                {f.symbolic && <RuleEvaluation s={f.symbolic} />}
                {f.burden && <p className="text-sm">Burden: {f.burden}</p>}
                {f.unresolved.map((u, i) => <p key={i} className="text-sm">Unresolved: {u}</p>)}
                {f.guards.map((g, i) => <p key={i} className="error">Safeguard applied: {g}</p>)}
                <Cites refs={f} caseId={p.case_id} />
              </li>
            ))}
          </ul>
          <h3>Non-binding recommendation</h3>
          <p>{s.assessment.recommendation || 'None.'}</p>
        </section>
      )}

      {p.status === 'completed' && p.has_report && <SourceCoverage id={p.id} show={show} />}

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

      {s.usage && (
        <>
          <h3>Model usage</h3>
          <Table head={['Agent', 'Calls', 'Tokens', 'Seconds', 'Repairs']} num={[1, 2, 3, 4]} empty="No model was called."
            rows={Object.entries(s.usage).map(([agent, u]) => ({ key: agent, cells: [agent, u.calls, u.tokens.toLocaleString('en-IN'), u.seconds, u.repairs ?? 0] }))} />
        </>
      )}
    </>
  )
}

function SourceCoverage({ id, show }: { id: string; show: (ref: string) => void }) {
  // shortcut: coverage exists only inside the report, and reading the report writes an audit entry; cached to read it once.
  const q = useQuery({ queryKey: [`/proceedings/${id}/report`], queryFn: () => api<Report>(`/proceedings/${id}/report`), staleTime: Infinity })
  return (
    <Load q={q}>{({ source_coverage: c, repairs, recovered_evidence_mentions }) => (!c ? null : (
      <section aria-label="Source coverage">
        <h3>Source coverage</h3>
        <p><strong>Supported material assertions: {c.with_validated_support} of {c.material_assertions}{c.share !== null && ` (${Math.round(c.share * 100)}%)`}</strong></p>
        <p className="muted">{c.definition}</p>
        {!!c.unsupported_refs.length && (
          <>
            <p className="mt-2">Arguments without validated support:</p>
            <p className="flex flex-wrap gap-x-3">{c.unsupported_refs.map((r) => <button type="button" key={r} className="linkish" onClick={() => show(r)}>{r}</button>)}</p>
          </>
        )}
        {repairs && <p className="muted">Repair pass: {repairs.points_without_support} points arrived without support, {repairs.given_support} were given a reference, {repairs.marked_unsupported} stayed unsupported.</p>}
        {!!recovered_evidence_mentions && <p className="muted">{recovered_evidence_mentions} evidence numbers named only in the text were recorded as citations.</p>}
      </section>
    ))}</Load>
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

const ABSTAIN = ['insufficient_evidence', 'legal_uncertainty', 'jurisdictional_uncertainty', 'legal_review_required']

function Used({ v, caseId }: { v: Record<string, unknown[]>; caseId: string }) {
  const items = [
    ...(v.evidence ?? []).map((id) => <EvidenceCite key={`e${id}`} caseId={caseId} id={id as number} />),
    ...(v.statutes ?? []).map((x) => { const [act_key, number] = String(x).split(' s.'); return <StatuteCite key={`s${x}`} s={{ act_key, number }} /> }),
    ...(v.judgments ?? []).map((key) => <CaseCite key={`c${key}`} j={{ key: String(key) }} />),
  ]
  return items.length ? <span className="inline-flex flex-wrap gap-x-3">{items}</span> : <>nothing</>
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
      {p.has_report && p.status === 'completed' && <><p className="muted">Export report</p><Exports p={p.id} /><Verify id={p.id} /></>}
      {p.kind === 'replay' && p.status === 'completed' && <p><Link to={`/replay?p=${p.id}`}>Compare with the actual judgment</Link></p>}
      {party && p.status === 'queued' && <Act run={() => api(`${path}/resume`, 'POST', {})}>Resume</Act>}{' '}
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

// NewGenJudge 5.0 deterministic layer: identity, authority, reference recovery and exact money.
// Read-only presentation of code that ran without a model; every correction carries its reason.
function DeterministicChecks({ d }: { d: NonNullable<Symbolic['deterministic']> }) {
  const b = d.identity?.posture?.B
  const bBinding = d.identity?.bindings?.find((x) => x.side === 'B')
  const auth = d.authority
  const money = d.remedy
  const recoveries = (d.reference_log ?? []).filter((r) => r.recovered)
  const extentFixes = (d.extent_checks ?? []).filter((x) => !x.consistent)
  const corrections = d.corrections ?? []
  const flags = d.review_flags ?? []
  if (!b && !auth && !money && corrections.length === 0) return null
  const moneyLine = money
    ? (money.refund_due !== undefined
        ? `Refund due ${money.refund_due}` + (money.excess_deductions && money.excess_deductions !== '0.00' ? `; deductions exceed the deposit by ${money.excess_deductions} (not awarded)` : '')
        : money.amount_due !== undefined ? `Amount due ${money.amount_due}` : '')
    : ''
  return (
    <section aria-label="Deterministic identity, authority and money checks" className="my-2 border-t pt-2">
      <h6 className="font-semibold text-sm">Deterministic checks (identity · authority · references · money; no model call)</h6>
      <ul className="text-sm">
        {b && (
          <li>
            <span className="muted">Identity:</span>{' '}
            {bBinding?.display_name ? `${bBinding.display_name} — ` : ''}{b.bound_as.replaceAll('_', ' ')}
            {b.capacity_in_issue ? '; capacity is in issue and left for review' : '; counterparty identity treated as admitted for this proceeding'}
            {bBinding?.role ? ` (${bBinding.role})` : ''}.
          </li>
        )}
        {auth && auth.row_id !== 'AUTH-00' && (
          <li>
            <span className="muted">Authority:</span> {auth.row_id} — {auth.outcome.replaceAll('_', ' ')}
            {auth.binds_principal === true ? '; the act binds the principal' : ''}
            {auth.binds_principal === false ? '; the act does not bind the principal' : ''}
            {auth.payment_to_agent_binds === false ? '; a payment to that representative does not discharge the payer as against the principal' : ''}.
          </li>
        )}
        {moneyLine && <li><span className="muted">Money (exact arithmetic):</span> {moneyLine}.</li>}
        {extentFixes.map((x) => (
          <li key={x.condition_id}>
            <span className="muted">Extent corrected:</span> {x.condition_id} read as “{x.model_extent}” but the figures give “{x.arithmetic_extent}” ({x.note}).
          </li>
        ))}
        {recoveries.map((r, i) => (
          <li key={`ref-${i}`}><span className="muted">Reference recovered:</span> {r.condition ?? 'a passage'} was located in {r.matched_doc ?? 'another document'} from its unique verified match and logged.</li>
        ))}
        {corrections.slice(0, 8).map((c, i) => (
          <li key={`c-${i}`}><span className="muted">Correction {c.condition} · {c.field}:</span> {c.reason}.</li>
        ))}
        {flags.slice(0, 4).map((f, i) => <li key={`f-${i}`} className="text-burgundy">Review flag: {f}</li>)}
      </ul>
      {money?.formula && money.formula.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer muted">Calculation formula</summary>
          <ul>{money.formula.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </details>
      )}
      <p className="muted">These checks apply fixed rules and arithmetic to the record; they are provisional aids and not a legal finding. A trading name does not by itself prove its owner, and disputed authority goes to a person.</p>
    </section>
  )
}

// Symbolic mode (experimental): the rule's conditions, who bears each, what the record shows, and where the two readings differed.
function RuleEvaluation({ s }: { s: Symbolic }) {
  const group = (id: string) => (id.startsWith('P') ? 'Who is bound' : id.startsWith('E') ? 'Claimant must show' : id.startsWith('N') ? 'Respondent may show on who is bound' : 'Respondent may show')
  return (
    <section aria-label="Rule evaluation" className="my-2">
      <h5 className="font-semibold">Rule evaluation: {s.rule} version {s.rule_version}</h5>
      <p className="error">Provisional rule template, {s.legal_review_status}. Experimental; not a legal finding.</p>
      <div className="overflow-x-auto">
      <table className="text-sm w-full">
        <thead><tr><th scope="col" className="text-left">Condition</th><th scope="col" className="text-left">Burden</th><th scope="col" className="text-left">Status</th><th scope="col" className="text-left">Passage relied on</th></tr></thead>
        <tbody>
          {Object.entries(s.conditions).map(([id, c]) => (
            <tr key={id} className="align-top">
              <td><span className="muted">{group(id)} {id}.</span> {s.condition_text[id]}</td>
              <td>{s.burden[id] === 'claimant' ? 'Party A' : 'Party B'}</td>
              <td>{words(c.status)}{c.status === 'established' && c.extent === 'part' ? ' (in part)' : ''}{c.contradicted ? ' (shown to be false)' : ''}{c.review && !c.review.agreed ? '; readings differed' : ''}</td>
              <td>{c.passage ? `${c.source}: “${c.passage}”` : c.note || 'none'}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <p className="text-sm">What the conditions give by rule: {words(s.evaluation.state)} ({s.evaluation.basis}).</p>
      {s.unsettled.length > 0 && <p className="font-semibold text-burgundy">For human review: conditions {s.unsettled.join(', ')} could not be settled.</p>}
      {s.deterministic && <DeterministicChecks d={s.deterministic} />}
      {s.advocacy && (
        <div role="group" aria-label="Adversarial review">
          <p className="text-sm font-semibold">Adversarial review ({s.advocacy.mode === 'adaptive' ? 'adaptive: opened only where a rule finds a reason' : 'both advocates on the whole table'}; experimental)</p>
          {s.advocacy.triggers.length === 0
            ? <p className="text-sm">No reason to open argument was found, so the advocates were not called.</p>
            : (
              <>
                <ul className="text-sm">
                  {s.advocacy.triggers.map((t) => <li key={t.trigger}>Opened on {t.conditions.join(', ')}: {t.why}.</li>)}
                </ul>
                {s.advocacy.challenges.length === 0 && <p className="text-sm">Neither advocate raised a challenge.</p>}
                <ul className="text-sm">
                  {s.advocacy.challenges.map((x, i) => (
                    <li key={i}>Advocate {x.by} on {x.id}: {x.should_be ? `should be ${words(x.should_be)}` : 'disclosed against its own client'}. {words(x.standing)}{x.outcome ? `; after the fresh reading: ${x.outcome}` : ''}.</li>
                  ))}
                </ul>
                <p className="text-sm">By rule before argument: {words(s.advocacy.state_before_argument)}; after: {words(s.advocacy.state_after_argument)}.</p>
              </>
            )}
          <p className="muted">A challenge is argument, not evidence: it can only send a condition to a fresh reading of the record. Conditions that three readings could not settle go to a person whatever is argued.</p>
        </div>
      )}
      {(s.candidate_authorities?.length ?? 0) > 0 && (
        <div aria-label="Candidate authorities">
          <p className="text-sm font-semibold">Candidate authorities (name a section this template cites; not reviewed, not applied)</p>
          <ul className="text-sm">
            {s.candidate_authorities!.map((a) => <li key={a.key}>{a.title} ({a.citation ?? a.key}), {a.court}, {a.decided}; names {a.names_provision}; {words(a.subsequent_treatment)}</li>)}
          </ul>
        </div>
      )}
      <p className="muted">Remedy, if the claim is made out: {s.remedy.eligibility}. {s.procedural.join(' ')}</p>
    </section>
  )
}
