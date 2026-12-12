import type { Finish } from '../types'

function clamp(n: number) {
  return Math.max(0, Math.min(255, Math.round(n)))
}

export function hexToRgb(hex: string): [number, number, number] {
  let value = hex.replace('#', '').trim()
  if (value.length === 3) {
    value = value.split('').map((char) => char + char).join('')
  }
  const number = Number.parseInt(value || '000000', 16)
  return [(number >> 16) & 255, (number >> 8) & 255, number & 255]
}

export function rgbToHex(r: number, g: number, b: number): string {
  return `#${[r, g, b].map((channel) => clamp(channel).toString(16).padStart(2, '0')).join('')}`
}

export function mix(hex: string, target: string, weight: number): string {
  const [r1, g1, b1] = hexToRgb(hex)
  const [r2, g2, b2] = hexToRgb(target)
  const ratio = Math.max(0, Math.min(1, weight))
  return rgbToHex(r1 + (r2 - r1) * ratio, g1 + (g2 - g1) * ratio, b1 + (b2 - b1) * ratio)
}

export function lighten(hex: string, weight: number): string {
  return mix(hex, '#FFFFFF', weight)
}

export function darken(hex: string, weight: number): string {
  return mix(hex, '#17110E', weight)
}

export function alpha(hex: string, opacity: number): string {
  const [r, g, b] = hexToRgb(hex)
  return `rgba(${r}, ${g}, ${b}, ${opacity})`
}

export function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex)
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255
}

export function readableInk(hex: string): string {
  return luminance(hex) > 0.62 ? '#392B23' : '#FBF1E5'
}

function dots(color: string, size = 2): string {
  return `radial-gradient(circle at 20% 24%, ${color} 0 ${size}px, transparent ${size + 0.8}px),
    radial-gradient(circle at 68% 18%, ${color} 0 ${size * 0.65}px, transparent ${size * 0.65 + 0.7}px),
    radial-gradient(circle at 82% 54%, ${color} 0 ${size * 0.85}px, transparent ${size * 0.85 + 0.7}px),
    radial-gradient(circle at 34% 72%, ${color} 0 ${size * 0.7}px, transparent ${size * 0.7 + 0.7}px),
    radial-gradient(circle at 56% 44%, ${color} 0 ${size * 0.4}px, transparent ${size * 0.4 + 0.6}px)`
}

export function nailSurface(hex: string, finish: Finish): Record<string, string> {
  const light = lighten(hex, 0.26)
  const soft = lighten(hex, 0.12)
  const deep = darken(hex, 0.16)
  const darkest = darken(hex, 0.3)
  let background = `linear-gradient(var(--light-angle, 128deg), ${light} 0%, ${hex} 44%, ${deep} 100%)`

  switch (finish) {
    case 'cat':
      background = `radial-gradient(ellipse 65% 84% at 44% 40%, ${hex} 24%, ${darkest} 100%)`
      break
    case 'chrome':
      background = `linear-gradient(118deg, ${lighten(hex, 0.46)} 0%, ${hex} 22%, ${darken(hex, 0.24)} 49%, ${lighten(hex, 0.34)} 67%, ${hex} 84%, ${lighten(hex, 0.18)} 100%)`
      break
    case 'matte':
      background = `linear-gradient(var(--light-angle, 128deg), ${lighten(hex, 0.11)} 0%, ${hex} 54%, ${darken(hex, 0.1)} 100%)`
      break
    case 'pearl':
      background = `radial-gradient(circle at 30% 18%, rgba(255,255,255,.7) 0, transparent 34%),
        radial-gradient(circle at 76% 28%, rgba(213,195,221,.45) 0, transparent 45%),
        radial-gradient(circle at 30% 82%, rgba(205,226,225,.38) 0, transparent 42%),
        linear-gradient(145deg, ${lighten(hex, 0.34)} 0%, ${hex} 54%, ${darken(hex, 0.06)} 100%)`
      break
    case 'glitter':
      background = `${dots('rgba(255,246,224,.88)', 1.8)}, ${dots('rgba(212,169,113,.55)', 1.1)}, linear-gradient(140deg, ${light} 0%, ${hex} 46%, ${darkest} 100%)`
      break
    case 'french':
      background = `linear-gradient(145deg, ${lighten(hex, 0.26)} 0%, ${lighten(hex, 0.08)} 55%, ${darken(hex, 0.04)} 100%)`
      break
    default:
      break
  }

  return {
    background,
    boxShadow:
      finish === 'matte'
        ? `inset 0 1px 2px rgba(255,255,255,.2), inset 0 -3px 5px ${alpha(darken(hex, 0.25), 0.18)}`
        : `inset 0 1px 2px rgba(255,255,255,.48), inset 0 -4px 6px ${alpha(darken(hex, 0.25), 0.12)}`,
  }
}

export function nailGlow(hex: string): string {
  return alpha(hex, 0.34)
}

/**
 * Try-on paint surface for one nail. The element is sized to the nail's
 * bounding box, so gradients stay inside the plate instead of stretching
 * across the whole hand photo. The alpha mask is applied by the caller.
 */
export function tryOnNailSurface(
  hex: string,
  finish: Finish,
  glossAngle: number,
): Record<string, string> {
  const surface = nailSurface(hex, finish)
  const glowHex = lighten(hex, 0.72)
  const shadowHex = darken(hex, 0.28)
  const glossOpacity = finish === 'matte' ? 0.08 : finish === 'cat' || finish === 'chrome' ? 0.4 : 0.24
  const gloss = `linear-gradient(${glossAngle}deg,
    rgba(255,255,255,0) 18%,
    ${alpha(glowHex, glossOpacity * 0.28)} 34%,
    ${alpha(glowHex, glossOpacity)} 48%,
    ${alpha(glowHex, glossOpacity * 0.18)} 60%,
    rgba(255,255,255,0) 78%)`
  const curvature = `radial-gradient(ellipse at 38% 22%, rgba(255,255,255,.2) 0, rgba(255,255,255,0) 42%),
    radial-gradient(ellipse at 60% 88%, ${alpha(shadowHex, 0.26)} 0, rgba(0,0,0,0) 62%)`
  const sideShade = `linear-gradient(${glossAngle + 90}deg,
    ${alpha(shadowHex, 0.16)} 0%,
    rgba(0,0,0,0) 18%,
    rgba(0,0,0,0) 82%,
    ${alpha(shadowHex, 0.14)} 100%)`
  const edgeShade = `radial-gradient(ellipse at 50% 48%,
    rgba(0,0,0,0) 58%,
    ${alpha(shadowHex, 0.08)} 82%,
    ${alpha(shadowHex, 0.22)} 100%)`
  return {
    background: `${gloss}, ${curvature}, ${sideShade}, ${edgeShade}, ${surface.background}`,
    backgroundSize: '100% 100%',
    backgroundRepeat: 'no-repeat',
    boxShadow: `${surface.boxShadow}, inset 0 0 2px ${alpha(shadowHex, 0.24)}`,
  }
}
