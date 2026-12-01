import { describe, expect, it } from 'vitest'
import { dayWithSuffix, parseAmount } from './format.js'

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
