import { useMutation, useQueries, useQuery, useQueryClient, type UseQueryResult } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api, download } from './api'
import type { Case, Side, Summary } from './types'

export const words = (s: string | null | undefined) => (s ?? '').replaceAll('_', ' ')
export const sideOf = (role: string): Side | null => (role.endsWith('_a') ? 'A' : role.endsWith('_b') ? 'B' : null)
export const isParty = (role: string) => role.startsWith('party_')
export const money = (v: number | string | null) => (v === null ? 'not stated' : `Rs ${Number(v).toLocaleString('en-IN')}`)
/** API timestamps are UTC without a zone suffix. */
export const instant = (s: string) => new Date(/Z|[+-]\d\d:\d\d$/.test(s) ? s : `${s}Z`)
export const when = (s: string) => instant(s).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
export const isLive = (status?: string) => status === 'queued' || status === 'running' || status === 'cancel_requested'
export const STATE_TEXT: Record<string, string> = {
  a_better_supported: "Party A's position is better supported", b_better_supported: "Party B's position is better supported",
  both_partially_supported: 'Both positions are partly supported', insufficient_evidence: 'No view taken: insufficient evidence',
  legal_uncertainty: 'No view taken: material legal uncertainty', jurisdictional_uncertainty: 'No view taken: jurisdictional uncertainty',
  settlement_may_be_appropriate: 'Voluntary settlement may be appropriate', legal_review_required: 'No view taken: qualified legal review required',
  outside_scope: 'Outside supported scope',
}

/** How a judgment's text was obtained. None of these means a court or lawyer has checked it. */
const PROVENANCE: Record<string, string> = {
  mirror_sourced_official_reporter: 'Official report (e-SCR) obtained from a public mirror',
  mirror_sourced_court_copy: "Court copy from a public mirror of eCourts; not compared with the court's site",
}
export const provenance = (s: string) => PROVENANCE[s] ?? words(s)
export const RELEVANCE: Record<string, string> = { relevant: 'Relevant', indirectly_relevant: 'Indirectly relevant', not_applicable: 'Not applicable' }

export const useGet = <T,>(path: string, enabled = true) => useQuery({ queryKey: [path], queryFn: () => api<T>(path), enabled })

/** Lists that span cases: the API only offers them per case. */
export function usePerCase<T>(cases: Case[] | undefined, what: 'proceedings' | 'evidence') {
  const results = useQueries({
    queries: (cases ?? []).map((c) => ({ queryKey: [`/cases/${c.id}/${what}`], queryFn: () => api<T[]>(`/cases/${c.id}/${what}`) })),
  })
  return {
    pending: cases === undefined || results.some((r) => r.isPending),
    error: results.find((r) => r.error)?.error,
    rows: results.flatMap((r, i) => (r.data ?? []).map((item) => ({ item, case: cases![i] }))),
  }
}
export type AllProceedings = ReturnType<typeof usePerCase<Summary>>

export const Skeleton = () => (
  <div role="status" aria-label="Loading">
    {[0, 1, 2].map((i) => <div key={i} className="skeleton" />)}
  </div>
)
export const ErrorText = ({ error }: { error: unknown }) =>
  error ? <p className="error" role="alert">{(error as Error).message}</p> : null
export const Empty = ({ children }: { children: ReactNode }) => <p className="muted py-2">{children}</p>
export const Notice = ({ children }: { children: ReactNode }) => <div className="notice my-2">{children}</div>

export function Load<T>({ q, children }: { q: UseQueryResult<T>; children: (data: T) => ReactNode }) {
  if (q.data !== undefined) return <>{children(q.data)}</>
  if (q.error)
    return (
      <div>
        <ErrorText error={q.error} />
        <button className="btn mt-2" onClick={() => void q.refetch()}>Try again</button>
      </div>
    )
  return <Skeleton />
}

export function Table({ head, rows, empty, num = [], selected }: {
  head: string[]; rows: { key: string | number; cells: ReactNode[] }[]; empty: ReactNode; num?: number[]; selected?: string | number | null
}) {
  if (!rows.length) return <Empty>{empty}</Empty>
  const cls = (i: number) => (num.includes(i) ? 'num' : undefined)
  return (
    <div className="max-w-full overflow-x-auto" tabIndex={0} role="region" aria-label={head.join(', ')}>
      <table>
        <thead><tr>{head.map((h, i) => <th key={h} scope="col" className={cls(i)}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key} aria-selected={selected === r.key || undefined}>
              {r.cells.map((c, i) => <td key={i} className={cls(i)}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export const Facts = ({ items }: { items: [string, ReactNode][] }) => (
  <dl className="facts">
    {items.map(([k, v]) => <div key={k} className="contents"><dt>{k}</dt><dd>{v}</dd></div>)}
  </dl>
)

export function Tabs({ tabs, value, onChange }: { tabs: string[]; value: string; onChange: (t: string) => void }) {
  return (
    <div role="tablist" className="mb-4 flex flex-wrap border-b border-rule"
      onKeyDown={(e) => {
        const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
        if (!step) return
        const next = tabs[(tabs.indexOf(value) + step + tabs.length) % tabs.length]
        onChange(next)
        e.currentTarget.querySelector<HTMLElement>(`[data-tab="${next}"]`)?.focus()
      }}>
      {tabs.map((t) => (
        <button key={t} data-tab={t} role="tab" id={`tab-${t}`} aria-selected={t === value} tabIndex={t === value ? 0 : -1}
          onClick={() => onChange(t)}
          className={`cursor-pointer border border-b-0 px-3 py-1.5 text-sm ${t === value ? 'border-rule bg-navy-tint font-semibold text-navy' : 'border-transparent hover:bg-panel'}`}>
          {t}
        </button>
      ))}
    </div>
  )
}

/** A tab kept in the URL, so it survives reload and can be linked to. */
export function useTab(tabs: string[]): [string, (t: string) => void] {
  const [params, setParams] = useSearchParams()
  const t = params.get('tab')
  return [t && tabs.includes(t) ? t : tabs[0], (next) => setParams({ tab: next })]
}

/** Merge search params; null removes one. */
export function useParamLink() {
  const [params] = useSearchParams()
  return (patch: Record<string, string | null>) => {
    const next = new URLSearchParams(params)
    for (const [k, v] of Object.entries(patch)) if (v === null) next.delete(k)
    else next.set(k, v)
    return { search: `?${next}` }
  }
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="muted mb-1 block">{label}</span>
      {children}
    </label>
  )
}
export const Check = ({ label, ...props }: { label: ReactNode } & React.InputHTMLAttributes<HTMLInputElement>) => (
  <label className="flex items-start gap-2"><input type="checkbox" {...props} /><span>{label}</span></label>
)

/** Submits FormData, shows the server's message under the button, refreshes all data on success. */
export function Form({ onSubmit, submit, children, className = 'max-w-xl', reset = true }: {
  onSubmit: (data: FormData) => Promise<unknown>; submit: string; children: ReactNode; className?: string; reset?: boolean
}) {
  const qc = useQueryClient()
  const m = useMutation({ mutationFn: ({ data }: { data: FormData; form: HTMLFormElement }) => onSubmit(data) })
  const send = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const form = e.currentTarget
    m.mutate({ data: new FormData(form), form }, {
      onSuccess: () => {
        if (reset) form.reset()
        void qc.invalidateQueries()
      },
    })
  }
  return (
    <form onSubmit={send} className={`flex flex-col gap-3 ${className}`}>
      {children}
      <div>
        <button className="btn btn-primary" disabled={m.isPending}>{m.isPending ? 'Working…' : submit}</button>
        <ErrorText error={m.error} />
      </div>
    </form>
  )
}

/** One button, one request, its error beside it. */
export function Act({ run, children, variant = '', confirm }: {
  run: () => Promise<unknown>; children: ReactNode; variant?: '' | 'btn-primary' | 'btn-danger'; confirm?: string
}) {
  const qc = useQueryClient()
  const [asking, setAsking] = useState(false)
  const m = useMutation({ mutationFn: run, onSuccess: () => void qc.invalidateQueries() })
  return (
    <span className="inline-block align-top">
      {asking ? (
        <span className="inline-flex flex-wrap items-center gap-2">
          <span className="muted">{confirm}</span>
          <button type="button" className="btn btn-danger" onClick={() => { setAsking(false); m.mutate() }}>Yes, {children}</button>
          <button type="button" className="btn" onClick={() => setAsking(false)}>Keep</button>
        </span>
      ) : (
        <button type="button" className={`btn ${variant}`} disabled={m.isPending} onClick={() => (confirm ? setAsking(true) : m.mutate())}>
          {m.isPending ? 'Working…' : children}
        </button>
      )}
      <ErrorText error={m.error} />
    </span>
  )
}

export function Exports({ p }: { p: string }) {
  return (
    <span className="inline-flex flex-wrap gap-1">
      {['json', 'md', 'html', 'pdf'].map((f) => (
        <Act key={f} run={() => download(`/proceedings/${p}/report?format=${f}`, `newgenjudge-${p.slice(0, 8)}.${f}`)}>
          {f.toUpperCase()}
        </Act>
      ))}
    </span>
  )
}

export function Copy({ value, short }: { value: string; short?: string }) {
  const [done, setDone] = useState(false)
  return (
    <button type="button" className="linkish font-mono text-xs" title={`${value} (click to copy)`}
      onClick={() => void navigator.clipboard.writeText(value).then(() => setDone(true))}>
      {done ? 'Copied' : (short ?? `${value.slice(0, 12)}…`)}
    </button>
  )
}

export const ProceedingLink = ({ p, children }: { p: string; children: ReactNode }) => <Link to={`/proceedings/${p}`}>{children}</Link>
