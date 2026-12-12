<template>
  <section class="view">
    <div class="toolbar">
      <div class="search-wrap">
        <span class="search-glyph">⌕</span>
        <input v-model="userQuery" aria-label="搜索用户" autocomplete="off" placeholder="昵称、账号或完整手机号" @keyup.enter="goToPage('users', 1)" />
      </div>
      <button class="ghost-button" @click="goToPage('users', 1)">搜索</button>
      <div class="toolbar-spacer"></div>
      <span class="table-caption">共 {{ pages.users.total }} 位用户</span>
    </div>

    <div class="table-card">
      <table>
        <thead>
          <tr>
            <th>用户</th>
            <th>手机号</th>
            <th>公开作品</th>
            <th>免费试戴余额</th>
            <th>状态</th>
            <th>注册时间</th>
            <th class="align-right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>
              <div class="user-cell">
                <div class="table-avatar" :style="{ background: user.tone }">{{ user.initial }}</div>
                <div>
                  <div class="cell-title">{{ user.nickname }}</div>
                  <div class="cell-muted mono">{{ user.handle }}</div>
                </div>
              </div>
            </td>
            <td class="user-phone-cell">
              <template v-if="user.phone_masked">
                <span class="mono">{{ user.phone_masked }}</span>
                <button class="table-button" :aria-label="`查看${user.nickname}的手机号`" @click="showReview('phone', user)">查看</button>
              </template>
              <span v-else class="cell-muted">未绑定</span>
            </td>
            <td>{{ user.public_post_count }} 套</td>
            <td>{{ user.generation_quota }} 次</td>
            <td><span class="status-badge" :class="`status-${user.status}`">{{ userStatusLabel(user.status) }}</span></td>
            <td class="cell-muted">{{ formatDate(user.created_at) }}</td>
            <td class="align-right">
              <button class="table-button" @click="showReview('membership', user)">会员与订单</button>
              <button class="table-button" @click="openTryonJobs(user.id)">试戴任务</button>
              <button class="table-button" @click="openQuota(user)">调整免费额度</button>
              <button
                class="table-button"
                :class="{ danger: user.status === 'active' }"
                @click="toggleUserStatus(user)"
              >
                {{ user.status === 'active' ? '禁用' : '恢复' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-if="!users.length" class="empty-block">没有找到匹配的用户。</div>
    </div>
    <PageControls v-bind="pages.users" @change="goToPage('users', $event)" />
  </section>
</template>
<script setup>
import PageControls from '../components/PageControls.vue'
import { useAdminPage } from '../services/context'
const { formatDate, goToPage, openQuota, openTryonJobs, pages, showReview, toggleUserStatus, userQuery, userStatusLabel, users } = useAdminPage()
</script>
