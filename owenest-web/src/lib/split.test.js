import { describe, expect, it } from 'vitest'
import { previewSplit } from './split.js'

describe('previewSplit mirrors the backend', () => {
  it.each([
    ['equal leftover cent goes to lowest id', { method: 'equal', amount: '100,00', participants: [3, 1, 2] }, { 1: 3334, 2: 3333, 3: 3333 }],
    ['percent', { method: 'percent', amount: '200', entries: { 1: '60', 2: '40' } }, { 1: 12000, 2: 8000 }],
    ['shares', { method: 'shares', amount: '500', entries: { 1: '2', 2: '3' } }, { 1: 20000, 2: 30000 }],
    ['exact', { method: 'exact', amount: '300', entries: { 2: '200', 3: '100' } }, { 2: 20000, 3: 10000 }],
    [
      'itemized receipt',
      { method: 'itemized', items: [{ amount: '40', participants: [1, 2] }, { amount: '300', participants: [3] }, { amount: '15', participants: [1, 2, 3] }] },
      { 1: 2500, 2: 2500, 3: 30500 },
    ],
  ])('%s', (_, state, want) => {
    expect(previewSplit(state).shares).toEqual(want)
  })

  it('shares always sum to the total', () => {
    for (let total = 1; total < 400; total += 7) {
      const { shares } = previewSplit({ method: 'shares', amount: (total / 100).toFixed(2), entries: { 1: '1,5', 2: '2', 3: '0,25' } })
      expect(Object.values(shares).reduce((a, b) => a + b, 0)).toBe(total)
    }
  })

  it('reports what is wrong', () => {
    expect(previewSplit({ method: 'percent', amount: '100', entries: { 1: '50', 2: '40' } }).error).toMatch('100')
    expect(previewSplit({ method: 'exact', amount: '10', entries: { 1: '4', 2: '5' } }).remaining).toBe(100)
    expect(previewSplit({ method: 'equal', amount: 'abc', participants: [1] }).error).toBeTruthy()
  })
})
