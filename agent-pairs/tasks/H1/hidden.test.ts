import { Hono } from './hono'
import { cors } from './middleware/cors'

const preflight = (app: Hono, path: string, headers: Record<string, string>) => app.request(path, { method: 'OPTIONS', headers })
const get = (app: Hono, path: string, headers: Record<string, string> = {}) => app.request(path, { headers })

describe('x1 hidden H1', () => {
  const app = new Hono()
  app.use('/one/*', cors({ origin: 'https://*.example.com' }))
  app.use('/list/*', cors({ origin: ['https://exact.dev', 'https://*.example.org', 'http://*.local.test:8080'] }))
  app.get('/one/x', (c) => c.text('ok'))
  app.get('/list/x', (c) => c.text('ok'))

  const allowed = async (path: string, origin: string) => (await get(app, path, { origin })).headers.get('Access-Control-Allow-Origin')

  it('matches one or more subdomain labels for a single pattern', async () => {
    expect(await allowed('/one/x', 'https://a.example.com')).toBe('https://a.example.com')
    expect(await allowed('/one/x', 'https://a.b.example.com')).toBe('https://a.b.example.com')
    expect(await allowed('/one/x', 'https://example.com')).toBeNull()
    expect(await allowed('/one/x', 'http://a.example.com')).toBeNull()
    expect(await allowed('/one/x', 'https://a.example.com.evil.io')).toBeNull()
    expect(await allowed('/one/x', 'https://aexample.com')).toBeNull()
  })

  it('matches patterns inside a list, with ports, and keeps exact entries exact', async () => {
    expect(await allowed('/list/x', 'https://exact.dev')).toBe('https://exact.dev')
    expect(await allowed('/list/x', 'https://sub.exact.dev')).toBeNull()
    expect(await allowed('/list/x', 'https://x.example.org')).toBe('https://x.example.org')
    expect(await allowed('/list/x', 'http://api.local.test:8080')).toBe('http://api.local.test:8080')
    expect(await allowed('/list/x', 'http://api.local.test:9090')).toBeNull()
  })

  it('answers preflights with the request origin and Vary', async () => {
    const res = await preflight(app, '/one/x', { origin: 'https://z.example.com', 'Access-Control-Request-Method': 'GET' })
    expect(res.status).toBe(204)
    expect(res.headers.get('Access-Control-Allow-Origin')).toBe('https://z.example.com')
    expect(res.headers.get('Vary')).toContain('Origin')
  })
})
