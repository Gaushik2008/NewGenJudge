import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { api } from '../api'
import { CaseCite, Passage, ProvisionText, StatuteCite } from '../inspector'
import { Empty, Facts, Field, Form, Load, Notice, Table, Tabs, useGet, useParamLink, useTab, words } from '../ui'

const TABS = ['Acts', 'Search', 'Judgments', 'Timeline', 'Check citations']
interface Act { key: string; title: string; act_year: number; act_number: string; commencement_date: string | null; repealed: boolean; source_url: string; provisions: number; verified_on: string; pack_sha256: string }
interface Judgment { key: string; title: string; citation: string; neutral_citation: string; decision_date: string; bench: string[]; bench_strength: number | null; seed_topic?: string; pages?: number }
interface Detail extends Judgment {
  court: string; petitioner: string; respondent: string; disposal_nature: string; verification_status: string; source: string; scr_pages: number[]
  authority: { status: string; basis: string; flags: string[] }; treatment_mentions: { scr_page: number; term: string; snippet: string }[]; treatment_note: string
  cites: { citation: string; in_corpus: string | null; at_scr_page: number }[]; cited_by: { key: string; title: string; at_scr_page: number }[]; not_extracted: string
}

export function Library() {
  const [tab, setTab] = useTab(TABS)
  return (
    <div className="max-w-5xl">
      <h1>Legal Library</h1>
      <Tabs tabs={TABS} value={tab} onChange={setTab} />
      <div role="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === 'Acts' && <Acts />}
        {tab === 'Search' && <Search />}
        {tab === 'Judgments' && <Judgments />}
        {tab === 'Timeline' && <Timeline />}
        {tab === 'Check citations' && <CheckCitations />}
      </div>
    </div>
  )
}

function Acts() {
  const [params] = useSearchParams()
  const to = useParamLink()
  const act = params.get('act')
  const prov = params.get('prov')
  const acts = useGet<Act[]>('/legal/acts')
  const provisions = useGet<{ number: string; title: string }[]>(`/legal/acts/${act}/provisions`, !!act)
  const chosen = acts.data?.find((a) => a.key === act)
  if (!act)
    return (
      <Load q={acts}>{(rows) => (
        <Table head={['Act', 'Commenced', 'Status', 'Provisions', 'Verified on']} num={[3]} empty="Acts appear here once the legal corpus is loaded on the server."
          rows={rows.map((a) => ({ key: a.key, cells: [<Link to={to({ act: a.key })}>{a.title}</Link>, a.commencement_date ?? 'unverified', a.repealed ? 'marked repealed' : 'not marked repealed', a.provisions, a.verified_on] }))} />
      )}</Load>
    )
  return (
    <>
      <p className="mb-2"><Link to={to({ act: null, prov: null })}>All Acts</Link>{prov && <> . <Link to={to({ prov: null })}>All provisions of this Act</Link></>}</p>
      {chosen && (
        <>
          <h2 className="mt-0">{chosen.title}</h2>
          <Facts items={[['Source', <a href={chosen.source_url} target="_blank" rel="noreferrer">{chosen.source_url}</a>], ['Pack SHA-256', <code className="text-xs">{chosen.pack_sha256}</code>]]} />
        </>
      )}
      {prov ? <ProvisionText key={act + prov} act={act} number={prov} /> : (
        <Load q={provisions}>{(rows) => (
          <Table head={['Section', 'Title']} empty="This Act has no provisions in the corpus."
            rows={rows.map((p) => ({ key: p.number, cells: [<Link to={to({ prov: p.number })}>{p.number}</Link>, p.title] }))} />
        )}</Load>
      )}
    </>
  )
}

interface Hit { act_key: string; act_title: string; number: string; title: string; text: string }
interface CaseHit extends Judgment { scr_page: number; excerpt: string }
function Search() {
  const [statutes, setStatutes] = useState<Hit[] | null>(null)
  const [cases, setCases] = useState<CaseHit[] | null>(null)
  return (
    <>
      <h2 className="mt-0">Statutes</h2>
      <Form submit="Search statutes" reset={false} onSubmit={async (d) => setStatutes(await api(`/legal/search?${new URLSearchParams({ q: d.get('q') as string })}`))}>
        <Field label="Words to find"><input name="q" required minLength={2} maxLength={500} /></Field>
      </Form>
      {statutes && (!statutes.length ? <Empty>No provision matched. Try other words.</Empty> : (
        <ul className="ruled mt-2">
          {statutes.map((h) => <li key={h.act_key + h.number}><StatuteCite s={h} /> {h.act_title}: {h.title}<p className="muted line-clamp-2">{h.text}</p></li>)}
        </ul>
      ))}
      <h2>Judgments</h2>
      <Form submit="Search judgments" reset={false} onSubmit={async (d) => {
        const q = new URLSearchParams({ q: d.get('q') as string })
        if (d.get('before')) q.set('decided_before', d.get('before') as string)
        setCases(await api(`/legal/judgments/search?${q}`))
      }}>
        <Field label="Words to find"><input name="q" required minLength={2} maxLength={500} /></Field>
        <Field label="Decided before (optional)"><input name="before" type="date" /></Field>
      </Form>
      {cases && (!cases.length ? <Empty>No judgment matched. Try other words or a later date.</Empty> : (
        <ul className="ruled mt-2">
          {cases.map((h) => <li key={h.key + h.scr_page}><CaseCite j={h} /> {h.title}, {h.citation}, decided {h.decision_date}<p className="muted line-clamp-3">{h.excerpt}</p></li>)}
        </ul>
      ))}
    </>
  )
}

function Judgments() {
  const [params] = useSearchParams()
  const to = useParamLink()
  const key = params.get('j')
  const list = useGet<Judgment[]>('/legal/judgments')
  if (key) return <><p className="mb-2"><Link to={to({ j: null, page: null })}>All judgments</Link></p><JudgmentDetail key={key} k={key} /></>
  return (
    <Load q={list}>{(rows) => (
      <Table head={['Title', 'Citation', 'Decided', 'Topic', 'Pages']} num={[4]} empty="Judgments appear here once the legal corpus is loaded on the server."
        rows={rows.map((j) => ({ key: j.key, cells: [<Link to={to({ j: j.key })}>{j.title}</Link>, j.citation, j.decision_date, j.seed_topic, j.pages] }))} />
    )}</Load>
  )
}

function JudgmentDetail({ k }: { k: string }) {
  const [params] = useSearchParams()
  const to = useParamLink()
  const navigate = useNavigate()
  const q = useGet<Detail>(`/legal/judgments/${k}`)
  const page = Number(params.get('page')) || q.data?.scr_pages[0]
  const text = useGet<{ text: string }>(`/legal/judgments/${k}/pages/${page}`, !!page)
  return (
    <Load q={q}>{(j) => (
      <>
        <h2 className="mt-0">{j.title}</h2>
        <Facts items={[
          ['Citation', `${j.citation} (${j.neutral_citation})`], ['Court', j.court], ['Decided', j.decision_date],
          ['Bench', `${j.bench.join(', ') || 'names not read from the report'}; strength ${j.bench_strength ?? 'unknown'}`],
          ['Parties', `${j.petitioner} v. ${j.respondent}`], ['Disposal', j.disposal_nature], ['Source', `${j.source} (${words(j.verification_status)})`],
          ['Authority', j.authority.status], ['Basis', j.authority.basis], ['Flags', j.authority.flags.join(' ') || 'none'],
        ]} />
        <p className="muted mt-2">{j.not_extracted}</p>
        <h3>Treatment mentions</h3>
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
          <Field label="SCR page">
            <select value={page} onChange={(e) => navigate(to({ page: e.target.value }))}>
              {j.scr_pages.map((n) => <option key={n}>{n}</option>)}
            </select>
          </Field>
        </div>
        <Load q={text}>{(t) => <div className="mt-2 border-t border-rule pt-2"><Passage text={t.text} /></div>}</Load>
      </>
    )}</Load>
  )
}

interface TimelineData {
  acts: { act_key: string; title: string; status: string; reason: string; enactment_date: string; commencement_date: string | null }[]
  judgments_decided_by_then: Judgment[]; judgments_decided_later: number; limits: string
}
function Timeline() {
  const [params] = useSearchParams()
  const to = useParamLink()
  const [on, setOn] = useState(params.get('on') ?? new Date().toISOString().slice(0, 10))
  const q = useGet<TimelineData>(`/legal/timeline?on=${on}`, !!on)
  return (
    <>
      <div className="max-w-60"><Field label="The corpus as it stood on"><input type="date" value={on} onChange={(e) => setOn(e.target.value)} /></Field></div>
      {!on ? <Empty>Pick a date to see which Acts were in force and which judgments existed.</Empty> : (
        <Load q={q}>{(t) => (
          <>
            <p className="muted mt-2">{t.limits}</p>
            <h2>Acts</h2>
            <Table head={['Act', 'Status on that date', 'Why']} empty="No Acts in the corpus."
              rows={t.acts.map((a) => ({ key: a.act_key, cells: [<Link to={to({ tab: 'Acts', act: a.act_key })}>{a.title}</Link>, words(a.status), <p>{a.reason}</p>] }))} />
            <h2>Judgments decided by then</h2>
            <p className="muted">{t.judgments_decided_later} in the corpus were decided later.</p>
            <Table head={['Title', 'Citation', 'Decided']} empty="No judgment in the corpus had been decided by this date."
              rows={t.judgments_decided_by_then.map((j) => ({ key: j.key, cells: [<Link to={to({ tab: 'Judgments', j: j.key })}>{j.title}</Link>, j.citation, j.decision_date] }))} />
          </>
        )}</Load>
      )}
    </>
  )
}

interface Checked { kind: string; raw: string; act_key: string | null; number: string | null; status: string; source_url: string | null }
function CheckCitations() {
  const [rows, setRows] = useState<Checked[] | null>(null)
  return (
    <>
      <Form submit="Check citations" reset={false} onSubmit={async (d) => setRows(await api('/legal/citations/verify', 'POST', { text: d.get('text') }))}>
        <Field label="Paste text containing statute sections or case citations"><textarea name="text" required maxLength={200000} rows={8} /></Field>
      </Form>
      {rows && (
        <div className="mt-3">
          <Table head={['As written', 'Kind', 'Result', 'Source']} empty="No citation was recognised in that text."
            rows={rows.map((r, i) => ({ key: i, cells: [r.raw, r.kind,
              <span className={r.status === 'verified' ? '' : 'error'}>{words(r.status)}</span>,
              r.status === 'verified' && r.act_key && r.number ? <StatuteCite s={{ act_key: r.act_key, number: r.number }} />
                : r.source_url ? <a href={r.source_url} target="_blank" rel="noreferrer">source</a> : 'none'] }))} />
          <p className="muted mt-2">"Not in corpus" means it could not be checked here, not that it is false.</p>
        </div>
      )}
    </>
  )
}
