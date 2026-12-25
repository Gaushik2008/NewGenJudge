import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api, download } from '../api'
import type { Case, Evidence } from '../types'
import { Act, Check, Copy, Empty, ErrorText, Facts, Field, Form, Load, Skeleton, Table, sideOf, useGet, useParamLink, usePerCase, when, words } from '../ui'
import { Passage } from '../inspector'

const KINDS = ['contract', 'agreement', 'invoice', 'receipt', 'payment_record', 'email', 'message', 'screenshot', 'photograph',
  'delivery_acknowledgement', 'notice', 'public_legal_document', 'other']

export function EvidenceAll() {
  const cases = useGet<Case[]>('/cases')
  const all = usePerCase<Evidence>(cases.data, 'evidence')
  return (
    <div className="max-w-5xl">
      <h1>Evidence</h1>
      <ErrorText error={cases.error ?? all.error} />
      {cases.error ? null : all.pending ? <Skeleton /> : (
        <Table head={['Title', 'Case', 'Kind', 'From', 'SHA-256', 'Other side']}
          empty="Documents from all your cases will appear here. Open a case and upload one under its Evidence tab."
          rows={all.rows.map(({ item: e, case: c }) => ({ key: e.id, cells: [
            <Link to={`/cases/${c.id}?tab=Evidence&ev=${e.id}`}>#{e.id} {e.title}</Link>, <p>{c.title}</p>, words(e.kind), <span className="whitespace-nowrap">Party {e.side}</span>,
            <Copy value={e.sha256} />, e.other_side_stance ?? 'not stated'] }))} />
      )}
    </div>
  )
}

export function EvidencePanel({ c }: { c: Case }) {
  const q = useGet<Evidence[]>(`/cases/${c.id}/evidence`)
  const [params] = useSearchParams()
  const to = useParamLink()
  const selected = Number(params.get('ev')) || null
  const side = sideOf(c.my_role)
  return (
    <>
      <Load q={q}>{(rows) => (
        <Table head={['Title', 'Kind', 'From', 'SHA-256', 'Scan', 'Other side']} selected={selected}
          empty="Documents will appear here once a party uploads one below."
          rows={rows.map((e) => ({ key: e.id, cells: [
            <Link to={to({ ev: String(e.id) })}>#{e.id} {e.title}</Link>, words(e.kind), `Party ${e.side}${e.disclosed ? '' : ' (not disclosed)'}`,
            <Copy value={e.sha256} />, words(e.scan_status), e.other_side_stance ?? 'not stated'] }))} />
      )}</Load>
      {selected && <Detail key={selected} c={c} id={selected} />}
      {side && (
        <>
          <h2>Upload evidence</h2>
          <Form submit="Upload" onSubmit={(d) => {
            d.set('disclosed', String(d.has('disclosed')))
            if (!d.get('version_of')) d.delete('version_of')
            return api(`/cases/${c.id}/evidence`, 'POST', d)
          }}>
            <Field label="File (up to 15 MB)"><input name="file" type="file" required /></Field>
            <Field label="Title"><input name="title" required maxLength={200} /></Field>
            <Field label="Kind"><select name="kind" defaultValue="other">{KINDS.map((k) => <option key={k} value={k}>{words(k)}</option>)}</select></Field>
            <Field label="Replaces (optional)">
              <select name="version_of">
                <option value="">Nothing, this is a new document</option>
                {q.data?.filter((e) => e.side === side).map((e) => <option key={e.id} value={e.id}>#{e.id} {e.title}</option>)}
              </select>
            </Field>
            <Check name="disclosed" defaultChecked label="Disclose to the other side" />
          </Form>
        </>
      )}
      <h2>Case graph</h2>
      <Graph caseId={c.id} />
    </>
  )
}

function Detail({ c, id }: { c: Case; id: number }) {
  const path = `/cases/${c.id}/evidence/${id}`
  const q = useGet<Evidence>(path)
  const to = useParamLink()
  const side = sideOf(c.my_role)
  return (
    <section aria-label="Evidence detail" className="my-4 border-y border-rule py-3">
      <Load q={q}>{(e) => (
        <>
          <h2 className="mt-0">#{e.id} {e.title}</h2>
          <div className="mb-3 flex flex-wrap gap-2">
            <Act run={() => download(`${path}/file`, e.filename)}>Download file</Act>
            {e.side === side && !e.disclosed && <Act confirm="The other side will see it. This cannot be undone." run={() => api(`${path}/disclose`, 'POST')}>Disclose</Act>}
            <Link className="btn" to={to({ ev: null })}>Close detail</Link>
          </div>
          <Facts items={[
            ['From', `Party ${e.side}`], ['File', `${e.filename} (${e.media_type}, ${e.size.toLocaleString('en-IN')} bytes)`], ['Uploaded', when(e.created_at)],
            ['SHA-256', <Copy value={e.sha256} short={e.sha256} />], ['Integrity', e.integrity_note], ['Scan', words(e.scan_status)],
            ['Replaces', e.version_of ? `#${e.version_of}` : 'nothing'], ['Duplicate of', e.duplicate_of ? `#${e.duplicate_of}` : 'nothing'],
            ['Dates found', e.dates?.length ? <ul>{e.dates.map((d, i) => <li key={i}>{d.date}: {d.snippet}</li>)}</ul> : 'none'],
            ['Amounts found', e.amounts?.length ? <ul>{e.amounts.map((a, i) => <li key={i}>{typeof a === 'object' && a ? Object.entries(a).filter(([k]) => k !== 'at').map(([, v]) => String(v)).join(': ') : String(a)}</li>)}</ul> : 'none'],
            ['Indicators', e.indicators.length ? <ul>{e.indicators.map((x, i) => <li key={i}>{x}</li>)}</ul> : 'none'],
            ['Other side', e.other_side_stance ? `${e.other_side_stance}${e.other_side_note ? `: ${e.other_side_note}` : ''}` : 'not stated'],
          ]} />
          {side && e.side !== side && <Stance path={`${path}/stance`} />}
          <h3>Extracted text</h3>
          {e.text ? <Passage text={e.text} /> : <Empty>No text could be extracted from this file.</Empty>}
        </>
      )}</Load>
    </section>
  )
}

function Stance({ path }: { path: string }) {
  return (
    <>
      <h3>Do you accept this document as genuine?</h3>
      <Form submit="Record my stance" onSubmit={(d) => api(path, 'POST', { stance: d.get('stance'), note: d.get('note') })}>
        <Field label="Stance"><select name="stance" required defaultValue=""><option value="" disabled>Choose</option><option value="admitted">admitted</option><option value="disputed">disputed</option></select></Field>
        <Field label="Note (optional)"><textarea name="note" maxLength={2000} /></Field>
      </Form>
    </>
  )
}

interface GraphData { nodes: { id: number; type: string; label: string }[]; edges: { src: number; dst: number; relation: string }[] }
const W = 190, GAP = 90, H = 40

function Graph({ caseId }: { caseId: string }) {
  const q = useGet<GraphData>(`/cases/${caseId}/graph`)
  const [on, setOn] = useState<number | null>(null)
  return (
    <Load q={q}>{(g) => {
      if (!g.nodes.length) return <Empty>Links between documents, parties and arguments will appear here after evidence is uploaded.</Empty>
      const types = [...new Set(g.nodes.map((n) => n.type))]
      const at = new Map<number, { x: number; y: number }>()
      const count = types.map((t, col) => g.nodes.filter((n) => n.type === t)
        .map((n, row) => at.set(n.id, { x: col * (W + GAP), y: 24 + row * H })).length)
      const width = types.length * (W + GAP) - GAP + 24, height = 24 + Math.max(...count) * H
      const edges = [...g.edges].sort((a, b) => Number(a.src === on || a.dst === on) - Number(b.src === on || b.dst === on))
      return (
        <div className="max-h-[32rem] overflow-auto border border-rule">
          <svg width={width} height={height} viewBox={`-2 0 ${width} ${height}`} role="group" aria-label="Case graph. Select a node to highlight its links." className="text-xs">
            {types.map((t, i) => <text key={t} x={i * (W + GAP)} y={14} className="fill-muted font-semibold">{words(t)}</text>)}
            {edges.map((e, i) => {
              const a = at.get(e.src)!, b = at.get(e.dst)!
              const hot = e.src === on || e.dst === on
              const forward = b.x >= a.x
              const x1 = a.x + (forward ? W : 0), x2 = b.x + (forward && b.x !== a.x ? 0 : W)
              return (
                <g key={i} opacity={on === null || hot ? 1 : 0.2}>
                  <line x1={x1} y1={a.y + 14} x2={x2} y2={b.y + 14} className={hot ? 'stroke-navy' : 'stroke-rule'} strokeWidth={hot ? 2 : 1} />
                  {hot && <text x={(x1 + x2) / 2} y={(a.y + b.y) / 2 + 11} textAnchor="middle" className="fill-navy stroke-paper" strokeWidth={3} paintOrder="stroke">{words(e.relation)}</text>}
                </g>
              )
            })}
            {g.nodes.map((n) => {
              const p = at.get(n.id)!
              const toggle = () => setOn(on === n.id ? null : n.id)
              return (
                <g key={n.id} role="button" tabIndex={0} aria-pressed={on === n.id} aria-label={`${n.type}: ${n.label}`} className="cursor-pointer" onClick={toggle}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle() } }}>
                  <title>{n.label}</title>
                  <rect x={p.x} y={p.y} width={W} height={28} rx={2} className={on === n.id ? 'fill-navy-tint stroke-navy' : 'fill-paper stroke-rule'} />
                  <text x={p.x + 8} y={p.y + 18} className="fill-ink">{n.label.length > 28 ? `${n.label.slice(0, 27)}…` : n.label}</text>
                </g>
              )
            })}
          </svg>
        </div>
      )
    }}</Load>
  )
}
