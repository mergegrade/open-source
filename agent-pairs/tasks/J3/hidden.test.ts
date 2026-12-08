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

const json = { 'content-type': 'application/json; charset=utf-8' }

describe('x1 hidden J3', () => {
  it('overrides from a JSON body and strips the field', async () => {
    const res = await appWith({}).request('/posts', { method: 'POST', headers: json, body: JSON.stringify({ _method: 'DELETE', id: 7, tags: ['a'] }) })
    const out = await res.json()
    expect(out.method).toBe('DELETE')
    expect(JSON.parse(out.body)).toEqual({ id: 7, tags: ['a'] })
    expect(out.headers['content-type']).toContain('application/json')
    const custom = await (await appWith({ form: 'verb' }).request('/posts', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ verb: 'PUT', x: 1 }) })).json()
    expect(custom.method).toBe('PUT')
    expect(JSON.parse(custom.body)).toEqual({ x: 1 })
  })

  it('leaves the request intact when the JSON has no usable field', async () => {
    for (const body of ['{"_method": 5}', '{"_method": ""}', '[1,2]', 'not json', '{"other": "DELETE"}', '"DELETE"']) {
      const out = await (await appWith({}).request('/posts', { method: 'POST', headers: json, body })).json()
      expect(out.method).toBe('POST')
      expect(out.body).toBe(body)
    }
  })

  it('does not read JSON bodies in header or query mode', async () => {
    const out = await (await appWith({ header: 'X-M' }).request('/posts', { method: 'POST', headers: json, body: '{"_method":"DELETE"}' })).json()
    expect(out.method).toBe('POST')
  })
})
