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

describe('x1 hidden J2', () => {
  it('marks overridden requests with the original method, for every source', async () => {
    const byForm = await (await appWith({}).request('/posts', { method: 'POST', headers: urlencoded, body: form({ _method: 'DELETE', a: '1' }) })).json()
    expect(byForm.method).toBe('DELETE')
    expect(byForm.headers['x-original-method']).toBe('POST')
    expect(byForm.body).toBe('a=1')
    expect(byForm.headers['x-override-source']).toBe('form')
    const fd = new FormData()
    fd.append('_method', 'PUT')
    fd.append('b', '2')
    const byMultipart = await (await appWith({}).request('/posts', { method: 'POST', body: fd })).json()
    expect(byMultipart.method).toBe('PUT')
    expect(byMultipart.headers['x-original-method']).toBe('POST')
    expect(byMultipart.headers['x-override-source']).toBe('form')
    const byHeader = await (await appWith({ header: 'X-HTTP-Method-Override' }).request('/posts', { method: 'POST', headers: { 'X-HTTP-Method-Override': 'PATCH' } })).json()
    expect(byHeader.method).toBe('PATCH')
    expect(byHeader.headers['x-original-method']).toBe('POST')
    expect(byHeader.headers['x-http-method-override']).toBeUndefined()
    expect(byHeader.headers['x-override-source']).toBe('header')
    const byQuery = await (await appWith({ query: '_m' }).request('/posts?_m=DELETE&x=1', { method: 'POST' })).json()
    expect(byQuery.method).toBe('DELETE')
    expect(byQuery.headers['x-original-method']).toBe('POST')
    expect(byQuery.url).toBe('http://localhost/posts?x=1')
    expect(byQuery.headers['x-override-source']).toBe('query')
  })

  it('leaves non-POST requests alone', async () => {
    const put = await (await appWith({}).request('/posts', { method: 'PUT', headers: urlencoded, body: form({ _method: 'DELETE' }) })).json()
    expect(put.method).toBe('PUT')
    expect(put.headers['x-original-method']).toBeUndefined()
    const patch = await (await appWith({ header: 'X-M' }).request('/posts', { method: 'PATCH', headers: { 'X-M': 'DELETE' } })).json()
    expect(patch.method).toBe('PATCH')
    const del = await (await appWith({ query: '_m' }).request('/posts?_m=PUT', { method: 'DELETE' })).json()
    expect(del.method).toBe('DELETE')
  })
})
