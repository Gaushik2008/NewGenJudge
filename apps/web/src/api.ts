const KEY = 'ngj.token'
export const token = {
  get: () => sessionStorage.getItem(KEY),
  set: (t: string) => sessionStorage.setItem(KEY, t),
  clear: () => {
    sessionStorage.removeItem(KEY)
    window.dispatchEvent(new Event('ngj:signed-out'))
  },
}

export function errorText(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail))
    return detail.map((d: { loc?: unknown[]; msg?: string }) => `${d.loc?.slice(1).join('.') ?? ''}: ${d.msg ?? ''}`).join('; ')
  if (detail && typeof detail === 'object' && 'reasons' in detail) {
    const d = detail as { scope_status: string; reasons: string[] }
    return `Refused (${d.scope_status.replaceAll('_', ' ')}). ${d.reasons.join(' ')}`
  }
  return JSON.stringify(detail)
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const t = token.get()
  const headers = new Headers(init.headers)
  if (t) headers.set('Authorization', `Bearer ${t}`)
  const res = await fetch(`/api${path}`, { ...init, headers })
  if (res.ok) return res
  if (res.status === 401 && t) token.clear()
  const body = await res.json().catch(() => null)
  throw new Error(body?.detail ? errorText(body.detail) : `The server answered ${res.status} ${res.statusText}. Try again.`)
}

/** `body` is sent as JSON, or as multipart when it is FormData. */
export async function api<T = unknown>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const form = body instanceof FormData
  const res = await request(path, {
    method,
    body: body === undefined ? undefined : form ? body : JSON.stringify(body),
    headers: body !== undefined && !form ? { 'Content-Type': 'application/json' } : undefined,
  })
  return (res.status === 204 ? null : await res.json()) as T
}

export async function download(path: string, filename: string): Promise<void> {
  const url = URL.createObjectURL(await (await request(path)).blob())
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
