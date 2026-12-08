import { Hono } from './hono'
import { methodOverride } from './middleware/method-override'

/** An app whose routes answer with the method and what the forwarded request carried. */
const appWith = (options: Record<string, unknown>) => {
  const app = new Hono()
  app.use('/posts', methodOverride({ app, ...options } as Parameters<typeof methodOverride>[0]))
  for (const m of ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'PURGE']) {
    app.on(m, '/posts', async (c) => {
      const body = c.req.method === 'GET' || c.req.method === 'HEAD' ? '' : await c.req.text()
      return c.json({ method: c.req.method, url: c.req.url, body, headers: Object.fromEntries(c.req.raw.headers) })
    })
  }
  return app
}
const form = (fields: Record<string, string>) => new URLSearchParams(fields).toString()
const urlencoded = { 'content-type': 'application/x-www-form-urlencoded' }

describe('x1 hidden J1', () => {
  it('upper-cases and trims form overrides', async () => {
    const app = appWith({})
    const res = await app.request('/posts', { method: 'POST', headers: urlencoded, body: form({ _method: ' delete ', title: 'x' }) })
    const out = await res.json()
    expect(out.method).toBe('DELETE')
    expect(out.body).toBe('title=x')
  })

  it('ignores methods other than DELETE, PUT and PATCH, leaving the request as it was', async () => {
    const app = appWith({})
    for (const m of ['TRACE', 'connect', 'GET', 'post', '   ', 'PURGE']) {
      const res = await app.request('/posts', { method: 'POST', headers: urlencoded, body: form({ _method: m, title: 'x' }) })
      const out = await res.json()
      expect(out.method).toBe('POST')
      expect(out.body).toBe(form({ _method: m, title: 'x' }))
    }
  })

  it('applies to header and query overrides too', async () => {
    const byHeader = appWith({ header: 'X-HTTP-Method-Override' })
    expect((await (await byHeader.request('/posts', { method: 'POST', headers: { 'X-HTTP-Method-Override': 'patch' } })).json()).method).toBe('PATCH')
    const kept = await (await byHeader.request('/posts', { method: 'POST', headers: { 'X-HTTP-Method-Override': 'TRACE' } })).json()
    expect(kept.method).toBe('POST')
    expect(kept.headers['x-http-method-override']).toBe('TRACE')
    const byQuery = appWith({ query: '_method' })
    expect((await (await byQuery.request('/posts?_method=put', { method: 'POST' })).json()).method).toBe('PUT')
    const q = await (await byQuery.request('/posts?_method=options', { method: 'POST' })).json()
    expect(q.method).toBe('POST')
    expect(q.url).toContain('_method=options')
  })
})
