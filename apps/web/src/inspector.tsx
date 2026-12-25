import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from './api'
import type { CaseRef, Evidence, Refs, StatuteRef } from './types'
import { Empty, Facts, Load, useGet, useParamLink, when } from './ui'

// Citations live in the URL (?cite=s~act~number | c~key~page | e~case~id), so each one is a real link.
function Cite({ value, children }: { value: string; children: ReactNode }) {
  const to = useParamLink()
  return <Link to={to({ cite: value })} replace>{children}</Link>
}
// Arguments carry only keys; the corpus lists give the human titles (cached, they do not change while open).
function useTitles(path: '/legal/acts' | '/legal/judgments') {
  return useQuery({
    queryKey: [path], queryFn: () => api<{ key: string; title: string; citation?: string }[]>(path), staleTime: Infinity,
  }).data
}
// The Constitution has Articles, not sections.
const unit = (actKey: string) => (actKey === 'constitution-of-india' ? 'Art.' : 's.')
export function StatuteCite({ s }: { s: StatuteRef }) {
  const act = useTitles('/legal/acts')?.find((a) => a.key === s.act_key)
  return <Cite value={`s~${s.act_key}~${s.number}`}>{act?.title ?? s.act_key}, {unit(s.act_key)} {s.number}</Cite>
}
export function CaseCite({ j }: { j: CaseRef }) {
  const found = useTitles('/legal/judgments')?.find((x) => x.key === j.key)
  return (
    <Cite value={`c~${j.key}~${j.scr_page ?? ''}`}>{found ? `${found.title}, ${found.citation}` : j.key}{j.scr_page ? `, SCR p.${j.scr_page}` : ''}</Cite>
  )
}
export const EvidenceCite = ({ caseId, id }: { caseId: string; id: number }) => <Cite value={`e~${caseId}~${id}`}>#{id}</Cite>

export function Cites({ refs, caseId }: { refs: Refs; caseId: string }) {
  const all = [
    ...(refs.evidence_ids ?? []).map((id) => <EvidenceCite key={`e${id}`} caseId={caseId} id={id} />),
    ...(refs.opposing_evidence_ids ?? []).map((id) => <span key={`o${id}`}>against <EvidenceCite caseId={caseId} id={id} /></span>),
    ...(refs.statutes ?? []).map((s) => <StatuteCite key={`s${s.act_key}${s.number}`} s={s} />),
    ...(refs.judgments ?? []).map((j) => <CaseCite key={`c${j.key}${j.scr_page}`} j={j} />),
  ]
  if (!all.length) return null
  return <p className="flex flex-wrap gap-x-3 text-sm"><span className="muted">Cites</span>{all}</p>
}

const Source = ({ url }: { url: string | null | undefined }) =>
  url && /^https?:\/\//.test(url) ? <a href={url} target="_blank" rel="noreferrer">{url}</a> : <>{url ?? 'not recorded'}</>
export const Passage = ({ text }: { text: string }) => <div className="max-w-[72ch] whitespace-pre-wrap font-serif">{text}</div>

export function ProvisionText({ act, number }: { act: string; number: string }) {
  const q = useGet<{ act_title: string; number: string; title: string; text: string; source_url: string; sha256: string; verified_on: string }>(
    `/legal/acts/${encodeURIComponent(act)}/provisions/${encodeURIComponent(number)}`)
  return (
    <Load q={q}>{(p) => (
      <>
        <h3>{p.act_title}, {unit(act)} {p.number}: {p.title}</h3>
        <Passage text={p.text} />
        <div className="mt-3">
          <Facts items={[['Source', <Source url={p.source_url} />], ['Verified on', p.verified_on], ['SHA-256', <code className="text-xs">{p.sha256}</code>]]} />
        </div>
      </>
    )}</Load>
  )
}

function CaseText({ k, page }: { k: string; page: string }) {
  const j = useGet<{ title: string; citation: string; decision_date: string; source: string; source_detail: { mirror_url?: string }; scr_pages: number[] }>(
    `/legal/judgments/${encodeURIComponent(k)}`)
  const pg = useGet<{ text: string }>(`/legal/judgments/${encodeURIComponent(k)}/pages/${page}`, !!page)
  return (
    <Load q={j}>{(d) => (
      <>
        <h3>{d.title}</h3>
        <Facts items={[['Citation', d.citation], ['Decided', d.decision_date], ['Source', d.source],
          ['Source file', <Source url={d.source_detail.mirror_url} />], ['Verified on', 'Date not recorded for judgments'],
          ['Full record', <Link to={`/library?tab=Judgments&j=${k}`}>Open in the Legal Library</Link>]]} />
        {page ? <><h3>SCR page {page}</h3><Load q={pg}>{(p) => <Passage text={p.text} />}</Load></>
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
  const [type, a, b = ''] = cite.split('~')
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
          {type === 's' ? <ProvisionText act={a} number={b} /> : type === 'c' ? <CaseText k={a} page={b} /> : <EvidenceText caseId={a} id={b} />}
        </div>
      )}
    </aside>
  )
}
