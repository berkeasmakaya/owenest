// Clipboard API needs HTTPS; fall back for plain-HTTP LAN testing.
export async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text)
  const area = Object.assign(document.createElement('textarea'), { value: text, readOnly: true })
  Object.assign(area.style, { position: 'fixed', opacity: '0', top: '0' })
  document.body.append(area)
  area.select()
  const ok = document.execCommand('copy')
  area.remove()
  if (!ok) throw new Error('copy failed')
}
