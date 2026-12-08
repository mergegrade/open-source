import { parseAccept } from './utils/accept'

const types = (header: string) => parseAccept(header).map((a) => a.type)

describe('x1 hidden K4', () => {
  it('leaves out entries whose type is malformed', () => {
    expect(types('text /html, text/html')).toEqual(['text/html'])
    expect(types('a/b/c;q=1, b/c;q=0.5')).toEqual(['b/c'])
    expect(types('/html, text/, /, text/plain')).toEqual(['text/plain'])
    expect(types('en-US, fr\tCA, de;q=0.5')).toEqual(['en-US', 'de'])
  })

  it('skips the malformed entry with its parameters, even quoted commas', () => {
    const parsed = parseAccept('bad type;meta="x, y";q=0.9, good;q=0.8')
    expect(parsed).toEqual([{ type: 'good', params: { q: '0.8' }, q: 0.8 }])
  })

  it('keeps valid types without a slash and trims surrounding whitespace', () => {
    expect(types('  gzip ;q=0.5 ,  br , * ;q=0.1')).toEqual(['br', 'gzip', '*'])
    expect(types(' text/html ')).toEqual(['text/html'])
  })
})
