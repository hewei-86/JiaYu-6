<template>
  <span class="material-swatch" :class="'material-' + finish" :style="{ '--gel': validHex }" aria-hidden="true"></span>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ hex: String, finish: String })
const validHex = computed(() => /^#[a-f0-9]{6}$/i.test(props.hex) ? props.hex : '#d5bba4')
</script>

<style scoped>
.material-swatch {
  display: inline-block;
  flex: none;
  width: 39px;
  height: 49px;
  border-radius: 45% 45% 32% 32% / 32% 32% 24% 24%;
  background:
    radial-gradient(ellipse 18% 35% at 31% 34%, #fffbd9a6, transparent),
    linear-gradient(128deg, #fff7e541, transparent 42%, #30211b45), var(--gel);
  box-shadow: inset .7px .7px #fff7e58c, inset -.7px -1px #452d2540, 0 2px 4px #43291b27;
}
.material-cat {
  background: linear-gradient(128deg, #30172455 8%, transparent 40%, #f7d9a959 47%, #fff0c8ef 50%, #ffe0a542 54%, transparent 63%, #28182374), var(--gel);
}
.material-matte { background: radial-gradient(ellipse at 33% 17%, #fff6e23c, transparent), var(--gel); }
.material-pearl { background: radial-gradient(ellipse at 67% 64%, #bed3ed80, transparent 63%), radial-gradient(ellipse at 26% 23%, #ffedd7cd, transparent 77%), var(--gel); }
.material-chrome { background: linear-gradient(128deg, #4b454c7d, #ffffffd6 22% 28%, #2e283896 33% 44%, #fff9e2ed 57%, transparent 69%, #3b333969), var(--gel); }
.material-french { background: radial-gradient(ellipse 94% 86% at 50% 101%, transparent 97%, #cab9aa 98.2%, #fff8ef 100%), var(--gel); }
.material-glitter { background: radial-gradient(circle, #fff0b6 0 .45px, transparent 1px) 1px 0 / 5px 8px, radial-gradient(circle, #fffad7 0 .7px, transparent 1.1px) 3px 4px / 10px 7px, var(--gel); }
</style>
