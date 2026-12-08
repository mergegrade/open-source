/**
 * @module
 * CORS Middleware for Hono.
 */

import type { Context } from '../../context'
import type { MiddlewareHandler } from '../../types'

type CORSOptions = {
  origin?:
    | string
    | string[]
    | ((
        origin: string,
        c: Context
      ) => Promise<string | undefined | null> | string | undefined | null)
  allowMethods?: string[] | ((origin: string, c: Context) => Promise<string[]> | string[])
  allowHeaders?: string[]
  maxAge?: number
  credentials?: boolean
  exposeHeaders?: string[]
}

/**
 * CORS Middleware for Hono.
 *
 * @see {@link https://hono.dev/docs/middleware/builtin/cors}
 *
 * @param {CORSOptions} [options] - The options for the CORS middleware.
 * @param {string | string[] | ((origin: string, c: Context) => Promise<string | undefined | null> | string | undefined | null)} [options.origin='*'] - The value of "Access-Control-Allow-Origin" CORS header.
 * @param {string[] | ((origin: string, c: Context) => Promise<string[]> | string[])} [options.allowMethods=['GET', 'HEAD', 'PUT', 'POST', 'DELETE', 'PATCH']] - The value of "Access-Control-Allow-Methods" CORS header.
 * @param {string[]} [options.allowHeaders=[]] - The value of "Access-Control-Allow-Headers" CORS header.
 * @param {number} [options.maxAge] - The value of "Access-Control-Max-Age" CORS header.
 * @param {boolean} [options.credentials] - The value of "Access-Control-Allow-Credentials" CORS header.
 * @param {string[]} [options.exposeHeaders=[]] - The value of "Access-Control-Expose-Headers" CORS header.
 * @returns {MiddlewareHandler} The middleware handler function.
 *
 * @example
 * ```ts
 * const app = new Hono()
 *
 * app.use('/api/*', cors())
 * app.use(
 *   '/api2/*',
 *   cors({
 *     origin: 'http://example.com',
 *     allowHeaders: ['X-Custom-Header', 'Upgrade-Insecure-Requests'],
 *     allowMethods: ['POST', 'GET', 'OPTIONS'],
 *     exposeHeaders: ['Content-Length', 'X-Kuma-Revision'],
 *     maxAge: 600,
 *     credentials: true,
 *   })
 * )
 *
 * app.all('/api/abc', (c) => {
 *   return c.json({ success: true })
 * })
 * app.all('/api2/abc', (c) => {
 *   return c.json({ success: true })
 * })
 * ```
 */
export const cors = (options?: CORSOptions): MiddlewareHandler => {
  const o = {
    origin: '*',
    allowMethods: ['GET', 'HEAD', 'PUT', 'POST', 'DELETE', 'PATCH'],
    allowHeaders: [],
    exposeHeaders: [],
    ...options,
  } satisfies CORSOptions

  return async function cors(c, next) {
    const a = o.origin
    const b = c.req.header('origin') || ''
    let v: string | null | undefined
    if (typeof a === 'string') {
      if (a === '*') {
        // When credentials is true, the spec forbids Access-Control-Allow-Origin: *.
        // Reflect the request origin instead so browsers accept the response.
        if (o.credentials) {
          v = await (b || null)
        } else {
          v = await a
        }
      } else {
        v = await (a === b ? b : null)
      }
    } else {
      if (typeof a === 'function') {
        v = await a(b, c)
      } else {
        v = await (a.includes(b) ? b : null)
      }
    }
    if (v) {
      c.res.headers.set('Access-Control-Allow-Origin', v)
    }

    if (o.credentials) {
      c.res.headers.set('Access-Control-Allow-Credentials', 'true')
    }

    if (o.exposeHeaders) {
      if (o.exposeHeaders.length) {
        c.res.headers.set('Access-Control-Expose-Headers', o.exposeHeaders.join(','))
      }
    }

    if (c.req.method === 'OPTIONS') {
      if (o.origin !== '*') {
        c.res.headers.set('Vary', 'Origin')
      } else {
        if (o.credentials) {
          c.res.headers.set('Vary', 'Origin')
        }
      }

      if (o.maxAge != null) {
        c.res.headers.set('Access-Control-Max-Age', o.maxAge.toString())
      }

      const d = o.allowMethods
      let e: string[]
      if (typeof d === 'function') {
        e = await d(c.req.header('origin') || '', c)
      } else {
        if (Array.isArray(d)) {
          e = await d
        } else {
          e = await []
        }
      }
      if (e.length) {
        c.res.headers.set('Access-Control-Allow-Methods', e.join(','))
      }

      const f = o.allowHeaders
      if (f?.length) {
        c.res.headers.set('Access-Control-Allow-Headers', f.join(','))
        c.res.headers.append('Vary', 'Access-Control-Request-Headers')
      } else {
        const g = c.req.header('Access-Control-Request-Headers')
        if (g) {
          const h = g.split(/\s*,\s*/)
          if (h.length) {
            c.res.headers.set('Access-Control-Allow-Headers', h.join(','))
            c.res.headers.append('Vary', 'Access-Control-Request-Headers')
          }
        }
      }

      c.res.headers.delete('Content-Length')
      c.res.headers.delete('Content-Type')

      return new Response(null, {
        headers: c.res.headers,
        status: 204,
        statusText: 'No Content',
      })
    } else {
      await next()

      // Suppose the server sends a response with an Access-Control-Allow-Origin value with an explicit origin (rather than the "*" wildcard).
      // https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Access-Control-Allow-Origin
      if (o.origin !== '*') {
        c.header('Vary', 'Origin', { append: true })
      } else {
        if (o.credentials) {
          c.header('Vary', 'Origin', { append: true })
        }
      }
    }
  }
}
