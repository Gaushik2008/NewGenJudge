import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from './api'
import type { CaseRef, Evidence, JudgmentSummary, Refs, StatuteRef } from './types'
import { Empty, ErrorText, Facts, Field, Form, Load, Notice, Table, provenance, useGet, useParamLink, when, words } from './ui'

// Citations live in the URL (?cite=s~act~number | c~key~page~paragraph~quote | e~case~id), so each one is a real link.
function Cite({ value, children }: { value: string; children: ReactNode }) {
  const to = useParamLink()
  return <Link to={to({ cite: value })} replace>{children}</Link>
}
// Arguments carry only keys; the corpus lists give the human titles (cached, they do not change while open).
function useTitles<T>(path: '/legal/acts' | '/legal/judgments') {
  return useQuery({ queryKey: [path], queryFn: () => api<T[]>(path), staleTime: Infinity }).data
}
// The Constitution has Articles, not sections.
const unit = (actKey: string) => (actKey === 'constitution-of-india' ? 'Art.' : 's.')
export function StatuteCite({ s }: { s: StatuteRef }) {
  const act = useTitles<{ key: string; title: string }>('/legal/acts')?.find((a) => a.key === s.act_key)
  return <Cite value={`s~${s.act_key}~${s.number}`}>{act?.title ?? s.act_key}, {unit(s.act_key)} {s.number}</Cite>
}
/** High Court copies have no reporter citation, so the court and date identify them. */
export const citationOf = (j: { citation: string | null; court: string; decision_date: string }) => j.citation ?? `${j.court}, ${j.decision_date}`
export function CaseCite({ j }: { j: CaseRef }) {
  const found = useTitles<JudgmentSummary>('/legal/judgments')?.find((x) => x.key === j.key)
  const at = j.paragraph ? `, para ${j.paragraph}` : j.scr_page ? `, p. ${j.scr_page}` : ''
  const link = (
    <Cite value={`c~${j.key}~${j.scr_page ?? ''}~${j.paragraph ?? ''}~${j.quote ?? ''}`}>
      {found ? `${found.title}, ${citationOf(found)}` : j.key}{at}
    </Cite>
  )
  return j.proposition ? <span>{link} <span className="muted">cited for: {j.proposition}</span></span> : link
}
export const EvidenceCite = ({ caseId, id }: { caseId: string; id: number }) => <Cite value={`e~${caseId}~${id}`}>#{id}</Cite>

export function Cites({ refs, caseId }: { refs: Refs; caseId: string }) {
  const all = [
    ...(refs.evidence_ids ?? []).map((id) => <EvidenceCite key={`e${id}`} caseId={caseId} id={id} />),
    ...(refs.opposing_evidence_ids ?? []).map((id) => <span key={`o${id}`}>against <EvidenceCite caseId={caseId} id={id} /></span>),
    ...(refs.statutes ?? []).map((s) => <StatuteCite key={`s${s.act_key}${s.number}`} s={s} />),
    ...(refs.judgments ?? []).map((j) => <CaseCite key={`c${j.key}${j.scr_page}${j.paragraph}${j.quote}`} j={j} />),
  ]
  if (!all.length) return null
  return <p className="flex flex-wrap gap-x-3 text-sm"><span className="muted">Cites</span>{all}</p>
}

const Source = ({ url }: { url: string | null | undefined }) =>
  url && /^https?:\/\//.test(url) ? <a href={url} target="_blank" rel="noreferrer">{url}</a> : <>{url ?? 'not recorded'}</>
export const Passage = ({ text }: { text: string }) => <div className="max-w-[72ch] whitespace-pre-wrap font-serif">{text}</div>

interface Amendment { action: string; by: string; effective_date: string | null }
interface Provision {
  act_title: string; number: string; title: string; text: string; source_url: string; sha256: string; verified_on: string
  territory: string | null; footnotes: string; amendments: Amendment[]
}
export function ProvisionText({ act, number }: { act: string; number: string }) {
  const path = `/legal/acts/${encodeURIComponent(act)}/provisions/${encodeURIComponent(number)}`
  const q = useGet<Provision>(path)
  return (
    <Load q={q}>{(p) => (
      <>
        <h3>{p.act_title}, {unit(act)} {p.number}: {p.title}</h3>
        <Passage text={p.text} />
        {p.footnotes && <><h3>Footnotes at source</h3><p className="whitespace-pre-wrap text-sm">{p.footnotes}</p></>}
        <h3>Amendments read from the footnotes</h3>
        <Table head={['Action', 'By', 'Effective']} empty="No amendment is recorded for this provision. Footnotes can be incomplete."
          rows={p.amendments.map((a, i) => ({ key: i, cells: [a.action, a.by, a.effective_date ?? 'date not stated'] }))} />
        <AsOf path={path} />
        <div className="mt-3">
          <Facts items={[['Territory', p.territory ?? 'not stated'], ['Source', <Source url={p.source_url} />], ['Retrieved on', p.verified_on], ['SHA-256', <code className="text-xs">{p.sha256}</code>]]} />
        </div>
      </>
    )}</Load>
  )
}

interface TextOn { status: string; explanation: string }
interface ActOn { on: string; status: string; reason: string }
interface AsOfResult { act_on_dispute_date: ActOn; text_on_dispute_date: TextOn; act_on_proceeding_date?: ActOn; text_on_proceeding_date?: TextOn; note: string }
const TEXT_ON: Record<string, string> = {
  text_applicable: 'The text shown applied on that date.',
  later_amended_text_only: 'Warning: the text shown was amended after that date.',
  amendment_dates_unknown: 'Cannot be decided: an amendment has no effective date.',
  no_amendments_recorded: 'No amendment is recorded, so the text is taken as unchanged.',
}
function AsOf({ path }: { path: string }) {
  const [r, setR] = useState<AsOfResult | null>(null)
  const block = (label: string, act: ActOn, text: TextOn) => {
    const body = <><p><strong>{TEXT_ON[text.status] ?? words(text.status)}</strong></p><p>{text.explanation}</p></>
    return (
      <div className="mt-2">
        <p className="muted">{label}, {act.on}. Act on that date: {words(act.status)}. {act.reason}</p>
        {text.status === 'later_amended_text_only' ? <Notice>{body}</Notice> : body}
      </div>
    )
  }
  return (
    <section aria-label="As of a date">
      <h3>As of a date</h3>
      <Form submit="Check the date" reset={false} className="max-w-60" onSubmit={async (d) => {
        const q = new URLSearchParams({ dispute_date: d.get('dispute_date') as string })
        if (d.get('proceeding_date')) q.set('proceeding_date', d.get('proceeding_date') as string)
        setR(null)
        setR(await api(`${path}/as-of?${q}`))
      }}>
        <Field label="Dispute date"><input type="date" name="dispute_date" required /></Field>
        <Field label="Proceeding date (optional)"><input type="date" name="proceeding_date" /></Field>
      </Form>
      {r && (
        <div role="status">
          {block('Dispute date', r.act_on_dispute_date, r.text_on_dispute_date)}
          {r.act_on_proceeding_date && r.text_on_proceeding_date && block('Proceeding date', r.act_on_proceeding_date, r.text_on_proceeding_date)}
          <p className="muted mt-2">{r.note}</p>
        </div>
      )}
    </section>
  )
}

export interface QuoteResult { found: boolean; page?: number | null; paragraph?: string | null; match?: 'exact' | 'near'; similarity?: number }
export function quoteWords(r: QuoteResult) {
  if (!r.found) return 'Quotation NOT found in this judgment'
  const where = [r.paragraph && `para ${r.paragraph}`, r.page && `p. ${r.page}`].filter(Boolean).join(', ')
  return `Quotation found (${r.match === 'exact' ? 'exact' : `near match, ${Math.round((r.similarity ?? 0) * 100)}%`}) at ${where}`
}
export const QuoteStatus = ({ r }: { r: QuoteResult }) => <p role="status" className={r.found ? 'font-semibold' : 'error font-semibold'}>{quoteWords(r)}</p>

function CitedQuote({ k, quote }: { k: string; quote: string }) {
  const q = useQuery({ queryKey: ['quote', k, quote], queryFn: () => api<QuoteResult>(`/legal/judgments/${k}/quote`, 'POST', { quote }) })
  return (
    <>
      <h3>Quotation as cited</h3>
      <blockquote className="max-w-[72ch] font-serif">“{quote}”</blockquote>
      <ErrorText error={q.error} />
      {q.data && <QuoteStatus r={q.data} />}
    </>
  )
}

function CaseText({ k, page, paragraph, quote }: { k: string; page: string; paragraph: string; quote: string }) {
  const key = encodeURIComponent(k)
  const j = useGet<JudgmentSummary & { source_detail: { mirror_url?: string }; cnr: string | null; page_kind: string }>(`/legal/judgments/${key}`)
  const para = useGet<{ text: string; page: number }>(`/legal/judgments/${key}/paragraphs/${encodeURIComponent(paragraph)}`, !!paragraph)
  const pg = useGet<{ text: string }>(`/legal/judgments/${key}/pages/${page}`, !paragraph && !!page)
  return (
    <Load q={j}>{(d) => (
      <>
        <h3>{d.title}</h3>
        <Facts items={[['Citation', d.citation ?? `No reporter citation; CNR ${d.cnr ?? 'not recorded'}`], ['Court', d.court], ['Decided', d.decision_date],
          ['Source', provenance(d.verification_status)], ['Source file', <Source url={d.source_detail.mirror_url} />],
          ['Full record', <Link to={`/library?tab=Judgments&j=${k}`}>Open in the Legal Library</Link>]]} />
        {quote && <CitedQuote k={key} quote={quote} />}
        {paragraph ? <Load q={para}>{(p) => <><h3>Paragraph {paragraph}, p. {p.page}</h3><Passage text={p.text} /></>}</Load>
          : page ? <><h3>{d.page_kind === 'scr' ? 'SCR page' : 'Page'} {page}</h3><Load q={pg}>{(p) => <Passage text={p.text} />}</Load></>
            : <Empty>No page was cited. Open the record in the Legal Library to read the report.</Empty>}
      </>
    )}</Load>
  )
}

function EvidenceText({ caseId, id }: { caseId: string; id: string }) {
  const q = useGet<Evidence>(`/cases/${caseId}/evidence/${id}`)
  return (
    <Load q={q}>{(e) => (
      <>
        <h3>#{e.id} {e.title}</h3>
        <Facts items={[['From', `Party ${e.side}`], ['Kind', e.kind], ['Uploaded', when(e.created_at)],
          ['SHA-256', <code className="text-xs">{e.sha256}</code>],
          ['Full record', <Link to={`/cases/${caseId}?tab=Evidence&ev=${e.id}`}>Open the evidence detail</Link>]]} />
        <p className="muted my-2">{e.integrity_note}</p>
        {e.text ? <Passage text={e.text} /> : <Empty>No text could be extracted from this file.</Empty>}
      </>
    )}</Load>
  )
}

export function Inspector() {
  const [params] = useSearchParams()
  const to = useParamLink()
  const cite = params.get('cite')
  const [open, setOpen] = useState(true)
  const ref = useRef<HTMLElement>(null)
  useEffect(() => { if (cite) { setOpen(true); ref.current?.focus() } }, [cite])
  if (!cite) return null
  const [type, a, b = '', paragraph = '', ...quote] = cite.split('~')
  return (
    <aside ref={ref} tabIndex={-1} aria-label="Citation inspector"
      className={`fixed inset-y-0 right-0 z-10 flex flex-col border-l border-rule bg-paper shadow-inspector min-[1500px]:static ${open ? 'w-full sm:w-96 min-[1500px]:shrink-0' : 'bottom-auto w-auto'}`}>
      <div className="flex items-center justify-between gap-2 border-b border-rule bg-panel px-3 py-1">
        {open && <span className="font-semibold">Source</span>}
        <span className="flex gap-1">
          <button type="button" className="btn" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'Collapse' : 'Show source'}</button>
          <Link className="btn" to={to({ cite: null })} replace>Close</Link>
        </span>
      </div>
      {open && (
        <div className="min-h-0 flex-1 overflow-y-auto p-3" key={cite}>
          {type === 's' ? <ProvisionText act={a} number={b} /> : type === 'c' ? <CaseText k={a} page={b} paragraph={paragraph} quote={quote.join('~')} /> : <EvidenceText caseId={a} id={b} />}
        </div>
      )}
    </aside>
  )
}
