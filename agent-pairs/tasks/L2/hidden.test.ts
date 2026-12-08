import { raw, stringBufferToString } from './utils/html'
import type { StringBuffer } from './utils/html'

const join = async (values: unknown[]) => {
  // A buffer alternates fixed strings and values, read from the tail: [tail, value, ..., head]
  const buffer: unknown[] = ['|']
  for (const v of values.slice().reverse()) buffer.push(Promise.resolve(v), '|')
  return (await stringBufferToString(buffer as StringBuffer, undefined)).toString()
}

describe('x1 hidden L2', () => {
  it('renders null, undefined and booleans as nothing', async () => {
    expect(await join([null, undefined, true, false])).toBe('|||||')
  })

  it('renders numbers and bigints as text', async () => {
    expect(await join([0, 42, -1.5, NaN, 10n])).toBe('|0|42|-1.5|NaN|10|')
  })

  it('stringifies and escapes other values, and keeps strings and escaped values as before', async () => {
    expect(await join([{ toString: () => '<x>' }, ['a', 'b'], '<s>', raw('<r>')])).toBe('|&lt;x&gt;|a,b|&lt;s&gt;|<r>|')
  })
})
