import { parseAccept } from './utils/accept'
import type { Accept } from './utils/accept'

type WithExtensions = Accept & { extensions?: Record<string, string> }
const parse = (h: string) => parseAccept(h) as WithExtensions[]

describe('x1 hidden K3', () => {
  it('collects the parameters after q as extensions', () => {
    const [a] = parse('text/html;level=1;q=0.7;ext=1;other="x"')
    expect(a.params).toEqual({ level: '1', q: '0.7', ext: '1', other: 'x' })
    expect(a.extensions).toEqual({ ext: '1', other: 'x' })
    expect(a.q).toBe(0.7)
  })

  it('has no extensions without parameters after q', () => {
    const entries = parse('text/html;level=1;q=0.7, application/json;charset=utf-8, image/png')
    for (const e of entries) {
      expect('extensions' in e).toBe(false)
    }
  })

  it('skips invalid parameters after q and keeps entries separate', () => {
    const entries = parse('a;q=0.5;bad;x=1, b;q=0.9;y="2,3";z=4, c;x=0;q=0.1')
    expect(entries.map((e) => [e.type, e.extensions])).toEqual([
      ['b', { y: '2,3', z: '4' }],
      ['a', { x: '1' }],
      ['c', undefined],
    ])
  })
})
