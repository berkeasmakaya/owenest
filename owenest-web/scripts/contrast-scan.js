// Paste into a browser console or Playwright evaluate: lists low-contrast text.
;(() => {
  const ctx = document.createElement('canvas').getContext('2d')
  const rgb = (c) => {
    ctx.clearRect(0, 0, 1, 1)
    ctx.fillStyle = '#000'
    ctx.fillStyle = c
    ctx.fillRect(0, 0, 1, 1)
    return [...ctx.getImageData(0, 0, 1, 1).data]
  }
  const lum = ([r, g, b]) =>
    [r, g, b]
      .map((v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
      .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0)
  const bgOf = (el) => {
    for (; el; el = el.parentElement) {
      const v = rgb(getComputedStyle(el).backgroundColor)
      if (v[3] > 200) return v
    }
    return rgb(getComputedStyle(document.documentElement).backgroundColor)
  }
  const issues = []
  for (const el of document.querySelectorAll('body *')) {
    const text = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join('')
    const box = el.getBoundingClientRect()
    if (!text || !box.width || !box.height || getComputedStyle(el).visibility === 'hidden') continue
    if (el.closest('[disabled], [aria-hidden="true"]')) continue
    const [a, b] = [lum(rgb(getComputedStyle(el).color)), lum(bgOf(el))]
    const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
    const large = parseFloat(getComputedStyle(el).fontSize) >= 24
    if (ratio < (large ? 3 : 4.5)) issues.push({ text: text.slice(0, 40), ratio: +ratio.toFixed(2) })
  }
  return issues
})()
