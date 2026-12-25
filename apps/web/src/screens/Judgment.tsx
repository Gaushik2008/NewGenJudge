import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { api } from '../api'
import { CaseCite, Passage, QuoteStatus, type QuoteResult } from '../inspector'
import type { JudgmentSummary } from '../types'
import { Empty, Facts, Field, Form, Load, Notice, Table, Tabs, provenance, useGet, useParamLink, words } from '../ui'

interface Detail extends JudgmentSummary {
  petitioner: string | null; respondent: string | null; disposal_nature: string; cnr: string | null; scr_pages: number[]; page_kind: string
  authority: { status: string; basis: string; flags: string[] }; treatment_mentions: { scr_page: number; term: string; snippet: string }[]; treatment_note: string
  cites: { citation: string; in_corpus: string | null; at_scr_page: number }[]; cited_by: { key: string; title: string; at_scr_page: number }[]; not_extracted: string
}

const VIEWS = ['Report', 'Paragraphs', 'What the Court held', 'Later treatment']

export function JudgmentDetail({ k }: { k: string }) {
  const [params] = useSearchParams()
  const to = useParamLink()
  const navigate = useNavigate()
  const q = useGet<Detail>(`/legal/judgments/${k}`)
  const asked = params.get('view')
  const view = asked && VIEWS.includes(asked) ? asked : VIEWS[0]
  return (
    <Load q={q}>{(j) => (
      <>
        <h2 className="mt-0">{j.title}</h2>
        <p className="muted mb-2">{j.citation ?? `No reporter citation; CNR ${j.cnr ?? 'not recorded'}`}. {j.court}, {j.decision_date}. {provenance(j.verification_status)}.</p>
        <Tabs tabs={VIEWS} value={view} onChange={(v) => navigate(to({ view: v }))} />
        <div role="tabpanel" aria-labelledby={`tab-${view}`}>
          {view === 'Report' && <Report k={k} j={j} />}
          {view === 'Paragraphs' && <Paragraphs k={k} />}
          {view === 'What the Court held' && <Held k={k} />}
          {view === 'Later treatment' && <Treatment k={k} />}
        </div>
      </>
    )}</Load>
  )
}

function Report({ k, j }: { k: string; j: Detail }) {
  const [params] = useSearchParams()
  const to = useParamLink()
  const navigate = useNavigate()
  const page = Number(params.get('page')) || j.scr_pages[0]
  const text = useGet<{ text: string }>(`/legal/judgments/${k}/pages/${page}`, !!page)
  return (
    <>
      <Facts items={[
        ['Citation', j.citation ? `${j.citation}${j.neutral_citation ? ` (${j.neutral_citation})` : ''}` : 'no reporter citation'], ['Court', j.court], ['Decided', j.decision_date],
        ['Bench', `${j.bench.join(', ') || 'names not read from the report'}; strength ${j.bench_strength ?? 'unknown'}`],
        ['Parties', j.petitioner && j.respondent ? `${j.petitioner} v. ${j.respondent}` : 'not recorded separately; see the title'], ['Disposal', j.disposal_nature], ['Source', provenance(j.verification_status)],
        ['Authority', words(j.authority.status)], ['Basis', j.authority.basis], ['Flags', j.authority.flags.join(' ') || 'none'],
      ]} />
      <p className="muted mt-2">{j.not_extracted}</p>
      <h3>Treatment words in this report</h3>
      <Notice>{j.treatment_note}</Notice>
      <Table head={['Page', 'Word', 'Passage']} empty="No treatment words were found in this report."
        rows={j.treatment_mentions.map((m, i) => ({ key: i, cells: [<Link to={to({ page: String(m.scr_page) })}>{m.scr_page}</Link>, m.term, m.snippet] }))} />
      <h3>Cites</h3>
      <Table head={['Citation', 'At page', 'In corpus']} empty="No citations to other reports were found."
        rows={j.cites.map((c, i) => ({ key: i, cells: [c.citation, c.at_scr_page, c.in_corpus ? <Link to={to({ j: c.in_corpus, page: null })}>{c.in_corpus}</Link> : 'no'] }))} />
      <h3>Cited by</h3>
      <Table head={['Judgment', 'At page']} empty="No judgment in the corpus cites this one."
        rows={j.cited_by.map((c, i) => ({ key: i, cells: [<Link to={to({ j: c.key, page: String(c.at_scr_page) })}>{c.title}</Link>, c.at_scr_page] }))} />
      <h3>Read the report</h3>
      <div className="max-w-40">
        <Field label={j.page_kind === 'scr' ? 'SCR page' : 'Page'}>
          <select value={page} onChange={(e) => navigate(to({ page: e.target.value }))}>
            {j.scr_pages.map((n) => <option key={n}>{n}</option>)}
          </select>
        </Field>
      </div>
      <Load q={text}>{(t) => <div className="mt-2 border-t border-rule pt-2"><Passage text={t.text} /></div>}</Load>
    </>
  )
}

function Paragraphs({ k }: { k: string }) {
  const to = useParamLink()
  const [result, setResult] = useState<QuoteResult | null>(null)
  const q = useGet<{ numbered: boolean; paragraphs: { number: string; page: number; text: string }[] }>(`/legal/judgments/${k}/paragraphs`)
  return (
    <>
      <Form submit="Check quotation" reset={false} onSubmit={async (d) => {
        setResult(null)
        setResult(await api(`/legal/judgments/${k}/quote`, 'POST', { quote: d.get('quote') }))
      }}>
        <Field label="Check a quotation against this judgment (at least 12 characters)"><textarea name="quote" required minLength={12} maxLength={2000} /></Field>
      </Form>
      {result && <QuoteStatus r={result} />}
      <h3>Paragraphs</h3>
      <Load q={q}>{(d) => (!d.numbered ? <Empty>This judgment has no numbered paragraphs; it is cited by page.</Empty> : (
        <ul className="ruled">
          {d.paragraphs.map((p, i) => (
            <li key={i}>
              <p className="muted"><Link to={to({ cite: `c~${k}~${p.page}~${p.number}` })} replace>Paragraph {p.number}</Link>, p. {p.page}</p>
              <Passage text={p.text} />
            </li>
          ))}
        </ul>
      ))}</Load>
    </>
  )
}

interface Note { by: string; by_title: string; by_citation: string | null; decided: string; treatment: string; passage: string; review_status: string; treatment_id: number }
interface Holding { id: number; text: string; review_status: string; report_pages?: number[] }
interface Reasoning {
  summary: Holding | null; holdings: Holding[]; not_extracted: string
  treatment: { notes: Note[]; status: string; coverage: string }
}
const useReasoning = (k: string) => useGet<Reasoning>(`/legal/judgments/${k}/reasoning`)
const HEADNOTE = "Official reporter's headnote, not a lawyer-confirmed ratio"

function Held({ k }: { k: string }) {
  const q = useReasoning(k)
  const entry = (title: string, h: Holding) => (
    <li key={h.id}>
      <p className="font-semibold">{title}</p>
      <p className="muted">{HEADNOTE}. Review status: {words(h.review_status)}.{!!h.report_pages?.length && ` Report pages ${h.report_pages.join(', ')}.`}</p>
      <Passage text={h.text} />
    </li>
  )
  return (
    <Load q={q}>{(r) => (
      <>
        <p className="muted mb-2">{r.not_extracted}</p>
        {!r.summary && !r.holdings.length ? <Empty>No headnote was read for this judgment. Read the report itself.</Empty> : (
          <ul className="ruled">
            {r.summary && entry('Summary', r.summary)}
            {r.holdings.map((h, i) => entry(`Holding ${i + 1}`, h))}
          </ul>
        )}
      </>
    )}</Load>
  )
}

const STATUS: Record<string, string> = {
  treatment_unknown: 'Treatment unknown', treated_without_adverse_note: 'Treated without adverse note', adverse_treatment_recorded: 'Adverse treatment recorded',
}
function Treatment({ k }: { k: string }) {
  const q = useReasoning(k)
  return (
    <Load q={q}>{({ treatment: t }) => (
      <>
        <p className={t.status === 'adverse_treatment_recorded' ? 'font-semibold text-burgundy' : 'font-semibold'}>{STATUS[t.status] ?? words(t.status)}</p>
        <Notice><strong>{t.coverage}</strong></Notice>
        <ul className="ruled">
          {t.notes.map((n) => (
            <li key={n.treatment_id}>
              <p><strong>{words(n.treatment)}</strong> by <CaseCite j={{ key: n.by }} /></p>
              <p className="muted">Decided {n.decided}. Review status: {words(n.review_status)}.</p>
              <Passage text={n.passage} />
            </li>
          ))}
        </ul>
      </>
    )}</Load>
  )
}
