<template>
  <view class="nail-shell" :class="[
    `shape-${shape}`, `variant-${variant}`, `finish-${design.finish}`,
    texture && `material-${texture}`,
    { 'is-active': active, 'is-fill': fill, 'has-fixed-style': fixedStyle },
  ]" :style="materialTone">
    <image v-if="fixedStyle" class="nail-fixed-image" :src="fixedStyle.source" mode="aspectFit" />
    <view v-else class="nail-body">
      <view class="layer nail-base" :style="surfaceStyle"></view>
      <view class="layer nail-material"></view>
      <view v-if="design.finish === 'cat'" class="layer magnetic">
        <view class="beam" :style="beamStyle(magnet)"></view>
        <image class="powder" mode="scaleToFill" src="/static/materials/dust.png" :style="{ opacity: magnet.density / 110 }"/>
        <image v-if="magnet.kind === 3 || magnet.density > 70" class="powder" mode="scaleToFill" src="/static/materials/stars.png" :style="{ opacity: magnet.density / 100 }"/>
      </view>
      <image v-if="texture" class="layer nail-texture" :src="MATERIALS[texture].source" mode="scaleToFill" />
      <view class="layer nail-curve"></view>
      <view class="layer nail-grain"></view>
      <view v-if="lineStyle !== 'none'" class="layer nail-line" :class="`line-${lineStyle}`">
        <view class="line-stroke"></view>
        <view v-if="lineStyle === 'cross'" class="line-stroke line-stroke-second"></view>
      </view>
      <view class="layer nail-root"></view>
      <view v-if="design.finish !== 'matte'" class="layer nail-gloss"></view>
      <view class="layer nail-rim"></view>

      <view v-if="design.decor === 'pearl'" class="layer decor-pearls">
        <view class="pearl pearl-one"></view>
        <view class="pearl pearl-two"></view>
        <view class="pearl pearl-three"></view>
      </view>
      <view v-else-if="design.decor === 'gold'" class="layer decor-gold">
        <view class="gold-flake f1"></view>
        <view class="gold-flake f2"></view>
      </view>
      <view v-else-if="design.decor === 'star'" class="decor-star"></view>
      <view v-else-if="design.decor === 'line'" class="decor-line"></view>
      <PlacedOrnaments v-if="design.ornaments?.length" :items="design.ornaments" :editable="editable" :selected="selectedOrnament"
        @select="emit('select-ornament', $event)" @move="moveOrnament" @pinch="pinchOrnament" @drag-start="emit('drag-start')" />
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { NailDesign, NailShape } from '../types'
import { MATERIALS, readNailMaterial } from '../data/nailMaterials'
import { findFixedNailStyle } from '../data/fixedNailStyles'
import { readMagnet, preset, beamStyle } from '../utils/magnet'
import { alpha, lighten, nailSurface } from '../utils/color'
import PlacedOrnaments from './PlacedOrnaments.vue'

const emit = defineEmits<{
  (e: 'select-ornament', i: number): void
  (e: 'move-ornament', i: number, x: number, y: number): void
  (e: 'pinch', i:number, size:number, angle:number):void
  (e: 'drag-start'): void
}>()
function pinchOrnament(i:number,size:number,angle:number) { emit('pinch', i,size,angle) }
function moveOrnament(i: number, x: number, y: number) { emit('move-ornament', i, x, y) }

const props = withDefaults(
  defineProps<{
    design: NailDesign
    shape: NailShape
    variant?: 'fill' | 'design' | 'mini' | 'medium'
    active?: boolean
    fill?: boolean
    tilt?: number
    editable?: boolean
    selectedOrnament?: number
  }>(),
  { variant: 'medium', active: false, fill: false },
)
const surfaceStyle = computed(() => nailSurface(props.design.color.hex, props.design.finish))
const fixedStyle = computed(() => findFixedNailStyle(props.design.fixedStyle))
const texture = computed(() => readNailMaterial(props.design.material))
const magnet = computed(() => readMagnet(props.design.magnet) ?? preset())
const materialTone = computed(() => {
  if (props.design.finish !== 'cat') return undefined
  const hex = props.design.color.hex
  return {
    '--shift': (props.tilt || 0) * 5 + '%',
    '--cat-halo': alpha(lighten(hex, .42), .48),
    '--cat-core': alpha(lighten(hex, .78), .95),
  }
})
const lineStyle = computed(() => props.design.line ?? 'none')
</script>

<style scoped>
.nail-shell {
  --light-angle: calc(var(--nail-gloss-angle, 128deg) - var(--nail-rotation, 0deg));
  --contact: 0.6px 1.4px 1.5px rgba(55, 31, 20, .27), 1.5px 3px 4px rgba(65, 39, 23, .16);
  --rim-light: .55;
  --side-shadow: .29;
  --curve-light: .24;
  --taper-distance: 68px;
  position: relative;
  flex: none;
  box-shadow: var(--contact);
}
.variant-design { width: 34px; height: 64px; }
.variant-mini { width: 22px; height: 35px; --taper-distance: 42px; }
.variant-medium { width: 26px; height: 42px; --taper-distance: 50px; }
.variant-fill, .nail-shell.is-fill { width: 100%; height: 100%; }
.is-fill {
  --taper-distance: 165px;
  --contact: .7px 2px 2px rgba(52,28,20,.32), 2px 4px 5px rgba(63,33,23,.17);
}
.nail-shell.is-active {
  box-shadow: 0 0 0 1px #fff5e7, 0 0 0 2.2px #ad804c, var(--contact);
}
.shape-almond {
  border-radius: 55% 55% 42% 42% / 65% 65% 23% 23%;
  --shoulder: 77%;
}
.shape-squoval {
  border-radius: 28% 28% 37% 37% / 13% 13% 21% 21%;
  --shoulder: 82%;
}
.shape-square {
  border-radius: 9% 9% 34% 34% / 4% 4% 20% 20%;
  --shoulder: 91%;
}
.shape-coffin {
  border-radius: 10% 10% 34% 34% / 5% 5% 21% 21%;
  transform: perspective(var(--taper-distance)) rotateX(21deg) scale(.94, .98);
  --shoulder: 85%;
}
.nail-shell.has-fixed-style {
  transform: none;
  border-radius: 47% 47% 40% 40% / 36% 36% 24% 24%;
  box-shadow: none;
}
.has-fixed-style.is-active { box-shadow: 0 0 0 1px #fff5e7, 0 0 0 2px #ad804c; }
/* The catalogue art is photographed cuticle-up. Placed nails face tip-up. */
.nail-fixed-image { display: block; width: 100%; height: 100%; transform: rotate(180deg); pointer-events: none; }
.nail-body {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  border-radius: inherit;
}
.layer { position: absolute; inset: 0; pointer-events: none; }
.nail-base, .nail-rim { border-radius: inherit; }
.nail-texture { width: 100%; height: 100%; }
.material-ice-silver { --curve-light: .19; --side-shadow: .22; }
.material-shell-flakes {
  --curve-light: .15;
  --side-shadow: .16;
  --rim-light: .64;
}
.material-champagne-flakes { --curve-light: .14; }
.material-pearl-satin { --curve-light: .29; --side-shadow: .20; }

.nail-curve {
  background:
    linear-gradient(90deg, rgba(58,30,24,.17), transparent 17%, transparent 58%, rgba(58,30,24,.09) 78%, rgba(58,30,24,var(--side-shadow))),
    radial-gradient(ellipse var(--shoulder) 82% at 41% 40%, transparent 46%, rgba(49,24,20,.07) 77%, rgba(49,24,20,.24)),
    radial-gradient(ellipse 48% 88% at 34% 39%, rgba(255,248,232,var(--curve-light)) 7%, transparent 89%),
    linear-gradient(var(--light-angle), rgba(255,250,235,.16), transparent 41%, transparent 64%, rgba(49,24,20,.15));
}
.nail-grain {
  opacity: .032;
  background-image: radial-gradient(circle, #fff8e8 .22px, transparent .65px),
    radial-gradient(circle, #382a25 .16px, transparent .57px);
  background-size: 2.8px 3.7px, 3.3px 2.6px;
  background-position: 0 0, 1px 2px;
}
.nail-root {
  top: 86%;
  background: linear-gradient(to top, rgba(78,40,27,.23), rgba(94,50,31,.07) 49%, transparent);
}
.nail-rim {
  box-shadow: inset .55px .75px 0 rgba(255,250,238,var(--rim-light)),
    inset -.95px -1.05px 0 rgba(76,41,23,.37);
}
/* Counter-rotate the lamp around the plate centre on both fan layouts. */
.nail-gloss {
  transform: rotate(calc(0deg - var(--nail-rotation, 0deg)));
}
.nail-gloss::before, .nail-gloss::after {
  content: '';
  position: absolute;
  transform: rotate(calc(var(--nail-gloss-angle, 128deg) - 115deg));
}
.nail-gloss::before {
  left: 16%; top: 10%; width: 23%; height: 59%;
  border-radius: 75% 36% 67% 58%;
  background: radial-gradient(ellipse closest-side, rgba(255,255,255,.7), rgba(255,255,255,.35) 53%, rgba(255,255,255,.10) 79%, transparent);
}
.nail-gloss::after {
  left: 23%; top: 18%; width: 6%; height: 17%;
  border-radius: 56% 40% 64% 44%;
  background: radial-gradient(ellipse closest-side, #fffefa 30%, rgba(255,255,255,.78) 54%, transparent);
}
.finish-matte { --rim-light: .20; --side-shadow: .18; --curve-light: .12; }
.finish-gloss .nail-material {
  background: radial-gradient(ellipse 66% 23% at 50% 0%, rgba(255,227,205,.37), transparent 79%),
    radial-gradient(ellipse 70% 52% at 77% 80%, rgba(255,214,188,.14), transparent 75%),
    radial-gradient(ellipse 77% 106% at 56% 52%, transparent 64%, rgba(255,243,226,.27) 85%, transparent);
}
.finish-gloss .nail-gloss::before {
  width: 26%; height: 65%;
  background: radial-gradient(ellipse 43% 49% at 39% 43%, rgba(255,255,255,.76), rgba(255,251,243,.30) 61%, transparent),
    radial-gradient(ellipse 51% 53% at 49% 55%, rgba(255,250,242,.30), transparent 98%);
}
.material-shell-flakes.finish-gloss .nail-gloss::before {
  left: 15%;
  top: 9%;
  width: 23%;
  height: 63%;
  border-radius: 76% 38% 62% 53% / 34% 36% 57% 64%;
  background:
    radial-gradient(ellipse 30% 46% at 39% 47%, rgba(255,255,255,.89) 4%, rgba(255,253,248,.49) 42%, transparent 98%),
    radial-gradient(ellipse 50% 49% at 46% 50%, rgba(255,245,230,.31), transparent 98%);
}
.material-shell-flakes.finish-gloss .nail-gloss::after {
  left: 22%;
  top: 16%;
  width: 5%;
  height: 15%;
  opacity: .75;
}
.finish-matte .nail-grain { opacity: .11; }
.finish-matte .nail-material {
  background: radial-gradient(ellipse 88% 64% at 40% 8%, rgba(255,249,235,.20), transparent 91%);
}

.nail-curve::after {
  content:''; position:absolute; inset:0;
  background: radial-gradient(ellipse 64% 84% at 44% 38%, #ffffff12, transparent 59%, #290b181c 88%, #fff9ee50);
  border-radius:inherit;
}
.shape-square .nail-curve::after { opacity:.55 }
.shape-coffin .nail-curve::after { opacity:.76 }
.finish-cat .nail-material {
  background: radial-gradient(ellipse at 42% 28%, #ffffff21, transparent 48%, #21091f61);
}
.magnetic { overflow:hidden }
.beam { position:absolute; width:250%; transform-origin:center; }
.powder { position:absolute; left:-6%; top:0; width:112%; height:100%;
  transform:translateX(var(--shift,0%)); transition:transform .22s ease-out }
.finish-cat .nail-gloss { opacity:.84; transform:translateX(var(--shift,0%)); transition:transform .22s ease-out }
.finish-chrome .nail-material {
  background: radial-gradient(ellipse 74% 20% at 49% 3%, rgba(255,237,213,.41), transparent 94%),
    linear-gradient(var(--light-angle), rgba(44,31,35,.42), rgba(255,246,238,.74) 20%,
    rgba(255,247,239,.78) 26%, rgba(53,33,40,.55) 32%, rgba(52,34,41,.42) 44%,
    rgba(255,249,235,.70) 51%, rgba(255,253,247,.89) 57%, rgba(255,230,200,.14) 63%, rgba(48,31,38,.42) 89%);
}
.finish-chrome .nail-gloss { opacity: .48; }
.finish-glitter .nail-material {
  background-image:
    radial-gradient(circle at 27% 32%, rgba(255,251,237,.89) 0 .35px, transparent .96px),
    radial-gradient(circle at 74% 68%, rgba(255,228,172,.84) 0 .38px, transparent .87px),
    radial-gradient(circle at 43% 13%, rgba(255,245,215,.62) 0 .3px, transparent .78px),
    radial-gradient(circle at 62% 73%, #966c49 0 .4px, transparent 1px);
  background-size: 8px 13px, 14px 9px, 11px 17px, 7px 11px;
}
.finish-glitter .nail-gloss { opacity: .68; }
.finish-pearl .nail-material {
  background: radial-gradient(ellipse 54% 27% at 72% 68%, rgba(215,227,247,.33), transparent),
    radial-gradient(ellipse 64% 31% at 31% 46%, rgba(255,223,215,.31), transparent),
    radial-gradient(ellipse 70% 43% at 37% 30%, rgba(255,249,236,.61), transparent),
    linear-gradient(var(--light-angle), rgba(255,238,243,.15) 14%, rgba(255,252,241,.42) 40%,
      rgba(226,238,249,.12) 66%, rgba(255,245,222,.24));
}
.finish-pearl .nail-gloss { opacity: .48; }
.material-champagne-flakes .nail-gloss::after { left: 24%; width: 7%; height: 24%; }
.material-pearl-satin .nail-gloss::after { opacity: .52; }
.finish-french .nail-material, .line-french .line-stroke {
  background: radial-gradient(ellipse 94% 85% at 50% 101%, transparent 96.6%,
    rgba(107,78,58,.18) 97.7%, #e5d8c9 98.8%, #fffaf2 100%);
}

.pearl, .gold-flake, .decor-star, .decor-line, .line-stroke { position: absolute; pointer-events: none; }
.pearl {
  height: 0;
  border-radius: 50%;
  background: radial-gradient(circle at 31% 23%, white 5%, #faf3e5 23%, #dfd2c2 58%, #b5a18d 83%, #c4b49f);
  box-shadow: .6px 1.2px 1.3px rgba(64,37,25,.5);
}
.pearl-one { left: 21%; top: 42%; width: 17%; padding-top: 17%; }
.pearl-two { left: 47%; top: 32%; width: 12%; padding-top: 12%; }
.pearl-three { left: 64%; top: 52%; width: 9%; padding-top: 9%; }
.gold-flake {
  border-radius: 12% 65% 19% 34% / 32% 23% 52% 23%;
  background: linear-gradient(153deg, #947348, #e7c177 28%, #fff0be 44%, #b28b4d 52%, #f3d696 79%, #aa854c);
  box-shadow: inset 0 .6px 0 rgba(255,245,202,.8), 0 .7px .5px rgba(83,52,29,.4);
}
.f1 { left: 51%; top: 29%; width: 24%; height: 4.2%; transform: rotate(-32deg); }
.f2 { left: 38%; top: 59%; width: 16%; height: 3%; transform: rotate(17deg); }
.decor-star { left: 60%; top: 29%; width: 20%; height: 14%; }
.decor-star::before, .decor-star::after {
  content: ''; position: absolute; border-radius: 50%;
  background: linear-gradient(135deg,#fff7dc,#dfb97b);
}
.decor-star::before { left: 38%; width: 24%; height: 100%; }
.decor-star::after { top: 40%; height: 20%; width: 100%; }
.decor-line, .line-stroke {
  box-sizing: border-box;
  border-radius: 50%;
  border-bottom: 1px solid rgba(252,235,202,.93);
}
.decor-line { left: 5%; top: 22%; width: 82%; height: 22%; transform: rotate(-22deg); }
.line-french .line-stroke { inset: 0; border: 0; border-radius: 0; }
.line-sweep .line-stroke, .line-cross .line-stroke {
  left: -7%; top: 34%; width: 111%; height: 19%; transform: rotate(-32deg);
}
.line-cross .line-stroke-second { top: 42%; transform: rotate(28deg); }
.line-wave .line-stroke { left: -10%; top: 30%; width: 76%; height: 22%; transform: rotate(-12deg); }
.line-wave .line-stroke::after {
  content: ''; position: absolute; left: 89%; top: 67%; width: 75%; height: 100%; border-radius: 50%;
  border-top: 1px solid rgba(252,235,202,.93);
}
</style>
