import { Hono } from './hono'
import { cors } from './middleware/cors'

const preflight = (app: Hono, path: string, headers: Record<string, string>) => app.request(path, { method: 'OPTIONS', headers })
const get = (app: Hono, path: string, headers: Record<string, string> = {}) => app.request(path, { headers })

describe('x1 hidden H3', () => {
  const app = new Hono()
  app.use('/list/*', cors({ origin: 'https://a.dev', allowMethods: ['GET', 'post'], credentials: true, maxAge: 60, exposeHeaders: ['X-E'] }))
  app.use('/fn/*', cors({ allowMethods: (origin: string) => (origin === 'https://admin.dev' ? ['DELETE'] : ['GET']) }))
  app.get('/list/x', (c) => c.text('ok'))
  app.delete('/list/x', (c) => c.text('deleted'))

  const corsHeaders = (res: Response) => [...res.headers.keys()].filter((k) => k.toLowerCase().startsWith('access-control-'))

  it('refuses a preflight for a method that is not allowed', async () => {
    const res = await preflight(app, '/list/x', { origin: 'https://a.dev', 'Access-Control-Request-Method': 'DELETE' })
    expect(res.status).toBe(403)
    expect(await res.text()).toBe('')
    expect(corsHeaders(res)).toEqual([])
    expect(res.headers.get('Vary')).toBe('Origin')
  })

  it('compares methods case-insensitively and accepts preflights without a method', async () => {
    const post = await preflight(app, '/list/x', { origin: 'https://a.dev', 'Access-Control-Request-Method': 'POST' })
    expect(post.status).toBe(204)
    expect(post.headers.get('Access-Control-Allow-Methods')).toBe('GET,post')
    const get = await preflight(app, '/list/x', { origin: 'https://a.dev', 'Access-Control-Request-Method': 'get' })
    expect(get.status).toBe(204)
    const bare = await preflight(app, '/list/x', { origin: 'https://a.dev' })
    expect(bare.status).toBe(204)
    expect(bare.headers.get('Access-Control-Max-Age')).toBe('60')
  })

  it('asks a methods function per origin', async () => {
    const admin = await preflight(app, '/fn/x', { origin: 'https://admin.dev', 'Access-Control-Request-Method': 'DELETE' })
    expect(admin.status).toBe(204)
    const other = await preflight(app, '/fn/x', { origin: 'https://user.dev', 'Access-Control-Request-Method': 'DELETE' })
    expect(other.status).toBe(403)
    expect(other.headers.get('Access-Control-Allow-Origin')).toBeNull()
    expect(other.headers.get('Vary')).toBeNull()
  })

  it('leaves simple requests alone', async () => {
    const res = await app.request('/list/x', { method: 'DELETE', headers: { origin: 'https://a.dev' } })
    expect(res.status).toBe(200)
    expect(res.headers.get('Access-Control-Allow-Origin')).toBe('https://a.dev')
  })
})
