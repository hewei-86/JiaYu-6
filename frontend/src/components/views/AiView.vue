<template>
  <view class="ai-screen">
    <view class="ai-header">
      <view class="ai-brand">
        <view class="ai-symbol">✦</view>
        <view class="ai-brand-copy">
          <text class="ai-name">甲语 AI</text>
          <text class="ai-sub">YOUR NAIL CONCIERGE</text>
        </view>
      </view>
      <view class="ai-header-actions">
        <view class="ai-icon-button" @tap="toggleHistory">
          <view class="history-icon">
            <view class="history-dot"></view>
            <view class="history-line l1"></view>
            <view class="history-line l2"></view>
          </view>
        </view>
        <view class="ai-new-button" @tap="startNewChat">
          <text>＋</text>
          <text class="new-label">新对话</text>
        </view>
      </view>
    </view>

    <scroll-view
      scroll-y
      class="ai-scroll"
      :show-scrollbar="false"
      :scroll-into-view="scrollAnchor"
      :scroll-with-animation="true"
    >
      <view v-if="!activeThread" class="ai-welcome">
        <view class="welcome-glow"></view>
        <view class="welcome-kicker-row">
          <view class="welcome-line"></view>
          <text class="welcome-kicker">TALK TO YOUR NAILS</text>
        </view>
        <text class="welcome-title">你的指尖，</text>
        <text class="welcome-title welcome-italic">适合什么？</text>
        <text class="welcome-copy">
          告诉我你的肤色、甲长和今天的场景。
          我会从社区里真实发布的作品中，替你找一套更像你的。
        </text>

        <view class="knowledge-card">
          <view class="knowledge-top">
            <view class="knowledge-dot"></view>
            <text>社区知识库</text>
            <text class="knowledge-status">{{ s.backendStatus === 'online' ? '云端检索' : '本地演示' }}</text>
          </view>
          <view class="knowledge-bottom">
            <text class="knowledge-number">{{ postCount }}</text>
            <text class="knowledge-label">套公开作品可供检索</text>
          </view>
        </view>

        <text class="prompt-heading">可以这样开始</text>
        <view class="prompt-grid">
          <view
            v-for="(prompt, index) in prompts"
            :key="prompt"
            class="prompt-card"
            @tap="sendPrompt(prompt)"
          >
            <text class="prompt-index">0{{ index + 1 }}</text>
            <text class="prompt-text">{{ prompt }}</text>
            <text class="prompt-arrow">↗</text>
          </view>
        </view>

        <view class="welcome-note">
          <view class="note-line"></view>
          <text>内容来自社区公开作品，AI 建议仅供参考。</text>
        </view>
      </view>

      <view v-else class="chat-body">
        <view class="chat-date">
          <view class="chat-date-line"></view>
          <text>{{ threadDate }}</text>
          <view class="chat-date-line"></view>
        </view>

        <text v-if="s.assistantDetailStatus === 'loading'" class="history-status">正在加载对话…</text>
        <view v-else-if="s.assistantDetailStatus === 'error'" class="history-status">
          <text>对话同步失败</text>
          <text class="history-retry" @tap="app.openAssistantThread(activeThread.id)">重试</text>
        </view>

        <view v-for="message in activeThread.messages" :key="message.id" class="message-block">
          <view v-if="message.role === 'user'" class="user-message-row">
            <view class="user-bubble">
              <text>{{ message.content }}</text>
            </view>
            <view class="chat-avatar user-avatar">{{ app.user.initial }}</view>
          </view>

          <view v-else class="assistant-message-row">
            <view class="chat-avatar ai-avatar">✦</view>
            <view class="assistant-message">
              <text class="assistant-text">{{ message.content }}</text>

              <view v-if="message.cards?.length" class="recommendations">
                <scroll-view scroll-x class="recommend-scroll" :show-scrollbar="false">
                  <view class="recommend-row">
                    <view
                      v-for="card in message.cards"
                      :key="card.postId"
                      class="recommend-card"
                      @tap="openCardPost(card.postId)"
                    >
                      <view class="recommend-art">
                        <image
                          v-if="cardCover(card.postId)"
                          class="recommend-cover"
                          :src="cardCover(card.postId)"
                          mode="aspectFill"
                        />
                        <text v-else class="recommend-cover-empty">暂无封面</text>
                      </view>
                      <view class="recommend-info">
                        <view class="recommend-topline">
                          <text class="recommend-title">{{ cardPost(card.postId)?.title || '社区作品' }}</text>
                          <text class="recommend-arrow">↗</text>
                        </view>
                        <text v-if="cardPost(card.postId)" class="recommend-author">@{{ cardPost(card.postId)?.author.name }}</text>
                        <text class="recommend-reason">{{ card.reason }}</text>
                        <view class="recommend-actions">
                          <view v-if="cardPost(card.postId)" class="tryon-pill" @tap.stop="tryOnCard(card.postId)">AI 试戴</view>
                          <view v-if="cardPost(card.postId)" class="tryon-pill" @tap.stop="createFromCard(card.postId)">用这套创作</view>
                          <text class="look-link">{{ openingPostId === card.postId ? '正在打开…' : '看原帖' }}</text>
                        </view>
                      </view>
                    </view>
                  </view>
                </scroll-view>
              </view>

              <view v-if="message.id === latestAssistantMessageId && message.cards?.length && message.followups?.length" class="followup-row">
                <view
                  v-for="followup in message.followups"
                  :key="followup"
                  class="followup-chip"
                  @tap="sendPrompt(followup)"
                >
                  <text>{{ followup }}</text>
                </view>
              </view>

              <view class="message-source">
                <text class="source-star">✦</text>
                <text>{{ message.cards?.length ? `参考 ${message.cards.length} 套公开社区作品 · ` : '' }}AI 建议仅供参考</text>
              </view>
            </view>
          </view>
        </view>

        <view v-if="s.assistantSendingThreadId === activeThread.id" class="assistant-message-row typing-row">
          <view class="chat-avatar ai-avatar typing-avatar">✦</view>
          <text v-if="s.assistantPreview" class="stream-preview">{{ s.assistantPreview }}</text>
          <view v-else class="typing-bubble">
            <view class="typing-dot"></view>
            <view class="typing-dot delay-one"></view>
            <view class="typing-dot delay-two"></view>
            <text>正在翻阅社区里的作品…</text>
          </view>
        </view>
        <view id="chat-bottom" class="chat-bottom-anchor"></view>
      </view>
    </scroll-view>

    <view class="ai-composer-wrap">
      <view class="ai-composer">
        <input
          v-model="draft"
          class="ai-input"
          type="text"
          :disabled="sendingUnavailable"
          placeholder="问问 AI：黄皮适合什么秋冬色？"
          placeholder-class="ai-placeholder"
          confirm-type="send"
          @confirm="sendDraft"
        />
        <view class="ai-send" :class="{ active: draft.trim() && !sendingUnavailable }" @tap="sendDraft">
          <text>↑</text>
        </view>
      </view>
      <text class="composer-note">仅支持文字对话 · 不接收图片</text>
    </view>

    <view v-if="historyOpen" class="history-overlay" @tap="historyOpen = false">
      <view class="history-sheet" @tap.stop>
        <view class="sheet-handle"></view>
        <view class="history-head">
          <text class="history-title">对话记录</text>
          <text class="history-close" @tap="historyOpen = false">×</text>
        </view>
        <text v-if="s.assistantHistoryStatus === 'loading'" class="history-status">正在同步对话记录…</text>
        <view v-else-if="s.assistantHistoryStatus === 'error'" class="history-status">
          <text>历史同步失败</text>
          <text class="history-retry" @tap="app.loadAssistantHistory()">重试</text>
        </view>

      <button v-if="s.pages.threads" style="font-size:12px;color:#80593f" @tap="app.loadAssistantHistory(false,true)">加载更多</button>
      <view v-if="s.threads.length" class="history-list">
          <view
            v-for="thread in s.threads"
            :key="thread.id"
            class="history-item"
            :class="{ active: thread.id === s.activeThreadId }"
            @tap="openThread(thread.id)"
          >
            <view class="history-item-icon">✦</view>
            <view class="history-item-copy">
              <text class="history-item-title">{{ thread.title }}</text>
              <text class="history-item-meta">{{ Math.max(thread.messageCount ?? 0, thread.messages.length) }} 条消息 · {{ formatDate(thread.updatedAt ?? thread.createdAt) }}</text>
            </view>
            <text class="history-item-arrow">›</text>
            <button
              class="history-delete"
              :disabled="Boolean(s.deletingAssistantThreadId)"
              :aria-label="`删除对话 ${thread.title}`"
              @tap.stop="confirmDeleteThread(thread.id, thread.title)"
            >{{ s.deletingAssistantThreadId === thread.id ? '删除中…' : '删除' }}</button>
          </view>
        </view>
        <view v-else-if="s.assistantHistoryStatus === 'ready'" class="history-empty">
          <text>还没有对话记录。</text>
          <text class="history-empty-sub">从一句“想做什么风格”开始吧。</text>
        </view>
        <view class="history-footer" @tap="startNewChat">
          <text>开始一段新对话</text>
          <text>＋</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useAppStore } from '../../composables/useAppStore'

const app = useAppStore()
const s = app.state
const draft = ref('')
const historyOpen = ref(false)
const openingPostId = ref('')
const scrollAnchor = ref('')
const activeThread = computed(() => app.activeThread.value)
const latestAssistantMessageId = computed(() => [...(activeThread.value?.messages ?? [])].reverse()
  .find((message) => message.role === 'assistant')?.id)
const sendingUnavailable = computed(() => s.aiTyping || s.assistantDetailStatus === 'loading'
  || (s.deletingAssistantThreadId !== null && s.deletingAssistantThreadId === s.activeThreadId)
  || (s.assistantDetailStatus === 'error' && !activeThread.value?.messages.length))
const prompts = app.aiOpeners.slice(0, 4)
const postCount = computed(() => app.allPosts.value.length)

const threadDate = computed(() => {
  const created = activeThread.value?.createdAt
  if (!created) return '今天'
  const date = new Date(created)
  return `${date.getMonth() + 1} 月 ${date.getDate()} 日`
})

function sendDraft() {
  const text = draft.value.trim()
  if (!text || sendingUnavailable.value) return
  app.sendAssistantMessage(text)
  draft.value = ''
  scrollToBottom()
}

function sendPrompt(prompt: string) {
  if (sendingUnavailable.value) return
  app.sendAssistantMessage(prompt)
  historyOpen.value = false
  scrollToBottom()
}

function scrollToBottom() {
  nextTick(() => {
    scrollAnchor.value = ''
    setTimeout(() => {
      scrollAnchor.value = 'chat-bottom'
    }, 40)
  })
}

watch(
  () => activeThread.value?.messages.length,
  () => scrollToBottom(),
)

watch(
  () => s.backendStatus === 'online'
    ? activeThread.value?.messages.flatMap((message) => message.cards?.map((card) => card.postId) ?? [])
    : undefined,
  (postIds) => { if (postIds?.length) app.loadAssistantCardPosts(postIds) },
  { immediate: true },
)

async function openCardPost(postId: string) {
  if (openingPostId.value) return
  historyOpen.value = false
  openingPostId.value = postId
  try {
    await app.openLinkedPost(postId)
  } finally {
    openingPostId.value = ''
  }
}

function cardPost(postId: string) {
  return app.getPost(postId)
}

function cardCover(postId: string) {
  const post = cardPost(postId)
  return post?.coverUrl || post?.images?.[0]
}

function tryOnCard(postId: string) {
  const post = app.getPost(postId)
  if (post) app.openPostTryOn(post)
}

function createFromCard(postId: string) {
  const post = app.getPost(postId)
  if (post) app.createFromPost(post)
}

function toggleHistory() {
  historyOpen.value = !historyOpen.value
  if (historyOpen.value && s.assistantHistoryStatus !== 'error') void app.loadAssistantHistory()
}

function openThread(threadId: string) {
  if (s.deletingAssistantThreadId === threadId) return
  app.openAssistantThread(threadId)
  historyOpen.value = false
  scrollToBottom()
}

async function confirmDeleteThread(threadId: string, title: string) {
  if (s.deletingAssistantThreadId) return
  if (s.assistantSendingThreadId === threadId) {
    app.showToast('请等这一轮回复结束再删除')
    return
  }
  const { confirm } = await uni.showModal({
    title: '删除对话',
    content: `删除「${title}」及其中的历史消息？`,
    confirmText: '删除',
    confirmColor: '#9b3d34',
  })
  if (!confirm) return
  const wasActive = s.activeThreadId === threadId
  await app.deleteAssistantThread(threadId)
  if (wasActive && !s.activeThreadId && !s.threads.some((thread) => thread.id === threadId)) draft.value = ''
}

function startNewChat() {
  app.newAssistantThread()
  historyOpen.value = false
  draft.value = ''
}

function formatDate(timestamp: number) {
  const date = new Date(timestamp)
  return `${date.getMonth() + 1}/${date.getDate()}`
}
</script>

<style scoped>
.ai-screen {
  position: relative;
  height: 100%;
  background:
    radial-gradient(circle at 94% 2%, rgba(230, 212, 194, 0.6), transparent 24%),
    #f8f1e7;
  display: flex;
  flex-direction: column;
}

.ai-header {
  flex: none;
  height: 61px;
  padding: 10px 18px 8px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid rgba(102, 74, 53, 0.08);
}

.ai-brand {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
}

.ai-symbol {
  width: 31px;
  height: 31px;
  border-radius: 50%;
  background: #2f241d;
  color: #e4c898;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, serif;
  font-size: 16px;
  box-shadow: 0 4px 10px rgba(55, 37, 24, 0.14);
}

.ai-brand-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.ai-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 15px;
  letter-spacing: 1.4px;
  color: #34261d;
}

.ai-sub {
  font-family: 'Manrope', sans-serif;
  font-size: 5.5px;
  letter-spacing: 1.8px;
  color: #b09276;
}

.ai-header-actions {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 7px;
}

.ai-icon-button {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid rgba(106, 78, 56, 0.15);
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 250, 243, 0.5);
}

.history-icon {
  position: relative;
  width: 14px;
  height: 14px;
  border: 1.2px solid #806550;
  border-radius: 50%;
}

.history-dot {
  position: absolute;
  left: 6px;
  top: 3px;
  width: 1.2px;
  height: 4px;
  background: #806550;
  transform-origin: bottom;
  transform: rotate(20deg);
}

.history-line {
  position: absolute;
  left: 5.4px;
  top: 6px;
  width: 4px;
  height: 1px;
  background: #806550;
  transform-origin: left;
}

.l1 {
  transform: rotate(25deg);
}

.l2 {
  display: none;
}

.ai-new-button {
  height: 30px;
  padding: 0 11px;
  border-radius: 15px;
  background: #2f241d;
  color: #f7ebdd;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 4px;
  font-family: 'Manrope', sans-serif;
  font-size: 13px;
}

.new-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  letter-spacing: 0.4px;
}

.ai-scroll {
  flex: 1;
  min-height: 0;
}

.ai-welcome {
  position: relative;
  min-height: 100%;
  padding: 28px 20px 20px;
  overflow: hidden;
}

.welcome-glow {
  position: absolute;
  width: 290px;
  height: 290px;
  right: -110px;
  top: -94px;
  border-radius: 50%;
  background: rgba(255, 252, 246, 0.45);
  filter: blur(2px);
  pointer-events: none;
}

.welcome-kicker-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.welcome-line {
  width: 18px;
  height: 1px;
  background: #b58b5e;
}

.welcome-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 6px;
  letter-spacing: 2px;
  color: #b09072;
}

.welcome-title {
  position: relative;
  display: block;
  margin-top: 9px;
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 34px;
  font-weight: 400;
  line-height: 1.3;
  letter-spacing: 1.5px;
  color: #2b211a;
}

.welcome-italic {
  color: #b48659;
}

.welcome-copy {
  position: relative;
  display: block;
  max-width: 310px;
  margin-top: 13px;
  font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 10px;
  line-height: 1.95;
  letter-spacing: 0.15px;
  color: #967e6a;
}

.knowledge-card {
  position: relative;
  margin-top: 23px;
  padding: 13px 14px 12px;
  border-radius: 17px;
  background: rgba(250, 243, 234, 0.76);
  border: 1px solid rgba(113, 83, 58, 0.12);
}

.knowledge-top {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 6px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #8a705a;
}

.knowledge-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #a87b4d;
}

.knowledge-status {
  margin-left: auto;
  font-size: 7px;
  color: #b09174;
}

.knowledge-bottom {
  display: flex;
  flex-direction: row;
  align-items: baseline;
  gap: 7px;
  margin-top: 6px;
}

.knowledge-number {
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 24px;
  line-height: 1;
  color: #59402e;
}

.knowledge-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #a58b74;
}

.prompt-heading {
  display: block;
  margin-top: 25px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  font-weight: 600;
  letter-spacing: 1.2px;
  color: #684f3b;
}

.prompt-grid {
  margin-top: 9px;
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  gap: 8px;
}

.prompt-card {
  position: relative;
  flex: 0 0 calc(50% - 4px);
  min-height: 75px;
  padding: 11px 12px 10px;
  border-radius: 15px;
  background: rgba(237, 225, 212, 0.6);
  border: 1px solid rgba(119, 87, 61, 0.08);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.prompt-index {
  font-family: 'Manrope', sans-serif;
  font-size: 6px;
  letter-spacing: 1px;
  color: #b39374;
}

.prompt-text {
  max-width: 125px;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 12px;
  line-height: 1.45;
  letter-spacing: 0.4px;
  color: #4a3729;
}

.prompt-arrow {
  position: absolute;
  right: 11px;
  bottom: 10px;
  font-family: Georgia, serif;
  font-size: 12px;
  color: #a77a4e;
}

.welcome-note {
  margin-top: 23px;
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 8px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  line-height: 1.6;
  color: #b09781;
}

.note-line {
  width: 10px;
  height: 1px;
  margin-top: 5px;
  flex: none;
  background: #bfa588;
}

.chat-body {
  padding: 18px 16px 12px;
}

.chat-date {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 9px;
  margin-bottom: 19px;
}

.chat-date-line {
  width: 22px;
  height: 1px;
  background: rgba(135, 102, 74, 0.15);
}

.chat-date text {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  letter-spacing: 1px;
  color: #b19a85;
}

.message-block {
  display: flex;
  flex-direction: column;
  gap: 17px;
  margin-bottom: 17px;
}

.user-message-row {
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  justify-content: flex-end;
  gap: 7px;
}

.user-bubble {
  max-width: 260px;
  padding: 11px 14px;
  border-radius: 17px 18px 4px 18px;
  background: #2e231c;
  color: #f6eadc;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  line-height: 1.65;
  letter-spacing: 0.15px;
  box-shadow: 0 6px 14px rgba(57, 37, 24, 0.1);
}

.chat-avatar {
  flex: none;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 9px;
}

.user-avatar {
  background: rgba(230, 214, 196, 0.9);
  color: #715642;
}

.assistant-message-row {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 8px;
}

.ai-avatar {
  margin-top: 2px;
  background: #2f241d;
  color: #e5c99a;
  font-family: Georgia, serif;
  font-size: 13px;
  box-shadow: 0 4px 9px rgba(56, 38, 25, 0.12);
}

.assistant-message {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.assistant-text {
  font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 10px;
  line-height: 1.9;
  letter-spacing: 0.15px;
  color: #5f4a39;
}

.recommendations {
  margin-top: 13px;
  margin-right: -16px;
}

.recommend-scroll {
  width: 100%;
  white-space: nowrap;
}

.recommend-row {
  display: inline-flex;
  flex-direction: row;
  gap: 9px;
  padding-right: 16px;
}

.recommend-card {
  width: 238px;
  flex: none;
  display: flex;
  flex-direction: row;
  border-radius: 16px;
  overflow: hidden;
  background: rgba(252, 247, 239, 0.8);
  border: 1px solid rgba(113, 84, 59, 0.1);
}

.recommend-art {
  position: relative;
  width: 82px;
  flex: none;
  min-height: 152px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f2e8dc;
}

.recommend-cover {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.recommend-cover-empty {
  font-size: 11px;
  color: #775b47;
}

.recommend-info {
  flex: 1;
  min-width: 0;
  padding: 10px 10px 9px;
  display: flex;
  flex-direction: column;
}

.recommend-topline {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}

.recommend-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 12px;
  color: #3d2d22;
  letter-spacing: 0.5px;
}

.recommend-arrow {
  font-family: Georgia, serif;
  font-size: 11px;
  color: #a77a4e;
}

.recommend-author {
  margin-top: 2px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  color: #a68b74;
}

.recommend-reason {
  display: block;
  margin-top: 9px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.8px;
  line-height: 1.65;
  color: #876e5a;
  white-space: normal;
}

.recommend-actions {
  margin-top: auto;
  padding-top: 9px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}

.tryon-pill {
  height: 23px;
  padding: 0 9px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  background: #2f241d;
  color: #f7ebdd;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
}

.look-link {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #895432;
}

.followup-row {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 13px;
}

.followup-chip {
  min-height: 26px;
  padding: 0 10px;
  border-radius: 13px;
  background: rgba(237, 225, 211, 0.7);
  border: 1px solid rgba(111, 82, 57, 0.08);
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #866e58;
}

.message-source {
  margin-top: 10px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.2px;
  color: #b19a85;
}

.source-star {
  font-family: Georgia, serif;
  color: #ba9265;
  font-size: 8px;
}

.typing-row {
  margin-bottom: 8px;
}

.typing-avatar {
  animation: soft-pulse 1.6s ease-in-out infinite;
}

.stream-preview { max-width:80%; padding:12px; line-height:1.65; white-space:pre-wrap; overflow-wrap:anywhere; background:#fffaf4; border-radius:16px; }
.typing-bubble {
  display: inline-flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  height: 32px;
  padding: 0 12px;
  border-radius: 16px;
  background: rgba(238, 227, 214, 0.72);
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #9c826b;
}

.typing-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #a9835f;
  animation: soft-pulse 1.4s ease-in-out infinite;
}

.delay-one {
  animation-delay: 0.18s;
}

.delay-two {
  animation-delay: 0.36s;
}

.chat-bottom-anchor {
  height: 2px;
}

.ai-composer-wrap {
  flex: none;
  padding: 8px 16px 10px;
  border-top: 1px solid rgba(106, 78, 56, 0.08);
  background: rgba(249, 242, 232, 0.95);
}

.ai-composer {
  height: 43px;
  padding: 0 7px 0 14px;
  border-radius: 22px;
  background: rgba(255, 250, 243, 0.72);
  border: 1px solid rgba(103, 76, 54, 0.17);
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.ai-input {
  flex: 1;
  height: 43px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #4f3b2d;
}

.ai-placeholder {
  font-size: 9.5px;
  color: #af9781;
}

.ai-send {
  width: 31px;
  height: 31px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e5d7c7;
  color: #ac947e;
  transition: background 160ms ease, color 160ms ease;
  font-family: Georgia, serif;
  font-size: 17px;
}

.ai-send.active {
  background: #2e231c;
  color: #f8eddf;
}

.composer-note {
  display: block;
  margin-top: 5px;
  text-align: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 5.8px;
  letter-spacing: 0.6px;
  color: #bca590;
}

.history-overlay {
  position: absolute;
  inset: 0;
  z-index: 55;
  background: rgba(31, 23, 18, 0.32);
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  animation: fade-in 180ms ease;
}

.history-sheet {
  width: 100%;
  max-height: 70%;
  padding: 9px 18px calc(20px + env(safe-area-inset-bottom));
  border-radius: 26px 26px 0 0;
  background: #faf3e9;
  animation: sheet-up 220ms ease;
}

@keyframes sheet-up {
  from {
    transform: translateY(25px);
    opacity: 0.5;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}

.sheet-handle {
  width: 32px;
  height: 3px;
  margin: 0 auto 12px;
  border-radius: 3px;
  background: rgba(99, 73, 51, 0.18);
}

.history-head {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(110, 81, 57, 0.1);
}

.history-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 17px;
  letter-spacing: 0.7px;
  color: #3b2b20;
}

.history-close {
  font-size: 20px;
  line-height: 1;
  color: #91765f;
}

.history-list {
  max-height: 260px;
  overflow-y: auto;
  padding-top: 9px;
}

.history-item {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 10px;
  padding: 10px 2px;
  border-bottom: 1px solid rgba(110, 81, 57, 0.08);
}

.history-item.active .history-item-title {
  color: #8c5f38;
}

.history-item-icon {
  width: 29px;
  height: 29px;
  border-radius: 50%;
  background: #eadbc9;
  color: #98714c;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, serif;
  font-size: 12px;
}

.history-item-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.history-item-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 11px;
  color: #4a372a;
}

.history-item-meta {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  color: #ac927b;
}

.history-item-arrow {
  font-family: Georgia, serif;
  font-size: 18px;
  color: #af957d;
}

.history-delete {
  flex-shrink: 0;
  min-height: 34px;
  margin: 0;
  padding: 0 9px;
  border: 0;
  border-radius: 10px;
  background: #f8e9e2;
  color: #8d3b32;
  font-size: 12px;
  line-height: 34px;
}

.history-delete::after {
  border: 0;
}

.history-delete[disabled] {
  opacity: 0.65;
}

.history-empty {
  padding: 26px 6px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #8d7560;
}

.history-empty-sub {
  font-size: 7.5px;
  color: #b09882;
}

.history-status {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  font-size: 12px;
  color: #745644;
}

.history-retry {
  font-weight: 600;
  text-decoration: underline;
  cursor: pointer;
}

.history-footer {
  height: 41px;
  margin-top: 14px;
  padding: 0 15px;
  border-radius: 21px;
  background: #2e231c;
  color: #f6eadc;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
}

@keyframes soft-pulse {
  0%,
  100% {
    opacity: 0.45;
    transform: scale(0.9);
  }
  50% {
    opacity: 1;
    transform: scale(1);
  }
}

.ai-header {
  height: calc(61px + env(safe-area-inset-top));
  padding-top: env(safe-area-inset-top);
}

.ai-icon-button,
.ai-new-button {
  min-height: 44px;
}

.ai-icon-button {
  min-width: 44px;
}

.ai-scroll {
  height: 0;
}

.ai-input {
  min-width: 0;
  height: 46px;
  font-size: 16px;
}

.ai-composer {
  height: 48px;
}

.ai-send {
  width: 40px;
  height: 40px;
}

.ai-placeholder,
.composer-note {
  color: var(--app-muted, #735b48);
}

.assistant-text,
.user-bubble {
  font-size: 14px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.followup-chip {
  min-height: 34px;
  font-size: 12px;
}

.history-close {
  width: 44px;
  height: 44px;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .ai-header {
    padding-inline: var(--app-gutter, 28px);
  }

  .ai-welcome,
  .chat-body,
  .ai-composer-wrap {
    width: 100%;
    max-width: 760px;
    margin-inline: auto;
  }

  .ai-welcome {
    padding: 34px 26px 22px;
  }

  .welcome-title {
    font-size: 39px;
  }

  .prompt-card {
    min-height: 80px;
  }
}
/* #endif */
</style>

