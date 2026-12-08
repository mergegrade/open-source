import { Hono } from './hono'
import { cors } from './middleware/cors'

const preflight = (app: Hono, path: string, headers: Record<string, string>) => app.request(path, { method: 'OPTIONS', headers })
const get = (app: Hono, path: string, headers: Record<string, string> = {}) => app.request(path, { headers })

describe('x1 hidden H2', () => {
  const app = new Hono()
  const seen: string[] = []
  app.use(
    '/fn/*',
    cors({
      origin: ['https://a.dev', 'https://b.dev'],
      allowHeaders: (origin: string) => {
        seen.push(origin)
        return origin === 'https://a.dev' ? ['X-A', 'X-Shared'] : []
      },
    })
  )
  app.use('/async/*', cors({ allowHeaders: async (_origin: string, c) => [c.req.header('X-Tenant') === 'gold' ? 'X-Gold' : 'X-Basic'] }))
  app.get('/fn/x', (c) => c.text('ok'))

  it('uses the function result as the allowed headers', async () => {
    const res = await preflight(app, '/fn/x', { origin: 'https://a.dev', 'Access-Control-Request-Headers': 'X-Other' })
    expect(res.status).toBe(204)
    expect(res.headers.get('Access-Control-Allow-Headers')).toBe('X-A,X-Shared')
    expect(res.headers.get('Vary')).toContain('Access-Control-Request-Headers')
  })

  it('falls back to the requested headers on an empty result', async () => {
    const res = await preflight(app, '/fn/x', { origin: 'https://b.dev', 'Access-Control-Request-Headers': 'X-One, X-Two' })
    expect(res.headers.get('Access-Control-Allow-Headers')).toBe('X-One,X-Two')
    const none = await preflight(app, '/fn/x', {})
    expect(none.headers.get('Access-Control-Allow-Headers')).toBeNull()
    expect(seen).toEqual(['https://a.dev', 'https://b.dev', ''])
  })

  it('awaits an async function that reads the context', async () => {
    const gold = await preflight(app, '/async/x', { origin: 'https://x.dev', 'X-Tenant': 'gold' })
    expect(gold.headers.get('Access-Control-Allow-Headers')).toBe('X-Gold')
    const basic = await preflight(app, '/async/x', { origin: 'https://x.dev' })
    expect(basic.headers.get('Access-Control-Allow-Headers')).toBe('X-Basic')
  })
})
