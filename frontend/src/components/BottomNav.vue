<template>
  <view class="bottom-nav" :class="{ covered }" role="navigation" aria-label="主导航">
    <view class="app-brand">
      <text class="app-brand-name">甲语</text>
      <text class="app-brand-label">NAILTALE</text>
    </view>
    <view class="nav-inner">
      <button
        v-for="item in items"
        :key="item.key"
        class="nav-item"
        :class="{ active: active === item.key, 'nav-ai': item.key === 'ai' }"
        :aria-current="active === item.key ? 'page' : undefined"
        :aria-label="item.key === 'profile' && unread ? `我的，${unread} 条未读消息` : item.label"
        :disabled="covered"
        hover-class="none"
        @tap="$emit('change', item.key)"
      >
        <view class="nav-icon-wrap" :class="{ 'ai-halo': item.key === 'ai' && active === 'ai' }">
          <view v-if="item.key === 'nearby'" class="nav-icon icon-pin">
            <view class="pin-ring"></view>
            <view class="pin-dot"></view>
          </view>

          <view v-else-if="item.key === 'community'" class="nav-icon icon-community">
            <view class="circle circle-a"></view>
            <view class="circle circle-b"></view>
          </view>

          <text v-else-if="item.key === 'ai'" class="nav-ai-star">✦</text>

          <view v-else-if="item.key === 'studio'" class="nav-icon icon-palette">
            <view class="palette-dot d1"></view>
            <view class="palette-dot d2"></view>
            <view class="palette-dot d3"></view>
            <view class="palette-hole"></view>
          </view>

          <view v-else class="nav-icon icon-profile">
            <view class="profile-head"></view>
            <view class="profile-body"></view>
            <view v-if="unread" class="nav-unread-dot" aria-hidden="true"></view>
          </view>
        </view>
        <text class="nav-label">{{ item.label }}</text>
        <view v-if="active === item.key" class="active-dot"></view>
      </button>
    </view>
  </view>
</template>

<script setup lang="ts">
import type { TabKey } from '../types'

defineProps<{ active: TabKey; unread?: number; covered?: boolean }>()
defineEmits<{ (event: 'change', tab: TabKey): void }>()

const items: Array<{ key: TabKey; label: string }> = [
  { key: 'community', label: '社区' },
  { key: 'studio', label: '创作' },
  { key: 'ai', label: 'AI' },
  { key: 'nearby', label: '附近' },
  { key: 'profile', label: '我的' },
]
</script>

<style scoped>
.bottom-nav {
  flex: none;
  position: relative;
  z-index: 40;
  padding: 5px 6px calc(5px + env(safe-area-inset-bottom));
  background: var(--app-paper, #fbf6ee);
  border-top: 1px solid var(--app-line, #e6d8ca);
  box-shadow: 0 -8px 24px rgba(67, 45, 30, 0.04);
}

.app-brand {
  display: none;
}

.bottom-nav.covered {
  display: none;
}

.nav-inner {
  display: flex;
  flex-direction: row;
  align-items: stretch;
  justify-content: space-around;
  height: 53px;
}

.nav-item {
  position: relative;
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0 2px;
  border: 1px solid transparent;
  border-radius: 13px;
  background: transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: #725d4d;
  transition: background 150ms ease, color 150ms ease;
}

.nav-item::after {
  border: 0;
}

.nav-item:active,
.nav-item.active {
  background: #efe3d4;
}

.nav-item.active {
  color: #553523;
  font-weight: 600;
}

.nav-item.nav-ai {
  color: #725d4d;
}

.nav-item.nav-ai.active {
  color: #7e5b35;
}

.nav-icon-wrap {
  width: 24px;
  height: 23px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.ai-halo {
  width: 27px;
  height: 27px;
  border-radius: 50%;
  background: rgba(202, 165, 112, 0.16);
  box-shadow: 0 0 0 1px rgba(181, 139, 84, 0.16);
}

.nav-icon {
  position: relative;
  width: 19px;
  height: 19px;
}

.icon-mirror {
  width: 14px;
  height: 19px;
  border: 1.4px solid currentColor;
  border-radius: 47% 47% 39% 39% / 39% 39% 48% 48%;
  transform: rotate(-2deg);
}

.icon-pin {
  width: 17px;
  height: 20px;
  border: 1.3px solid currentColor;
  border-radius: 50% 50% 50% 5px;
  transform: rotate(-45deg);
}

.pin-ring {
  position: absolute;
  left: 5px;
  top: 5px;
  width: 5px;
  height: 5px;
  border: 1.2px solid currentColor;
  border-radius: 50%;
}

.pin-dot {
  position: absolute;
  left: 7px;
  top: 7px;
  width: 1.8px;
  height: 1.8px;
  border-radius: 50%;
  background: currentColor;
}

.mirror-shine {
  position: absolute;
  left: 3px;
  top: 3px;
  width: 3px;
  height: 7px;
  border-radius: 3px;
  background: currentColor;
  opacity: 0.28;
  transform: rotate(-15deg);
}

.icon-community .circle {
  position: absolute;
  width: 12px;
  height: 12px;
  border: 1.3px solid currentColor;
  border-radius: 50%;
}

.circle-a {
  left: 1px;
  top: 4px;
}

.circle-b {
  right: 0;
  top: 1px;
  opacity: 0.65;
}

.icon-palette {
  width: 18px;
  height: 17px;
  border: 1.3px solid currentColor;
  border-radius: 50% 50% 48% 48%;
}

.palette-dot {
  position: absolute;
  width: 2.6px;
  height: 2.6px;
  border-radius: 50%;
  background: currentColor;
}

.d1 {
  left: 4px;
  top: 5px;
}

.d2 {
  left: 8px;
  top: 10px;
}

.d3 {
  left: 12px;
  top: 5px;
  opacity: 0.6;
}

.palette-hole {
  position: absolute;
  right: 2px;
  bottom: 2px;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--paper, #f9f2e8);
  border: 1px solid currentColor;
}

.nav-unread-dot {
  position: absolute;
  top: -1px;
  right: -4px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #a8503f;
}

.icon-profile .profile-head {
  position: absolute;
  left: 6px;
  top: 0;
  width: 7px;
  height: 7px;
  border: 1.3px solid currentColor;
  border-radius: 50%;
}

.icon-profile .profile-body {
  position: absolute;
  left: 2px;
  bottom: 0;
  width: 15px;
  height: 8px;
  border: 1.3px solid currentColor;
  border-bottom: none;
  border-radius: 9px 9px 0 0;
}

.nav-ai-star {
  font-family: Georgia, serif;
  font-size: 22px;
  line-height: 1;
  color: #b18858;
  text-shadow: 0 1px 8px rgba(196, 154, 101, 0.34);
}

.nav-ai.active .nav-ai-star {
  color: #8e6235;
}

.nav-label {
  font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 11px;
  line-height: 1;
  letter-spacing: 0.2px;
  white-space: nowrap;
}

.active-dot {
  position: absolute;
  bottom: 3px;
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #b08254;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .bottom-nav,
  .bottom-nav.covered {
    display: block;
    width: 184px;
    overflow-y: auto;
    padding: 18px 10px;
    border: 1px solid rgba(219, 187, 153, 0.18);
    border-radius: 23px;
    background: rgba(37, 27, 21, 0.86);
    box-shadow: none;
  }

  .app-brand {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 10px 16px 23px;
    margin-bottom: 13px;
    border-bottom: 1px solid rgba(230, 207, 181, 0.17);
  }

  .app-brand-name {
    color: #fff3e4;
    font-family: 'Noto Serif SC', 'Songti SC', serif;
    font-size: 28px;
    letter-spacing: 0.17em;
  }

  .app-brand-label {
    color: #d7b08a;
    font-size: 10px;
    letter-spacing: 0.24em;
  }

  .nav-inner {
    height: auto;
    flex-direction: column;
    gap: 5px;
  }

  .nav-item,
  .nav-item.nav-ai {
    flex: none;
    width: 100%;
    min-height: 47px;
    padding: 0 14px;
    flex-direction: row;
    justify-content: flex-start;
    gap: 13px;
    text-align: left;
    color: #d6bcaa;
  }

  .nav-item:hover,
  .nav-item:active {
    background: rgba(255, 242, 225, 0.08);
    color: #fff3e4;
  }

  .nav-item.active,
  .nav-item.nav-ai.active {
    color: #fff3e4;
    border-color: rgba(223, 179, 137, 0.22);
    background: rgba(223, 179, 137, 0.15);
  }

  .nav-label {
    font-size: 14px;
  }

  .active-dot {
    right: 13px;
    bottom: auto;
    width: 5px;
    height: 5px;
    background: #dfb389;
  }
}
/* #endif */
</style>
