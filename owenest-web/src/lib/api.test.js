import { describe, expect, it } from 'vitest'
import { safeNext } from './api.js'

describe('safeNext', () => {
  it('allows in-app paths', () => {
    expect(safeNext('/join/abc')).toBe('/join/abc')
    expect(safeNext('/nests/4?x=1')).toBe('/nests/4?x=1')
  })
  it.each(['//evil.com', '/\\evil.com', 'https://evil.com', 'javascript:alert(1)', '', null, undefined, ['/a']])(
    'rejects %j',
    (value) => expect(safeNext(value)).toBeNull(),
  )
})
