const presets = [{"name": "经典斜光", "kind": 0, "x": 50, "y": 50, "angle": 128, "width": 32, "strength": 94, "density": 55}, {"name": "冰透", "kind": 1, "x": 50, "y": 42, "angle": 115, "width": 58, "strength": 70, "density": 38}, {"name": "丝绒", "kind": 2, "x": 50, "y": 48, "angle": 154, "width": 94, "strength": 76, "density": 78}, {"name": "银河", "kind": 3, "x": 50, "y": 50, "angle": 135, "width": 48, "strength": 90, "density": 100}, {"name": "月牙", "kind": 4, "x": 50, "y": 38, "angle": 180, "width": 42, "strength": 90, "density": 45}, {"name": "极光", "kind": 5, "x": 50, "y": 50, "angle": 132, "width": 70, "strength": 80, "density": 58}, {"name": "水光", "kind": 6, "x": 50, "y": 46, "angle": 100, "width": 62, "strength": 85, "density": 28}, {"name": "法式", "kind": 7, "x": 50, "y": 16, "angle": 180, "width": 35, "strength": 92, "density": 62}]
export const styles = presets.map(p => p.name)
export function preset(kind = 0) {
  const {name, ...values} = presets[Number.isInteger(kind) ? kind : 0] ?? presets[0]
  return values
}

export type Magnet = ReturnType<typeof preset>

export function readMagnet(raw: unknown) {
  if (!raw || typeof raw !== 'object') return
  const data = raw as Partial<Magnet>
  const result = preset(data.kind)
  for (const key of ['x','y','angle','width','strength','density'] as const) {
    const value = data[key]
    if (typeof value === 'number' && Number.isFinite(value))
      result[key] = Math.max(key === 'width' ? 10 : 0, Math.min(key === 'angle' ? 360 : 100, value))
  }
  return result
}

export function beamStyle(m: Magnet) {
  const core = 'var(--cat-core)'
  const glow = 'var(--cat-halo)'
  const beams = [
    'radial-gradient(ellipse closest-side, '+core+', '+glow+' 22%, transparent)',
    'radial-gradient(ellipse closest-side, #ffffffbb, #dcfaff55 38%, transparent)',
    'radial-gradient(ellipse closest-side, '+glow+', transparent)',
    'radial-gradient(ellipse closest-side, #fffaffdd, #99bcff75 15%, #da7aff44 41%, transparent)',
    'radial-gradient(ellipse 28% 82% at 50% -27%, transparent 81%, '+core+' 94%, transparent)',
    'radial-gradient(ellipse closest-side at 52% 38%, #83ffedbf, transparent), radial-gradient(ellipse closest-side at 48% 62%, #ffa7febb, transparent)',
    'radial-gradient(ellipse 25% 48%, #ffffffc9, '+glow+' 30%, transparent)',
    'radial-gradient(ellipse 32% 95% at 50% 136%, transparent 92%, #fff9eeed 98%, #fffaff77 124%, transparent 145%)',
  ]
  return {
    left: m.x+'%', top: m.y+'%', height: m.width+'%',
    transform: 'translate(-50%, -50%) rotate('+(m.angle-180)+'deg)',
    opacity: m.strength/100, background: beams[m.kind],
  }
}
