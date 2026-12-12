<template>
  <scroll-view scroll-y class="messages-scroll" :show-scrollbar="false">
    <view class="messages-page">
      <button class="messages-back" @tap="app.closeMessages">‹ 返回我的</button>
      <view class="messages-head">
        <view>
          <text class="messages-kicker">PRIVATE NOTES</text>
          <text class="messages-title">消息</text>
        </view>
        <view v-if="s.conversationsUnread" class="messages-unread-chip">
          {{ s.conversationsUnread }} 条未读
        </view>
      </view>

      <view v-if="s.backendStatus !== 'online'" class="messages-empty">
        <text class="empty-title">连接云端后可以私信作者</text>
        <text class="empty-copy">启动后端服务后，这里会显示你和作者之间的对话。</text>
      </view>

      <view v-else-if="!s.conversations.length" class="messages-empty">
        <text class="empty-title">还没有对话</text>
        <text class="empty-copy">在社区里打开一套作品，点作者头像，就可以关注或私信。</text>
        <view class="empty-action" @tap="app.setTab('community')">
          <text>去社区看看</text>
          <text class="empty-arrow">→</text>
        </view>
      </view>

      <view v-else class="conversation-list">
        <view
          v-for="item in s.conversations"
          :key="item.id"
          class="conversation-item"
          @tap="openConversation(item)"
        >
          <view class="conversation-avatar" :style="{ background: item.peer?.tone || '#9B6C56' }">
            {{ item.peer?.initial || '?' }}
          </view>
          <view class="conversation-copy">
            <view class="conversation-top">
              <text class="conversation-name">{{ item.peer?.name || '未知用户' }}</text>
              <text class="conversation-time">{{ relative(item.lastMessageAt) }}</text>
            </view>
            <view class="conversation-bottom">
              <text class="conversation-preview">{{ item.lastMessage || '开始聊天吧' }}</text>
              <view v-if="item.unreadCount" class="conversation-dot">
                {{ item.unreadCount > 9 ? '9+' : item.unreadCount }}
              </view>
            </view>
          </view>
        </view>
      </view>
    </view>

      <button v-if="s.pages.chats" style="font-size:12px;color:#80593f" @tap="app.loadConversations(true)">加载更多</button>
  </scroll-view>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useAppStore } from '../../composables/useAppStore'
import type { ConversationSummary } from '../../types'

const app = useAppStore()
const s = app.state
let timer: ReturnType<typeof setInterval> | null = null

function relative(iso: string): string {
  if (!iso) return ''
  const value = new Date(iso).getTime()
  if (Number.isNaN(value)) return ''
  const diff = Date.now() - value
  if (diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`
  return `${new Date(value).getMonth() + 1}/${new Date(value).getDate()}`
}

function openConversation(item: ConversationSummary) {
  if (!item.peer) return
  app.openChat(item.peer.id)
}

onMounted(() => {
  void app.loadConversations()
  timer = setInterval(() => {
    void app.loadConversations()
  }, 15000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  timer = null
})
</script>

<style scoped>
.messages-scroll {
  position: absolute;
  inset: 0;
  z-index: 60;
  height: 100%;
  background: #f8f1e7;
}

.messages-back {
  margin: 0 0 14px;
  padding: 0 12px;
  height: 36px;
  border: 1px solid #e2d0be;
  border-radius: 18px;
  color: #77533c;
  background: #fffbf6;
  line-height: 34px;
  font-size: 12px;
}

.messages-page {
  min-height: 100%;
  padding: 22px 18px 28px;
  background:
    radial-gradient(circle at 96% 0%, rgba(232, 214, 195, 0.6), transparent 26%),
    #f8f1e7;
}

.messages-head {
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  justify-content: space-between;
}

.messages-kicker {
  display: block;
  font-family: 'Manrope', sans-serif;
  font-size: 6.5px;
  letter-spacing: 2.2px;
  color: #b18f71;
}

.messages-title {
  display: block;
  margin-top: 5px;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 28px;
  letter-spacing: 3px;
  color: #2b211a;
}

.messages-unread-chip {
  padding: 5px 10px;
  border-radius: 11px;
  background: #2e231c;
  color: #f6e7d6;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
}

.conversation-list {
  margin-top: 18px;
  border-top: 1px solid rgba(109, 81, 57, 0.1);
}

.conversation-item {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 11px;
  padding: 13px 2px;
  border-bottom: 1px solid rgba(109, 81, 57, 0.09);
}

.conversation-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #f9eddd;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 16px;
}

.conversation-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.conversation-top,
.conversation-bottom {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.conversation-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 11.5px;
  color: #3f2e22;
}

.conversation-time {
  font-family: 'Manrope', 'Noto Sans SC', sans-serif;
  font-size: 6px;
  color: #b09984;
}

.conversation-preview {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #9c8470;
}

.conversation-dot {
  min-width: 15px;
  height: 15px;
  padding: 0 4px;
  border-radius: 8px;
  background: #a8503f;
  color: #fff4ea;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.messages-empty {
  margin-top: 40px;
  padding: 26px 18px;
  border: 1px dashed rgba(127, 96, 68, 0.24);
  border-radius: 18px;
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.empty-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 12px;
  color: #4c3829;
}

.empty-copy {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  line-height: 1.8;
  color: #a08973;
}

.empty-action {
  margin-top: 8px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 7px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #8a6440;
}

.empty-arrow {
  font-family: Georgia, serif;
  font-size: 13px;
}

.messages-page {
  padding: calc(22px + env(safe-area-inset-top)) var(--app-gutter, 18px) 26px;
}

.conversation-item {
  min-height: 68px;
}

.conversation-time,
.empty-copy {
  color: var(--app-muted, #735b48);
}

.conversation-preview,
.empty-copy {
  font-size: 13px;
  line-height: 1.5;
}

.messages-empty {
  border: 1px solid var(--app-line, #e6d8ca);
}

.messages-empty .empty-action {
  min-height: 44px;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .conversation-list,
  .messages-empty {
    max-width: 720px;
    margin-inline: auto;
  }
}
/* #endif */
</style>
