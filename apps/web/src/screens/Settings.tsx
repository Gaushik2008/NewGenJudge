import { useState } from 'react'
import { api, token } from '../api'
import type { User } from '../types'
import { Act, Facts, Field, Form, Load, useGet } from '../ui'

export function Settings() {
  const me = useGet<User>('/auth/me')
  const ready = useGet<{ status: string; llm_provider: string }>('/ready')
  const [typed, setTyped] = useState('')
  return (
    <div className="max-w-3xl">
      <h1>Settings</h1>
      <h2>Account</h2>
      <Load q={me}>{(u) => <Facts items={[['Name', u.display_name], ['Email', u.email]]} />}</Load>
      <p className="mt-3"><Act run={async () => { await api('/auth/logout', 'POST'); token.clear() }}>Sign out</Act></p>
      <h2>Server</h2>
      <Load q={ready}>{(r) => <Facts items={[['Status', r.status], ['AI provider', r.llm_provider]]} />}</Load>
      <h2>Delete account</h2>
      <p className="mb-2">Your personal details are erased and every session is revoked. Case records remain until the case itself is deleted, because the other party has an interest in them.</p>
      {me.data && (
        <Form submit="Delete my account" onSubmit={async () => {
          if (typed.trim().toLowerCase() !== me.data.email) throw new Error(`Type ${me.data.email} exactly to confirm.`)
          await api('/auth/me', 'DELETE')
          token.clear()
        }}>
          <Field label="Type your email to confirm"><input type="email" required value={typed} onChange={(e) => setTyped(e.target.value)} /></Field>
        </Form>
      )}
    </div>
  )
}
