import { parseAccept } from './utils/accept'

const types = (header: string) => parseAccept(header).map((a) => a.type)

describe('x1 hidden K1', () => {
  it('drops entries with a literal zero quality', () => {
    expect(types('text/html;q=0, application/json, text/plain;q=0.000, image/png;q=0.0;level=1')).toEqual(['application/json'])
    expect(types('gzip;q=0.00, br')).toEqual(['br'])
    expect(parseAccept('a;q=0.001').map((a) => a.q)).toEqual([0.001])
  })

  it('orders equal qualities from most to least specific', () => {
    expect(types('*/*, text/*, text/html')).toEqual(['text/html', 'text/*', '*/*'])
    expect(types('*;q=0.5, text/*;q=0.5, en;q=0.5')).toEqual(['en', 'text/*', '*'])
    expect(types('text/html, text/html;level=1, text/html;level=1;charset=utf-8')).toEqual([
      'text/html',
      'text/html',
      'text/html',
    ])
    expect(parseAccept('text/html, text/html;level=1, text/html;level=1;charset=utf-8').map((a) => Object.keys(a.params).length)).toEqual([2, 1, 0])
    expect(parseAccept('text/html;q=0.9;x=1, text/plain;q=0.9').map((a) => a.type)).toEqual(['text/html', 'text/plain'])
  })

  it('still sorts by quality first and keeps header order for ties', () => {
    expect(types('*/*;q=0.8, text/html;q=0.7, application/json;q=0.9')).toEqual(['application/json', '*/*', 'text/html'])
    expect(types('d;q=0.8,b;q=0.9,c;q=0.8,a;q=0.9')).toEqual(['b', 'a', 'd', 'c'])
  })
})
