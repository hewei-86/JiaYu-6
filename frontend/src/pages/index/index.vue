<template>
  <view v-if="app.session.status === 'ready'" class="app-shell">
    <BottomNav :active="s.activeTab" :unread="s.conversationsUnread" :covered="hasOverlay" @change="app.setTab" />

    <view class="app-screen">
      <view class="app-main">
        <NearbyView v-if="s.activeTab === 'nearby'" :page-visible="pageVisible" />
        <CommunityView v-else-if="s.activeTab === 'community'" />
        <AiView v-else-if="s.activeTab === 'ai'" />
        <StudioView v-else-if="s.activeTab === 'studio'" />
        <ProfileView v-else />
      </view>

      <PostDetailView v-if="s.postDetailId" v-show="!s.aiTryOnOpen" />
      <PublishSheet v-if="s.publishOpen" />
      <DesignResultSheet v-if="s.designResultOpen" />
      <AiTryOnSheet v-if="s.aiTryOnOpen" :design="s.aiTryOnLook" :initial-job-id="s.aiTryOnJobId" />
      <MessagesView v-if="s.messagesOpen" />
      <AuthorView v-if="s.authorProfile || s.authorLoading" />
      <ChatView v-if="s.chatOpen" />
      <MembershipSheet v-if="s.membershipOpen" @close="app.closeMembership" />

      <view v-if="s.toast.visible" class="toast" :class="{ 'above-actions': hasOverlay }" role="status">
        <view class="toast-dot"></view>
        <text>{{ s.toast.text }}</text>
      </view>
    </view>
  </view>
  <LoginView v-else />
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { onHide, onShow } from '@dcloudio/uni-app'
import BottomNav from '../../components/BottomNav.vue'
import LoginView from '../../components/views/LoginView.vue'
import NearbyView from '../../components/views/NearbyView.vue'
import CommunityView from '../../components/views/CommunityView.vue'
import AiView from '../../components/views/AiView.vue'
import StudioView from '../../components/views/StudioView.vue'
import ProfileView from '../../components/views/ProfileView.vue'
import MessagesView from '../../components/views/MessagesView.vue'
import PostDetailView from '../../components/views/PostDetailView.vue'
import PublishSheet from '../../components/views/PublishSheet.vue'
import DesignResultSheet from '../../components/views/DesignResultSheet.vue'
import AiTryOnSheet from '../../components/views/AiTryOnSheet.vue'
import AuthorView from '../../components/views/AuthorView.vue'
import ChatView from '../../components/views/ChatView.vue'
import MembershipSheet from '../../components/views/MembershipSheet.vue'
import { useAppStore } from '../../composables/useAppStore'

const app = useAppStore()
const s = app.state
const pageVisible = ref(true)
// #ifdef H5
watch(() => app.session.status, status => {
  if (status === 'ready' && new URLSearchParams(window.location.search).get('alipay_return') === '1') {
    app.openMembership()
  }
}, { immediate: true })
// #endif
onShow(() => { pageVisible.value = true })
onHide(() => { pageVisible.value = false })
const hasOverlay = computed(() => Boolean(
  s.postDetailId || s.publishOpen || s.designResultOpen || s.aiTryOnOpen || s.messagesOpen ||
    s.authorProfile || s.authorLoading || s.chatOpen || s.membershipOpen
))
</script>

<style scoped>
.app-shell {
  --app-paper: #fbf6ee;
  --app-bg: #f8f1e7;
  --app-ink: #2c211a;
  --app-muted: #735b48;
  --app-accent: #895432;
  --app-line: rgba(101, 73, 50, 0.16);
  --app-gutter: 18px;
  width: 100%;
  height: 100vh;
  height: 100dvh;
  display: flex;
  flex-direction: column-reverse;
  overflow: hidden;
  background: var(--app-bg);
  color: var(--app-ink);
}

.app-screen,
.app-main {
  position: relative;
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.app-screen {
  background: var(--app-bg);
  display: flex;
  flex-direction: column;
}

.toast {
  position: absolute;
  z-index: 150;
  left: 50%;
  bottom: calc(16px + env(safe-area-inset-bottom));
  transform: translateX(-50%);
  width: max-content;
  max-width: calc(100% - 32px);
  padding: 10px 15px;
  border-radius: 18px;
  background: rgba(38, 28, 22, 0.96);
  box-shadow: 0 8px 24px rgba(28, 18, 12, 0.2);
  display: flex;
  align-items: center;
  gap: 8px;
  animation: fade-in 150ms ease-out;
  pointer-events: none;
}

.toast text {
  font-size: 13px;
  line-height: 1.45;
  color: #fff6ec;
  overflow-wrap: anywhere;
}

.toast.above-actions {
  bottom: calc(72px + env(safe-area-inset-bottom));
}

.toast-dot {
  width: 6px;
  height: 6px;
  flex: none;
  border-radius: 50%;
  background: #ddb78d;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .app-shell {
    --app-gutter: 28px;
    flex-direction: row;
    gap: 20px;
    max-width: 1360px;
    margin: 0 auto;
    padding: 20px 24px;
    background: transparent;
  }

  .app-screen {
    border: 1px solid rgba(255, 250, 242, 0.64);
    border-radius: 26px;
    box-shadow: 0 18px 52px rgba(52, 32, 21, 0.18);
  }
}
/* #endif */
</style>
