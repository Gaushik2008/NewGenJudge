import { useState } from 'react'
import { api, token } from '../api'
import type { User } from '../types'
import { Field, Form } from '../ui'

export function Auth({ onDone }: { onDone: () => void }) {
  const [register, setRegister] = useState(false)
  return (
    <div className="mx-auto max-w-sm">
      <h1>{register ? 'Create an account' : 'Sign in'}</h1>
      <Form key={String(register)} submit={register ? 'Create account' : 'Sign in'} reset={false}
        onSubmit={async (d) => {
          const r = await api<{ token: string; user: User }>(register ? '/auth/register' : '/auth/login', 'POST', Object.fromEntries(d))
          token.set(r.token)
          onDone()
        }}>
        {register && <Field label="Your name"><input name="display_name" required maxLength={120} autoComplete="name" /></Field>}
        <Field label="Email"><input name="email" type="email" required autoComplete="email" /></Field>
        <Field label={register ? 'Password (at least 10 characters)' : 'Password'}>
          <input name="password" type="password" required minLength={register ? 10 : undefined} maxLength={200}
            autoComplete={register ? 'new-password' : 'current-password'} />
        </Field>
      </Form>
      <p className="mt-4">
        <button type="button" className="linkish" onClick={() => setRegister(!register)}>
          {register ? 'I already have an account' : 'Create a new account'}
        </button>
      </p>
    </div>
  )
}
