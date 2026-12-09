export function resolvePostMediaUrl(value: string | null | undefined, apiBase: string): string | undefined {
  const url = value?.trim()
  if (!url) return undefined

  const origin = apiBase.match(/^https?:\/\/[^/]+/i)?.[0] ?? ''
  if (url.startsWith('/media/')) return origin + url

  const absoluteMedia = url.match(/^https?:\/\/([^/]+)(\/media\/.*)$/i)
  if (!absoluteMedia) return url

  const [, host, path] = absoluteMedia
  const apiHost = origin.replace(/^https?:\/\//i, '')
  if (host.toLowerCase() === apiHost.toLowerCase() || /^(localhost|127\.0\.0\.1)(:\d+)?$/i.test(host)) {
    return origin + path
  }
  return url
}
