import { Hono } from './hono'
import { cors } from './middleware/cors'

const preflight = (app: Hono, path: string, headers: Record<string, string>) => app.request(path, { method: 'OPTIONS', headers })
const get = (app: Hono, path: string, headers: Record<string, string> = {}) => app.request(path, { headers })

describe('x1 hidden H4', () => {
  const app = new Hono()
  app.use('/one/*', cors({ origin: 'https://Example.com/' }))
  app.use('/list/*', cors({ origin: ['http://api.test:80', 'HTTPS://Shop.Test:443/', 'https://port.test:8443'] }))
  app.use('/nul/*', cors({ origin: ['null', 'https://a.dev'] }))
  app.use('/cred/*', cors({ origin: '*', credentials: true }))
  for (const p of ['/one/x', '/list/x', '/nul/x', '/cred/x']) app.get(p, (c) => c.text('ok'))
  const allowed = async (path: string, origin: string) => (await get(app, path, { origin })).headers.get('Access-Control-Allow-Origin')

  it('compares origins case-insensitively and ignores a trailing slash', async () => {
    expect(await allowed('/one/x', 'https://example.com')).toBe('https://example.com')
    expect(await allowed('/one/x', 'https://EXAMPLE.com')).toBe('https://EXAMPLE.com')
    expect(await allowed('/one/x', 'http://example.com')).toBeNull()
    expect(await allowed('/one/x', 'https://example.com.evil')).toBeNull()
  })

  it('treats explicit default ports like none, and other ports as distinct', async () => {
    expect(await allowed('/list/x', 'http://api.test')).toBe('http://api.test')
    expect(await allowed('/list/x', 'https://shop.test')).toBe('https://shop.test')
    expect(await allowed('/list/x', 'https://shop.test:443')).toBe('https://shop.test:443')
    expect(await allowed('/list/x', 'https://port.test:8443')).toBe('https://port.test:8443')
    expect(await allowed('/list/x', 'https://port.test')).toBeNull()
    expect(await allowed('/list/x', 'http://api.test:8080')).toBeNull()
  })

  it('allows the null origin only when configured', async () => {
    expect(await allowed('/nul/x', 'null')).toBe('null')
    expect(await allowed('/list/x', 'null')).toBeNull()
    expect(await allowed('/cred/x', 'null')).toBeNull()
    expect(await allowed('/cred/x', 'https://b.dev')).toBe('https://b.dev')
  })
})
