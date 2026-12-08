import { parseAccept } from './utils/accept'

describe('x1 hidden K2', () => {
  it('lowercases parameter names and keeps values as written', () => {
    expect(parseAccept('text/html;Q=0.5;Level=One, application/json;q=0.4')).toEqual([
      { type: 'text/html', params: { q: '0.5', level: 'One' }, q: 0.5 },
      { type: 'application/json', params: { q: '0.4' }, q: 0.4 },
    ])
    expect(parseAccept('text/plain;CharSet="UTF-8"')[0].params).toEqual({ charset: 'UTF-8' })
  })

  it('keeps the first of repeated parameters, in any case', () => {
    expect(parseAccept('a;q=0.2;q=0.9, b;q=0.5')).toEqual([
      { type: 'b', params: { q: '0.5' }, q: 0.5 },
      { type: 'a', params: { q: '0.2' }, q: 0.2 },
    ])
    expect(parseAccept('a;x=1;X=2;x="3"')[0].params).toEqual({ x: '1' })
    expect(parseAccept('a;Q=0.3;q=1')[0].q).toBe(0.3)
  })

  it('ignores parameters whose name is not a token', () => {
    expect(parseAccept('a;x y=1;ok=2;über=3;(c)=4;~x-1=5')[0].params).toEqual({ ok: '2', '~x-1': '5' })
    expect(parseAccept('a;x y=1;q=0.4, b;q=0.5').map((x) => x.type)).toEqual(['b', 'a'])
  })

  it('still skips invalid parameters before a valid one', () => {
    expect(parseAccept('a;foo;Q=0.5,b;q=0.4')[0]).toEqual({ type: 'a', params: { q: '0.5' }, q: 0.5 })
  })
})
