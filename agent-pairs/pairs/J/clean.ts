/**
 * @module
 * Method Override Middleware for Hono.
 */

import type { Context, ExecutionContext } from '../../context'
import type { Hono } from '../../hono'
import type { MiddlewareHandler } from '../../types'
import { parseBody } from '../../utils/body'

type MethodOverrideOptions = {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  app: Hono<any, any, any>
} & (
  | {
      // Default is 'form' and the value is `_method`
      form?: string
      header?: never
      query?: never
    }
  | {
      form?: never
      header: string
      query?: never
    }
  | {
      form?: never
      header?: never
      query: string
    }
)

const DEFAULT_METHOD_FORM_NAME = '_method'
const MULTIPART_TYPE = 'multipart/form-data'
const URL_ENCODED_TYPE = 'application/x-www-form-urlencoded'

/**
 * Method Override Middleware for Hono.
 *
 * @see {@link https://hono.dev/docs/middleware/builtin/method-override}
 *
 * @param {MethodOverrideOptions} options - The options for the method override middleware.
 * @param {Hono} options.app - The instance of Hono is used in your application.
 * @param {string} [options.form=_method] - Form key with a value containing the method name.
 * @param {string} [options.header] - Header name with a value containing the method name.
 * @param {string} [options.query] - Query parameter key with a value containing the method name.
 * @returns {MiddlewareHandler} The middleware handler function.
 *
 * @example
 * ```ts
 * const app = new Hono()
 *
 * // If no options are specified, the value of `_method` in the form,
 * // e.g. DELETE, is used as the method.
 * app.use('/posts', methodOverride({ app }))
 *
 * app.delete('/posts', (c) => {
 *   // ....
 * })
 * ```
 */
export const methodOverride = (options: MethodOverrideOptions): MiddlewareHandler =>
  async function methodOverride(c, next) {
    if (c.req.method === 'GET') {
      return await next()
    }
    const app = options.app
    const request = await buildOverriddenRequest(c, options)
    if (request) {
      return app.fetch(request, c.env, getExecutionCtx(c))
    }
    await next()
  }

// The request builders return `undefined` when there is no method to override with
const buildOverriddenRequest = (c: Context, options: MethodOverrideOptions) => {
  // Method override by header
  if (options.header) {
    return fromHeader(c, options.header)
  }
  // Method override by query
  if (options.query) {
    return fromQuery(c, options.query)
  }
  // Method override by form
  return fromForm(c, options.form || DEFAULT_METHOD_FORM_NAME)
}

const fromForm = async (c: Context, formKey: string) => {
  const contentType = c.req.header('content-type')
  // Clone even for other content types: one copy to read the method, one to forward
  const toRead = c.req.raw.clone()
  const toForward = toRead.clone()
  // Content-Type is `multipart/form-data`
  if (contentType?.startsWith(MULTIPART_TYPE)) {
    return fromMultipart(c.req.url, toRead, toForward, formKey)
  }
  // Content-Type is `application/x-www-form-urlencoded`
  if (contentType?.startsWith(URL_ENCODED_TYPE)) {
    return fromUrlEncoded(toRead, toForward, formKey)
  }
}

const fromMultipart = async (url: string, toRead: Request, toForward: Request, key: string) => {
  const method = (await toRead.formData()).get(key)
  if (!method) {
    return
  }
  const body = await toForward.formData()
  body.delete(key)
  const headers = new Headers(toRead.headers)
  headers.delete('content-type')
  headers.delete('content-length')
  return new Request(url, { body, headers, method: method as string })
}

const fromUrlEncoded = async (toRead: Request, toForward: Request, key: string) => {
  const params = await parseBody<Record<string, string>>(toRead)
  const method = params[key]
  if (!method) {
    return
  }
  delete params[key]
  const body = new URLSearchParams(params)
  return new Request(toForward, { body, method: method as string })
}

const fromHeader = (c: Context, headerName: string) => {
  const method = c.req.header(headerName)
  if (!method) {
    return
  }
  const headers = new Headers(c.req.raw.headers)
  headers.delete(headerName)
  return new Request(c.req.raw, { headers, method })
}

const fromQuery = (c: Context, queryName: string) => {
  const method = c.req.query(queryName)
  if (!method) {
    return
  }
  const url = new URL(c.req.url)
  url.searchParams.delete(queryName)
  const { body, headers } = c.req.raw
  return new Request(url.toString(), { body, headers, method })
}

const getExecutionCtx = (c: Context) => {
  let executionCtx: ExecutionContext | undefined
  try {
    executionCtx = c.executionCtx
  } catch {
    // Do nothing
  }
  return executionCtx
}
