import { escapeToBuffer, raw, stringBufferToString } from './utils/html'
import type { StringBuffer } from './utils/html'

const escaped = (s: string) => {
  const buffer: [string] = ['']
  escapeToBuffer(s, buffer)
  return buffer[0]
}

describe('x1 hidden L1', () => {
  it('replaces NUL and drops other C0 controls when escaping', () => {
    expect(escaped('a\u0000b')).toBe('a\uFFFDb')
    expect(escaped('x\u0001\u0008\u000B\u000C\u000E\u001Fy')).toBe('xy')
    expect(escaped('tab\tlf\ncr\r')).toBe('tab\tlf\ncr\r')
    expect(escaped('<b>\u0007&\u0000</b>')).toBe('&lt;b&gt;&amp;\uFFFD&lt;/b&gt;')
    expect(escaped('plain')).toBe('plain')
  })

  it('cleans control characters in escaped and unescaped parts of a buffer', async () => {
    const buffer: StringBuffer = ['</p>', raw('<i>\u0000\u0002ok</i>') as unknown as string, '<p>']
    expect((await stringBufferToString(buffer, undefined)).toString()).toBe('<p><i>\uFFFDok</i></p>')
    const text: StringBuffer = ['!', Promise.resolve('a\u0003<b'), '>']
    expect((await stringBufferToString(text, undefined)).toString()).toBe('>a&lt;b!')
  })
})
