<template>
  <section class="view">
    <div class="segmented-tabs">
      <button :class="{ active: communityTab === 'posts' }" @click="switchCommunity('posts')">
        作品
      </button>
      <button :class="{ active: communityTab === 'comments' }" @click="switchCommunity('comments')">
        评论
      </button>
      <button :class="{ active: communityTab === 'reports' }" @click="switchCommunity('reports')">
        举报 <span>{{ overview?.stats.pending_reports ?? 0 }}</span>
      </button>
    </div>
    <div v-if="communityTab === 'reports'" class="list-filters">
      <label>举报状态
        <select v-model="reportStatus" @change="goToPage('reports', 1)">
          <option value="pending">待处理</option>
          <option value="resolved">已处理</option>
          <option value="rejected">已驳回</option>
          <option value="">全部</option>
        </select>
      </label>
    </div>

    <div v-if="communityTab === 'posts'" class="table-card">
      <table>
        <thead>
          <tr>
            <th>作品</th>
            <th>作者 / 标签</th>
            <th>互动</th>
            <th>索引</th>
            <th>状态</th>
            <th class="align-right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="post in posts" :key="post.id">
            <td>
              <div class="post-cell">
                <img v-if="reviewImage(post.cover_url)" :src="reviewImage(post.cover_url)" class="post-cover" alt="" loading="lazy" />
                <div v-else
                  class="post-tone"
                  :style="{ background: `linear-gradient(145deg, ${post.look?.nails?.right?.[0]?.color?.hex || '#d5bba4'}, ${post.look?.nails?.right?.[2]?.color?.hex || '#8f6c54'})` }"
                >
                  <span class="post-tone-mark serif">{{ (post.title || '?')[0] }}</span>
                </div>
                <div>
                  <button class="text-button cell-title post-title-link" @click="showReview('posts', post)">{{ post.title }}</button>
                  <div class="cell-muted clamp-one">{{ post.caption }}</div>
                </div>
              </div>
            </td>
            <td>
              <div class="cell-title small">{{ post.author?.nickname }}</div>
              <div class="tag-line"><span v-for="tag in post.tags?.slice(0, 2)" :key="tag">#{{ tag }}</span></div>
            </td>
            <td class="mono">♥ {{ post.like_count }} · ◌ {{ post.comment_count }}</td>
            <td>
              <span class="status-badge" :class="`index-${post.embedding_status}`">
                {{ indexLabel(post.embedding_status) }}
              </span>
            </td>
            <td><span class="status-badge" :class="`status-${post.status}`">{{ postStatusLabel(post.status) }}</span></td>
            <td class="align-right">
              <button v-if="post.status !== 'deleted'" class="table-button" @click="toggleFeatured(post)">
                {{ post.featured ? '取消精选' : '设为精选' }}
              </button>
              <button
                class="table-button"
                :class="{ danger: post.status === 'published' }"
                v-if="['published', 'hidden'].includes(post.status)"
                @click="togglePostStatus(post)"
              >
                {{ post.status === 'published' ? '下架' : '恢复' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-if="!posts.length" class="empty-block">暂无作品。</div>
    </div>

    <div v-else-if="communityTab === 'comments'" class="table-card">
      <table>
        <thead>
          <tr>
            <th>评论</th>
            <th>作品</th>
            <th>作者</th>
            <th>状态</th>
            <th>时间</th>
            <th class="align-right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="comment in comments" :key="comment.id">
            <td class="comment-cell">{{ comment.content }}</td>
            <td><button v-if="comment.post_title" class="text-button" @click="showReview('posts', { id: comment.post_id, title: comment.post_title })">{{ comment.post_title }}</button></td>
            <td>{{ comment.author?.nickname }}</td>
            <td><span class="status-badge" :class="`status-${comment.status}`">{{ commentStatusLabel(comment.status) }}</span></td>
            <td class="cell-muted">{{ formatDate(comment.created_at) }}</td>
            <td class="align-right">
              <button
                class="table-button"
                :class="{ danger: comment.status === 'published' }"
                v-if="['published', 'hidden'].includes(comment.status)"
                @click="toggleCommentStatus(comment)"
              >
                {{ comment.status === 'published' ? '隐藏' : '恢复' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-if="!comments.length" class="empty-block">暂无评论。</div>
    </div>

    <div v-else class="report-list">
      <article v-for="report in reports" :key="report.id" class="report-card">
        <div class="report-main">
          <div class="report-top">
            <span class="status-badge" :class="`report-${report.status}`">{{ reportStatusLabel(report.status) }}</span>
            <span class="mono report-id">REPORT #{{ report.id }}</span>
            <span class="report-time">{{ formatDate(report.created_at) }}</span>
          </div>
          <h3 class="serif report-title">{{ report.reason }}</h3>
          <div class="report-meta">
            <span>对象：{{ report.target_type }} / {{ report.target_id }}</span>
            <span>举报人：{{ report.reporter?.nickname || '—' }}</span>
          </div>
        </div>
        <div class="report-actions">
          <button class="ghost-button small" @click="showReview('reports', report)">查看原帖与举报详情</button>
        </div>
      </article>
      <div v-if="!reports.length" class="empty-block">暂无举报。</div>
    </div>
    <PageControls v-bind="pages[communityTab]" @change="goToPage(communityTab, $event)" />
  </section>
</template>
<script setup>
import PageControls from '../components/PageControls.vue'
import { useAdminPage } from '../services/context'
const { commentStatusLabel, comments, communityTab, formatDate, goToPage, indexLabel, loading, overview, pages, postStatusLabel, posts, reportStatus, reportStatusLabel, reports, reviewImage, showReview, switchCommunity, toggleCommentStatus, toggleFeatured, togglePostStatus } = useAdminPage()
</script>
