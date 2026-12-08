import { HtmlEscapedCallbackPhase, raw, resolveCallback, resolveCallbackSync } from './utils/html'
import type { HtmlEscapedCallback } from './utils/html'

describe('x1 hidden L4', () => {
  it('wraps a throwing callback when resolving synchronously', () => {
    const boom = new Error('bad style')
    const cb: HtmlEscapedCallback = () => {
      throw boom
    }
    let caught: unknown
    try {
      resolveCallbackSync(raw('x', [cb]))
    } catch (e) {
      caught = e
    }
    expect(caught).toBeInstanceOf(Error)
    expect((caught as Error).message).toBe('HTML callback failed in phase 1: bad style')
    expect((caught as Error).cause).toBe(boom)
  })

  it('wraps a rejecting or throwing callback when resolving asynchronously', async () => {
    const rejecting: HtmlEscapedCallback = () => Promise.reject(new Error('no font'))
    await expect(resolveCallback(raw('x', [rejecting]), HtmlEscapedCallbackPhase.Stream, false, {})).rejects.toThrow('HTML callback failed in phase 3: no font')
    const throwing: HtmlEscapedCallback = () => {
      throw 'plain'
    }
    const err = await resolveCallback(raw('x', [throwing]), HtmlEscapedCallbackPhase.BeforeStream, false, {}).catch((e) => e)
    expect(err.message).toBe('HTML callback failed in phase 2: plain')
    expect(err.cause).toBe('plain')
  })

  it('leaves successful callbacks alone', async () => {
    const ok: HtmlEscapedCallback = ({ buffer }) => ((buffer![0] += '!'), undefined)
    expect(resolveCallbackSync(raw('x', [ok]))).toBe('x!')
    expect(await resolveCallback(raw('y', [ok]), HtmlEscapedCallbackPhase.Stream, false, {})).toBe('y!')
  })
})
