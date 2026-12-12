<script setup lang="ts">
import { onLaunch, onShow, onHide } from '@dcloudio/uni-app'
import { useAppStore, persistState } from './composables/useAppStore'

onHide(() => { persistState() })
// #ifdef H5
if (typeof window !== 'undefined') window.addEventListener('pagehide', persistState)
// #endif
onLaunch(() => {
  const app = useAppStore()
  void app.bootstrapRemote()
})

onShow(() => {
  // Reserved for future session refresh / WeChat login.
})
</script>

<style>
page {
  height: 100%;
  background: #17120f;
  color: #2b211a;
  font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

view,
text,
scroll-view,
image,
input,
textarea {
  box-sizing: border-box;
}

page,
body,
#app {
  margin: 0;
  padding: 0;
  height: 100%;
}

body {
  overflow: hidden;
  background: radial-gradient(ellipse at 75% 5%, #694835 0%, #30231c 55%, #201813 100%);
}

image {
  display: block;
}

text {
  line-height: inherit;
}

/* #ifdef H5 */
* {
  -webkit-tap-highlight-color: transparent;
}
/* #endif */

input,
textarea {
  font-family: inherit;
  border: none;
  outline: none;
  background: transparent;
}

.ui-icon-button {
  margin: 0;
  padding: 0;
  line-height: 1;
  background: transparent;
}

.ui-icon-button::after {
  border: 0;
}

/* #ifdef H5 */
button:focus-visible,
uni-button:focus-visible,
input:focus-visible,
textarea:focus-visible {
  outline: 2px solid #a25f39;
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
/* #endif */

::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

.uni-scroll-view::-webkit-scrollbar,
.uni-scroll-view-content::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

@keyframes screen-in {
  from {
    opacity: 0;
    transform: translateY(7px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes soft-pulse {
  0%,
  100% {
    opacity: 0.55;
    transform: scale(0.94);
  }
  50% {
    opacity: 1;
    transform: scale(1);
  }
}

@keyframes pop-in {
  0% {
    opacity: 0;
    transform: translateY(14px) scale(0.98);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
</style>
