import { HtmlEscapedCallbackPhase, raw, resolveCallback, resolveCallbackSync, stringBufferToString } from './utils/html'
import type { HtmlEscapedCallback, StringBuffer } from './utils/html'

describe('x1 hidden L3', () => {
  it('collects each distinct callback once when joining a buffer', async () => {
    const a: HtmlEscapedCallback = () => undefined
    const b: HtmlEscapedCallback = () => undefined
    const frag = raw('<x/>', [a, b])
    const buffer: StringBuffer = ['', frag as unknown as string, '', raw('<y/>', [b, a, b]) as unknown as string, '', frag as unknown as string, '']
    const out = await stringBufferToString(buffer, undefined)
    expect(out.callbacks).toEqual([a, b])
    expect(out.toString()).toBe('<x/><y/><x/>')
  })

  it('runs each distinct callback once when resolving synchronously', () => {
    const calls: string[] = []
    const a: HtmlEscapedCallback = ({ buffer }) => {
      calls.push('a')
      if (buffer) buffer[0] += '[a]'
      return undefined
    }
    const b: HtmlEscapedCallback = () => (calls.push('b'), undefined)
    expect(resolveCallbackSync(raw('s', [a, b, a, a]))).toBe('s[a]')
    expect(calls).toEqual(['a', 'b'])
  })

  it('runs each distinct callback once when resolving asynchronously', async () => {
    const calls: string[] = []
    const a: HtmlEscapedCallback = ({ buffer }) => {
      calls.push('a')
      if (buffer) buffer[0] += '[a]'
      return Promise.resolve('')
    }
    const b: HtmlEscapedCallback = () => (calls.push('b'), undefined)
    const out = await resolveCallback(raw('s', [a, b, a, b]), HtmlEscapedCallbackPhase.Stream, false, {})
    expect(out).toBe('s[a]')
    expect(calls).toEqual(['a', 'b'])
  })
})
