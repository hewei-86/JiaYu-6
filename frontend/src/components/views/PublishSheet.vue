<template>
  <view class="publish-overlay" @tap="requestClose">
    <view class="publish-sheet" @tap.stop>
      <view class="sheet-handle"></view>
      <view class="sheet-head">
        <view class="sheet-head-copy">
          <text class="sheet-kicker">{{ draft ? 'DRAFT · KEEP IT PRIVATE' : 'SHARE THE LOOK' }}</text>
          <text class="sheet-title">{{ draft ? '编辑草稿' : '发布你的作品' }}</text>
        </view>
        <button class="sheet-close ui-icon-button" aria-label="关闭发布表单" hover-class="none" @tap="requestClose">×</button>
      </view>

      <scroll-view scroll-y class="publish-scroll" :show-scrollbar="false">
        <view class="field-label-row image-label-row">
          <text class="field-label">作品图片</text>
          <text class="field-count">{{ images.length }}/9</text>
        </view>

        <view class="image-grid">
          <view
            v-for="(image, index) in images"
            :key="`${image}-${index}`"
            class="image-cell"
            @tap="openImageActions(index)"
          >
            <image class="image-preview" :src="image" mode="aspectFill" />
            <view v-if="index === 0" class="cover-badge">封面</view>
            <view class="image-remove" @tap.stop="removeImage(index)">×</view>
          </view>
          <view v-if="images.length < 9" class="image-add" @tap="pickImages">
            <text class="add-plus">＋</text>
            <text class="add-label">添加</text>
          </view>
        </view>
        <text class="image-hint">最多 9 张 · 点图片可设封面、预览或删除</text>

        <view class="field-block work-block">
          <view class="field-label-row">
            <text class="field-label">关联我的作品</text>
            <text class="field-hint">可选</text>
          </view>
          <scroll-view scroll-x class="work-row" :show-scrollbar="false">
            <view class="work-list">
              <view
                class="work-card"
                :class="{ active: selectedLookId === null }"
                @tap="selectLook(null)"
              >
                <view class="work-thumb work-thumb-empty">
                  <text class="work-thumb-dash">—</text>
                </view>
                <text class="work-name">只发图片</text>
                <text class="work-state">不带配方</text>
              </view>
              <view
                v-for="item in works"
                :key="item.id"
                class="work-card"
                :class="{ active: selectedLookId === item.id }"
                @tap="selectLook(item.id)"
              >
                <view class="work-thumb">
                  <image v-if="item.coverUrl" class="work-thumb-image" :src="item.coverUrl" mode="aspectFill" />
                  <text v-else-if="item.summaryOnly">{{ item.name }}</text>
                  <LookArtwork v-else :look="item" variant="card" />
                </view>
                <text class="work-name">{{ item.name }}</text>
                <text class="work-state">{{ lookStatus(item) === 'published' ? '已发布' : '草稿' }}</text>
              </view>
            </view>
          </scroll-view>
          <text v-if="!works.length" class="work-empty">还没有保存过作品，先去创作页保存一套吧</text>
        </view>

        <view class="field-block">
          <view class="field-label-row">
            <text class="field-label">作品标题</text>
            <text class="field-count">{{ title.length }}/24</text>
          </view>
          <input
            v-model="title"
            class="field-input"
            type="text"
            maxlength="24"
            placeholder="给这套作品起一个名字"
            placeholder-class="field-placeholder"
          />
        </view>

        <view class="field-block">
          <view class="field-label-row">
            <text class="field-label">说点什么</text>
            <text class="field-count">{{ caption.length }}/140</text>
          </view>
          <textarea
            v-model="caption"
            class="field-textarea"
            maxlength="140"
            placeholder="记录今天的配色灵感、适合的场景，或者做这副甲的心情…"
            placeholder-class="field-placeholder"
            :show-confirm-bar="false"
          />
        </view>

        <view class="field-block">
          <view class="field-label-row">
            <text class="field-label">风格标签</text>
            <text class="field-hint">最多 3 个</text>
          </view>
          <view class="tag-row">
            <view
              v-for="tag in tagOptions"
              :key="tag"
              class="tag-chip"
              :class="{ active: selectedTags.includes(tag) }"
              @tap="toggleTag(tag)"
            >
              #{{ tag }}
            </view>
          </view>
        </view>

        <view class="publish-note">
          <view class="publish-note-dot"></view>
          <text>发布后会进入社区灵感流，并可能成为 AI 助手检索的公开作品。你的草稿、收藏和对话不会被公开。</text>
        </view>
      </scroll-view>

      <view class="publish-footer">
        <view class="publish-privacy">
          <view class="privacy-dot"></view>
          <text>{{ linkedLabel }}</text>
        </view>
        <view class="publish-draft" :class="{ saving: savingDraft }" @tap="saveDraft">
          <text>{{ savingDraft ? '保存中…' : draft ? '更新草稿' : '存草稿' }}</text>
        </view>
        <view class="publish-button" :class="{ disabled: !canSubmit || submitting }" @tap="submit">
          <text>{{ submitLabel }}</text>
          <text class="publish-arrow">↗</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import LookArtwork from '../LookArtwork.vue'
import { lookStatus, useAppStore } from '../../composables/useAppStore'
import { durableDraftImage, isRemoteDraftImage } from '../../utils/image'
import { uploadImageData } from '../../services/api'
import type { Look } from '../../types'

const app = useAppStore()
const s = app.state
const works = computed(() => s.savedLooks)
const draft = computed(() =>
  s.editingDraftId ? s.publishDrafts.find((item) => item.id === s.editingDraftId) ?? null : null,
)
const selectedLookId = ref<string | null>(draft.value?.lookId ?? s.publishTargetId)
const selectedLook = computed(() => works.value.find((item) => item.id === selectedLookId.value) ?? null)
const targetLook = computed(() => selectedLook.value ?? s.currentLook)
const title = ref(draft.value?.title || targetLook.value.name)
const caption = ref(draft.value?.caption || '今天也把喜欢的颜色留在指尖了。')
const selectedTags = ref<string[]>(draft.value?.tags?.length ? [...draft.value.tags] : ['通勤'])
const tagOptions = ['法式', '通勤', '猫眼', '秋冬', '婚礼', 'Y2K', '暗黑', '极简', '珍珠']
const images = ref<string[]>(draft.value?.images?.length ? [...draft.value.images] : [])
const submitting = ref(false)
const savingDraft = ref(false)
const progress = ref(0)
const initialFingerprint = JSON.stringify({
  title: title.value,
  caption: caption.value,
  tags: selectedTags.value,
  images: images.value,
  look: selectedLookId.value,
})
const isDirty = computed(
  () =>
    JSON.stringify({
      title: title.value,
      caption: caption.value,
      tags: selectedTags.value,
      images: images.value,
      look: selectedLookId.value,
    }) !== initialFingerprint,
)

const canSubmit = computed(() => images.value.length > 0 && title.value.trim().length > 0)
const linkedLabel = computed(() => (selectedLook.value ? `关联「${selectedLook.value.name}」` : '只公开图片'))
const submitLabel = computed(() => {
  if (!submitting.value) return '发布作品'
  if (progress.value) return `上传 ${progress.value}/${images.value.length}`
  return '发布中…'
})

if (!images.value.length) {
  const presetId = draft.value?.lookId ?? s.publishTargetId
  const preset = works.value.find((item) => item.id === presetId)
  if (preset?.coverUrl) images.value = [preset.coverUrl]
}

function pickImages() {
  const remain = 9 - images.value.length
  if (remain <= 0) {
    app.showToast('最多上传 9 张图片')
    return
  }
  uni.chooseImage({
    count: remain,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: (result) => {
      const paths = (result.tempFilePaths as string[]) || []
      images.value = [...images.value, ...paths].slice(0, 9)
    },
    fail: () => {
      app.showToast('没有选择图片')
    },
  })
}

function removeImage(index: number) {
  images.value = images.value.filter((_, i) => i !== index)
}

function openImageActions(index: number) {
  uni.showActionSheet({
    itemList: ['预览大图', '设为封面', '删除这张'],
    success: (result) => {
      if (result.tapIndex === 0) {
        uni.previewImage({ current: images.value[index], urls: images.value })
      } else if (result.tapIndex === 1) {
        if (index === 0) return
        const next = [...images.value]
        const [picked] = next.splice(index, 1)
        images.value = [picked, ...next]
        app.showToast('已设为封面')
      } else if (result.tapIndex === 2) {
        removeImage(index)
      }
    },
  })
}

function selectLook(id: string | null) {
  selectedLookId.value = id
  const look = works.value.find((item) => item.id === id)
  if (look) {
    title.value = look.name
    if (!images.value.length && look.coverUrl) images.value = [look.coverUrl]
  }
}

function toggleTag(tag: string) {
  if (selectedTags.value.includes(tag)) {
    selectedTags.value = selectedTags.value.filter((item) => item !== tag)
  } else if (selectedTags.value.length < 3) {
    selectedTags.value = [...selectedTags.value, tag]
  }
}

async function uploadAll(): Promise<string[]> {
  const online = s.backendStatus === 'online'
  const urls: string[] = []
  for (let index = 0; index < images.value.length; index += 1) {
    const source = images.value[index]
    if (isRemoteDraftImage(source)) {
      urls.push(source)
      continue
    }
    if (!online && urls.length >= 3) break
    const dataUrl = await durableDraftImage(source)
    urls.push(online ? await uploadImageData(dataUrl) : dataUrl)
    progress.value = index + 1
  }
  return urls
}

async function saveDraft() {
  if (savingDraft.value || submitting.value) return
  if (!images.value.length && !title.value.trim() && !caption.value.trim()) {
    app.showToast('先写点什么再存草稿吧')
    return
  }
  savingDraft.value = true
  let urls = images.value.slice()
  let uploadFailed = false
  try {
    if (s.backendStatus === 'online' && images.value.some(item => !isRemoteDraftImage(item))) {
      try {
        urls = await uploadAll()
      } catch (error) {
        console.warn('draft image upload failed', error)
        uploadFailed = true
      }
    }
    if (uploadFailed || s.backendStatus !== 'online') {
      urls = []
      for (const source of images.value) urls.push(await durableDraftImage(source))
    }
    const saved = await app.savePublishDraft(
      {
        title: title.value,
        caption: caption.value,
        tags: selectedTags.value,
        images: urls,
        lookId: selectedLookId.value,
        source: draft.value?.source ?? 'manual',
      },
      s.editingDraftId,
      { forceLocal: uploadFailed },
    )
    if (saved) {
      app.showToast(
        uploadFailed ? '图片没传上去，草稿已先存本机' : draft.value ? '草稿已更新' : '已存入发布草稿箱',
      )
      app.closePublish()
    }
  } catch (error) {
    console.warn('save draft failed', error)
    app.showToast('草稿保存失败，请重试')
  } finally {
    savingDraft.value = false
  }
}

function requestClose() {
  if (submitting.value) return
  if (!isDirty.value) {
    app.closePublish()
    return
  }
  uni.showModal({
    title: draft.value ? '这次修改还没保存' : '先存一份草稿？',
    content: '已选的图片和文案会留在草稿箱，随时能继续编辑。',
    confirmText: '存草稿',
    cancelText: '直接丢弃',
    success: (result) => {
      if (result.confirm) void saveDraft()
      else app.closePublish()
    },
  })
}

async function submit() {
  if (submitting.value) return
  if (!images.value.length) {
    app.showToast('先上传至少一张作品图片')
    return
  }
  if (!title.value.trim()) {
    app.showToast('先给作品起个名字吧')
    return
  }
  submitting.value = true
  progress.value = 0
  try {
    const urls = await uploadAll()
    if (!urls.length) {
      app.showToast('图片上传失败，请重试')
      return
    }
    const editing = draft.value
    const payload = {
      title: title.value,
      caption: caption.value,
      tags: selectedTags.value,
      images: urls,
    }
    if (editing?.remoteId && editing.aiJobId && editing.publishKey && !editing.pendingSync && s.backendStatus === 'online') {
      await app.publishDraft(editing.id, { ...payload, lookId: selectedLookId.value })
      return
    }
    if (editing) {
      // 编辑草稿时先写回最新内容，再走草稿发布接口，草稿会被服务端消费掉
      const saved = await app.savePublishDraft(
        { ...payload, lookId: selectedLookId.value, source: editing.source },
        editing.id,
        { forceLocal: s.backendStatus !== 'online' },
      )
      if (saved) {
        await app.publishDraft(saved.id)
        return
      }
    }
    await app.publishLook(selectedLookId.value, payload)
  } catch (error) {
    console.warn('publish failed', error)
    app.showToast('图片上传失败，请重试')
  } finally {
    submitting.value = false
    progress.value = 0
  }
}
</script>

<style scoped>
.publish-overlay {
  position: absolute;
  inset: 0;
  z-index: 110;
  background: rgba(30, 22, 17, 0.38);
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  animation: fade-in 180ms ease;
}

.publish-sheet {
  width: 100%;
  height: min(720px, 94%);
  padding: 10px 18px calc(13px + env(safe-area-inset-bottom));
  border-radius: 27px 27px 0 0;
  background: #faf4ea;
  display: flex;
  flex-direction: column;
  animation: publish-up 240ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

@keyframes publish-up {
  from {
    opacity: 0.5;
    transform: translateY(28px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.sheet-handle {
  width: 33px;
  height: 3px;
  border-radius: 3px;
  margin: 0 auto 12px;
  background: rgba(99, 73, 51, 0.18);
}

.sheet-head {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  justify-content: space-between;
}

.sheet-head-copy {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.sheet-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 8px;
  letter-spacing: 1.7px;
  color: #a8876a;
}

.sheet-title {
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 22px;
  letter-spacing: 0.8px;
  color: #32241b;
}

.sheet-close {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid rgba(105, 76, 53, 0.16);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 19px;
  color: #8c715a;
  line-height: 1;
}

.publish-scroll {
  flex: 1;
  height: 0;
  min-height: 0;
  margin-top: 14px;
  overflow: hidden;
}

.image-label-row {
  margin-bottom: 8px;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 7px;
}

.image-cell,
.image-add {
  position: relative;
  width: 100%;
  padding-top: 100%;
  border-radius: 10px;
  overflow: hidden;
  background: rgba(241, 229, 216, 0.65);
}

.image-preview {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.cover-badge {
  position: absolute;
  left: 5px;
  top: 5px;
  z-index: 2;
  padding: 3px 7px;
  border-radius: 6px;
  background: #2b211b;
  color: #f8ecde;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
}

.image-remove {
  position: absolute;
  right: 4px;
  top: 4px;
  z-index: 2;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: rgba(43, 33, 27, 0.62);
  color: #fff;
  font-size: 11px;
  line-height: 17px;
  text-align: center;
}

.image-add {
  border: 1px dashed rgba(150, 123, 100, 0.55);
  background: transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.add-plus {
  position: absolute;
  top: 28%;
  font-size: 18px;
  color: #a38a73;
  line-height: 1;
}

.add-label {
  position: absolute;
  bottom: 26%;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  color: #a38a73;
}

.image-hint {
  display: block;
  margin-top: 7px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  color: #9a8068;
}

.work-block {
  margin-top: 14px;
}

.work-row {
  width: 100%;
  white-space: nowrap;
}

.work-list {
  display: inline-flex;
  flex-direction: row;
  gap: 8px;
  padding-bottom: 2px;
}

.work-card {
  width: 76px;
  flex: none;
  padding: 5px;
  border-radius: 10px;
  background: rgba(242, 231, 218, 0.7);
  border: 1px solid transparent;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.work-card.active {
  background: #2e231c;
  border-color: #2e231c;
}

.work-thumb {
  position: relative;
  width: 100%;
  padding-top: 100%;
  border-radius: 7px;
  overflow: hidden;
  background: #e6d6c4;
}

.work-thumb-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(230, 214, 196, 0.55);
}

.work-thumb-dash {
  position: absolute;
  top: 32%;
  font-size: 15px;
  color: #b19984;
}

.work-thumb-image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.work-thumb :deep(.artwork) {
  position: absolute;
  inset: 0;
}

.work-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  color: #4c3829;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.work-state {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #997f68;
}

.work-card.active .work-name {
  color: #f7eadc;
}

.work-card.active .work-state {
  color: #c9ab8c;
}

.work-empty {
  display: block;
  margin-top: 7px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  color: #b19984;
}

.field-block {
  margin-top: 16px;
}

.field-label-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 7px;
}

.field-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: #4c382a;
}

.field-count,
.field-hint {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  color: #9a8068;
}

.field-input {
  width: 100%;
  height: 42px;
  padding: 0 12px;
  border-radius: 12px;
  background: rgba(255, 250, 243, 0.8);
  border: 1px solid rgba(107, 78, 55, 0.12);
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #4e392b;
}

.field-textarea {
  width: 100%;
  height: 78px;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(255, 250, 243, 0.8);
  border: 1px solid rgba(107, 78, 55, 0.12);
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  line-height: 1.7;
  color: #4e392b;
}

.field-placeholder {
  color: #b59e89;
  font-size: 9px;
}

.tag-row {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 2px;
}

.tag-chip {
  height: 30px;
  padding: 0 13px;
  border-radius: 15px;
  display: flex;
  align-items: center;
  background: rgba(240, 227, 212, 0.95);
  border: 1px solid rgba(118, 87, 61, 0.14);
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  letter-spacing: 0.2px;
  color: #6b5140;
}

.tag-chip.active {
  background: #2e231c;
  color: #f9efe2;
  border-color: #2e231c;
  font-weight: 500;
}

.publish-note {
  margin-top: 16px;
  margin-bottom: 6px;
  padding: 10px 11px;
  border-radius: 12px;
  background: rgba(239, 226, 212, 0.55);
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 7px;
}

.publish-note-dot {
  width: 4px;
  height: 4px;
  margin-top: 5px;
  flex: none;
  border-radius: 50%;
  background: #ad8255;
}

.publish-note text {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  line-height: 1.7;
  color: #94795f;
}

.publish-footer {
  flex: none;
  margin-top: 6px;
  padding-top: 10px;
  background: #faf4ea;
  border-top: 1px solid rgba(106, 78, 55, 0.09);
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
}

.publish-draft {
  flex: none;
  height: 40px;
  padding: 0 13px;
  border-radius: 20px;
  border: 1px solid rgba(106, 78, 55, 0.22);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #5f4735;
  background: rgba(255, 251, 244, 0.85);
}

.publish-draft.saving {
  opacity: 0.6;
}

.publish-privacy {
  flex: 1;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  line-height: 1.35;
  color: #96795f;
}

.privacy-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #b68a5d;
}

.publish-button {
  flex: 0 0 148px;
  height: 44px;
  border-radius: 22px;
  padding: 0 15px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  background: #2b211b;
  color: #f8ecde;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  box-shadow: 0 6px 14px rgba(51, 33, 21, 0.14);
}

.publish-button.disabled {
  opacity: 0.45;
}

.publish-arrow {
  font-family: Georgia, serif;
  color: #d7b387;
  font-size: 15px;
}

.publish-overlay {
  justify-content: center;
}

.publish-sheet {
  max-width: 620px;
}

.sheet-close {
  width: 44px;
  height: 44px;
}

.image-hint,
.field-hint,
.publish-note {
  color: var(--app-muted, #735b48);
  font-size: 12px;
}

.field-input,
.field-textarea {
  font-size: 16px;
}

.tag-chip {
  min-height: 34px;
}

.publish-button,
.publish-draft {
  min-height: 44px;
  font-size: 13px;
}

@media (max-width: 360px) {
  .publish-footer {
    flex-wrap: wrap;
  }

  .publish-privacy {
    display: none;
  }
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .publish-overlay {
    align-items: center;
    padding: 18px;
  }

  .publish-sheet {
    border-radius: 24px;
  }
}
/* #endif */
</style>
