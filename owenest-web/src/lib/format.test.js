import { describe, expect, it } from 'vitest'
import { dayWithSuffix, groupAmount, parseAmount, parseQuantity } from './format.js'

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

describe('dayWithSuffix', () => {
  it.each([
    [1, "1'i"], [2, "2'si"], [3, "3'ü"], [4, "4'ü"], [5, "5'i"], [6, "6'sı"], [7, "7'si"], [8, "8'i"], [9, "9'u"],
    [10, "10'u"], [11, "11'i"], [16, "16'sı"], [20, "20'si"], [23, "23'ü"], [29, "29'u"], [30, "30'u"], [31, "31'i"],
  ])('%i -> %s', (n, want) => expect(dayWithSuffix(n)).toBe(want))
})

describe('groupAmount', () => {
  it('groups thousands while typing', () => {
    expect(groupAmount('16000')).toBe('16.000')
    expect(groupAmount('1.6000')).toBe('16.000')
    expect(groupAmount('1250000,5')).toBe('1.250.000,5')
    expect(groupAmount('1.25')).toBe('125') // deleting a digit keeps it an integer
    expect(groupAmount('12,345')).toBe('12,34')
  })
  it('reads a decimal dot when asked', () => {
    expect(groupAmount('16000.00', { decimalDot: true })).toBe('16.000,00')
    expect(groupAmount('1.250.', { decimalDot: true })).toBe('1.250,')
    expect(groupAmount('1.250', { decimalDot: true })).toBe('1.250')
  })
  it('round-trips through parseAmount', () => {
    expect(parseAmount(groupAmount('16000,50'))).toBe('16000.50')
  })
})

describe('quantities', () => {
  it('allows more decimals', () => {
    expect(groupAmount('34,56789', { decimals: 6 })).toBe('34,56789')
    expect(groupAmount('1.250.', { decimalDot: true, decimals: 6 })).toBe('1.250,')
    expect(parseQuantity('1.250,5')).toBe('1250.5')
    expect(parseQuantity('0,000001')).toBe('0.000001')
    expect(parseQuantity('0')).toBe(null)
    expect(parseQuantity('20')).toBe('20')
  })
})
