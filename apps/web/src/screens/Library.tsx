import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../api'
import { CaseCite, ProvisionText, StatuteCite, citationOf } from '../inspector'
import type { Constitutional, JudgmentSummary } from '../types'
import { JudgmentDetail } from './Judgment'
import { Empty, Facts, Field, Form, Load, RELEVANCE, Table, Tabs, useGet, useParamLink, useTab, words } from '../ui'

const TABS = ['Acts', 'Search', 'Judgments', 'Timeline', 'Constitution', 'Check citations']
interface Act { key: string; territory: string | null; title: string; act_year: number; act_number: string; commencement_date: string | null; repealed: boolean; source_url: string; provisions: number; verified_on: string; pack_sha256: string }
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
        {tab === 'Constitution' && <Constitution />}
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
        <Table head={['Act', 'Territory', 'Commenced', 'Status', 'Provisions', 'Retrieved']} num={[4]} empty="Acts appear here once the legal corpus is loaded on the server."
          rows={rows.map((a) => ({ key: a.key, cells: [<Link to={to({ act: a.key })}>{a.title}</Link>, a.territory ?? 'not stated', a.commencement_date ?? 'unverified', a.repealed ? 'marked repealed' : 'not marked repealed', a.provisions, <span className="whitespace-nowrap">{a.verified_on}</span>] }))} />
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
interface CaseHit extends JudgmentSummary { scr_page: number; excerpt: string }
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
          {cases.map((h) => <li key={h.key + h.scr_page}><CaseCite j={h} /> {h.title}, {citationOf(h)}, decided {h.decision_date}<p className="muted line-clamp-3">{h.excerpt}</p></li>)}
        </ul>
      ))}
    </>
  )
}

function Judgments() {
  const [params] = useSearchParams()
  const to = useParamLink()
  const key = params.get('j')
  const [find, setFind] = useState('')
  const list = useGet<JudgmentSummary[]>('/legal/judgments')
  if (key) return <><p className="mb-2"><Link to={to({ j: null, page: null, view: null, cite: null })}>All judgments</Link></p><JudgmentDetail key={key} k={key} /></>
  return (
    <Load q={list}>{(all) => {
      const rows = all.filter((j) => `${j.title} ${j.citation ?? ''} ${j.court} ${j.key}`.toLowerCase().includes(find.trim().toLowerCase()))
      return (
        <>
          <div className="mb-2 max-w-xs"><Field label="Filter by title, citation or court"><input value={find} onChange={(e) => setFind(e.target.value)} /></Field></div>
          <p className="muted mb-1">{rows.length} of {all.length} judgments</p>
          <Table head={['Title', 'Citation', 'Court', 'Decided', 'Pages']} num={[4]}
            empty={all.length ? 'No judgment matches that filter.' : 'Judgments appear here once the legal corpus is loaded on the server.'}
            rows={rows.map((j) => ({ key: j.key, cells: [<Link to={to({ j: j.key })}>{j.title}</Link>, j.citation ?? 'no reporter citation', j.court,
              <span className="whitespace-nowrap">{j.decision_date}</span>, j.pages] }))} />
        </>
      )
    }}</Load>
  )
}

const RELEVANCE_HEAD = ['Article', 'Relevance', 'Why']
function Constitution() {
  const [r, setR] = useState<Constitutional | null>(null)
  return (
    <>
      <p className="mb-2">Which Articles of the Constitution bear on a dispute, by fixed rules. This is triage, not a view on the dispute.</p>
      <Form submit="Check applicability" reset={false} onSubmit={async (d) => setR(await api('/legal/constitutional-applicability', 'POST', { description: d.get('description') }))}>
        <Field label="Describe the dispute (at least 20 characters)"><textarea name="description" required minLength={20} maxLength={20000} rows={5} /></Field>
      </Form>
      {r && (
        <div className="mt-3">
          <p className="mb-2">Nature of the dispute: {words(r.nature)}.</p>
          <Table head={RELEVANCE_HEAD} empty="No Article was assessed."
            rows={r.articles.map((a) => ({ key: a.article, cells: [
              <span className="whitespace-nowrap">Article {a.article}</span>, RELEVANCE[a.relevance] ?? words(a.relevance),
              <p>{a.why}{a.requires_review && ' Needs a lawyer’s review.'}</p>] }))} />
          <p className="muted mt-2">{r.note}</p>
        </div>
      )}
    </>
  )
}

interface TimelineData {
  acts: { act_key: string; title: string; status: string; reason: string; enactment_date: string; commencement_date: string | null }[]
  judgments_decided_by_then: JudgmentSummary[]; judgments_decided_later: number; limits: string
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
              rows={t.judgments_decided_by_then.map((j) => ({ key: j.key, cells: [<Link to={to({ tab: 'Judgments', j: j.key })}>{j.title}</Link>, citationOf(j), j.decision_date] }))} />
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
              <span className={r.status === 'verified' ? '' : 'error'}>{r.status === 'verified' ? 'found in the corpus' : words(r.status)}</span>,
              r.status === 'verified' && r.act_key && r.number ? <StatuteCite s={{ act_key: r.act_key, number: r.number }} />
                : r.source_url ? <a href={r.source_url} target="_blank" rel="noreferrer">source</a> : 'none'] }))} />
          <p className="muted mt-2">"Not in corpus" means it could not be checked here, not that it is false.</p>
        </div>
      )}
    </>
  )
}
