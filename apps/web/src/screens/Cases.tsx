import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { api } from '../api'
import type { Case } from '../types'
import { Field, Form, Load, Table, useGet, words } from '../ui'

export const CaseTable = ({ rows }: { rows: Case[] }) => (
  <Table head={['Title', 'Category', 'Status', 'My role', 'Parties']} empty="Your cases will appear here. Create one, or join one with an invitation token, under Cases."
    rows={rows.map((c) => ({
      key: c.id,
      cells: [<Link to={`/cases/${c.id}`}>{c.title}</Link>, words(c.category), words(c.status), words(c.my_role), c.one_sided ? 'One-sided' : 'Both parties'],
    }))} />
)

export function Cases() {
  const cases = useGet<Case[]>('/cases')
  const navigate = useNavigate()
  const [creating, setCreating] = useState(false)
  return (
    <div className="max-w-5xl">
      <h1>Cases</h1>
      <Load q={cases}>{(rows) => <CaseTable rows={rows} />}</Load>
      <p className="mt-4">
        <button type="button" className="btn btn-primary" aria-expanded={creating} onClick={() => setCreating(!creating)}>New case</button>
      </p>
      {creating && (
        <section aria-label="New case">
          <h2>New case</h2>
          <p className="muted mb-2">Civil disputes only. Criminal, mixed and unclear matters are refused.</p>
          <Form submit="Create case" reset={false}
            onSubmit={async (d) => {
              const v = (k: string) => (d.get(k) as string) || null
              const c = await api<Case>('/cases', 'POST', {
                title: v('title'), summary: v('summary'), state: v('state'), dispute_date: v('dispute_date'), amount_claimed: v('amount_claimed'),
              })
              navigate(`/cases/${c.id}`)
            }}>
            <Field label="Title"><input name="title" required minLength={3} maxLength={200} /></Field>
            <Field label="What happened (at least 20 characters)"><textarea name="summary" required minLength={20} maxLength={20000} /></Field>
            <Field label="State (optional)"><input name="state" maxLength={80} /></Field>
            <Field label="Date of the dispute (optional)"><input name="dispute_date" type="date" /></Field>
            <Field label="Amount claimed in rupees (optional)"><input name="amount_claimed" type="number" min="0" step="0.01" /></Field>
          </Form>
        </section>
      )}
      <h2>Join a case</h2>
      <Form submit="Accept invitation" onSubmit={async (d) => {
        const c = await api<Case>('/invitations/accept', 'POST', { token: (d.get('token') as string).trim() })
        navigate(`/cases/${c.id}`)
      }}>
        <Field label="Invitation token (it works only for the email it was issued to)"><input name="token" required maxLength={200} /></Field>
      </Form>
    </div>
  )
}
