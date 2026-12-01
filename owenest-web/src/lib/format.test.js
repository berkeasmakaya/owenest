import { describe, expect, it } from 'vitest'
import { parseAmount } from './format.js'

describe('parseAmount', () => {
  it.each([
    ['45.000', '45000.00'],
    ['1.250.000', '1250000.00'],
    ['1.250,75', '1250.75'],
    ['1250,75', '1250.75'],
    ['1250,5', '1250.50'],
    ['12.5', '12.50'],
    ['12.50', '12.50'],
    ['3.400', '3400.00'],
    ['₺ 99', '99.00'],
    ['0,01', '0.01'],
  ])('%s -> %s', (input, want) => expect(parseAmount(input)).toBe(want))

  it.each(['', '0', '0,00', 'abc', '1,234,5', '12.345,678', '1.2345', '12,345', '-5', '1..2'])('rejects %j', (input) =>
    expect(parseAmount(input)).toBeNull(),
  )
})
