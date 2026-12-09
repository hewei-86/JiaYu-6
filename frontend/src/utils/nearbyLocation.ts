export interface GeoPoint {
  lng: number
  lat: number
}

export function distanceMeters(a: GeoPoint, b: GeoPoint): number {
  const radians = Math.PI / 180
  const halfLat = (b.lat - a.lat) * radians / 2
  const halfLng = (b.lng - a.lng) * radians / 2
  const arc = Math.sin(halfLat) ** 2
    + Math.cos(a.lat * radians) * Math.cos(b.lat * radians) * Math.sin(halfLng) ** 2
  return 12_742_000 * Math.asin(Math.sqrt(Math.min(1, arc)))
}

export function shouldRefreshNearby(last: (GeoPoint & { requestedAt: number }) | null, point: GeoPoint, now: number): boolean {
  return !last || (now - last.requestedAt >= 30_000 && distanceMeters(last, point) >= 300)
}

export function getSalonDialNumber(tel: string | null): string | null {
  const number = tel?.replace(/[\s().-]/g, '') ?? ''
  return /^\+?\d{5,20}$/.test(number) ? number : null
}
