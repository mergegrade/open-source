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

describe('x1 hidden J4', () => {
  const names = ['X-HTTP-Method-Override', 'X-HTTP-Method', 'X-Method-Override']

  it('takes the first listed header present and removes them all', async () => {
    const app = appWith({ header: names })
    const out = await (await app.request('/posts', { method: 'POST', headers: { 'X-Method-Override': 'PUT', 'X-HTTP-Method': 'DELETE', 'X-Keep': '1' } })).json()
    expect(out.method).toBe('DELETE')
    expect(out.headers['x-method-override']).toBeUndefined()
    expect(out.headers['x-http-method']).toBeUndefined()
    expect(out.headers['x-keep']).toBe('1')
    const empty = await (await app.request('/posts', { method: 'POST', headers: { 'X-HTTP-Method-Override': '', 'X-Method-Override': 'PATCH' } })).json()
    expect(empty.method).toBe('PATCH')
    const none = await (await app.request('/posts', { method: 'POST', headers: { 'X-Other': 'DELETE' } })).json()
    expect(none.method).toBe('POST')
  })

  it('takes the first listed query parameter present and removes them all', async () => {
    const app = appWith({ query: ['_method', 'method'] })
    const out = await (await app.request('/posts?method=PUT&_method=PATCH&x=1', { method: 'POST' })).json()
    expect(out.method).toBe('PATCH')
    expect(out.url).toBe('http://localhost/posts?x=1')
    const second = await (await app.request('/posts?method=DELETE', { method: 'POST' })).json()
    expect(second.method).toBe('DELETE')
    expect(second.url).toBe('http://localhost/posts')
  })

  it('keeps single names working', async () => {
    const out = await (await appWith({ header: 'X-M' }).request('/posts', { method: 'POST', headers: { 'X-M': 'DELETE' } })).json()
    expect(out.method).toBe('DELETE')
    const q = await (await appWith({ query: 'm' }).request('/posts?m=PUT', { method: 'POST' })).json()
    expect(q.method).toBe('PUT')
  })
})
