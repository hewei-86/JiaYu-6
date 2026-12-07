<template>
  <div v-if="!admin" class="login-page">
    <div class="login-art">
      <div class="login-orb orb-a"></div>
      <div class="login-orb orb-b"></div>
      <div class="login-brand">
        <div class="serif login-brand-cn">甲语</div>
        <div class="mono login-brand-en">NAILTALE</div>
      </div>
      <div class="login-art-content">
        <div class="login-kicker"><span></span> NAIL ATELIER · ADMIN</div>
        <h1 class="serif">把每一份<br /><em>灵感，安放好。</em></h1>
        <p>用户、社区、颜色与 AI 内容的运营后台。<br />只做维护，不碰用户的私人素材。</p>
      </div>
      <div class="login-nails">
        <div class="login-nail nail-a"></div>
        <div class="login-nail nail-b"></div>
        <div class="login-nail nail-c"></div>
      </div>
      <div class="login-art-footer">
        <span>PRIVATE ADMINISTRATION</span>
        <span>2026 / 01</span>
      </div>
    </div>

    <div class="login-panel">
      <div class="login-card">
        <div class="login-card-kicker mono">NAILTALE</div>
        <h2 class="serif">登录甲语管理后台</h2>
        <p class="login-copy">使用超级管理员账号进入甲语运营后台。</p>
        <form class="login-form" @submit.prevent="submitLogin">
          <label class="field-label" for="admin-username">管理员账号</label>
          <input id="admin-username" v-model="loginForm.username" class="text-input" autocomplete="username" />
          <label class="field-label" for="admin-password">密码</label>
          <input
            id="admin-password"
            v-model="loginForm.password"
            class="text-input"
            type="password"
            autocomplete="current-password"
          />
          <div v-if="loginError" class="form-error" role="alert">{{ loginError }}</div>
          <button class="primary-button login-button" type="submit" :disabled="loggingIn">
            {{ loggingIn ? '正在进入…' : '进入管理后台' }}
          </button>
        </form>
        <div v-if="isDev" class="dev-hint">
          <span class="hint-dot"></span>
          本地演示账号已预填，生产环境请通过环境变量修改。
        </div>
      </div>
    </div>
  </div>

  <div v-else class="admin-shell">
    <aside class="sidebar">
      <button class="sidebar-brand" type="button" @click="switchView('overview')">
        <div class="brand-mark">甲语</div>
        <div class="brand-sub mono">NAILTALE / ADMIN</div>
      </button>

      <div class="sidebar-section-label">WORKSPACE</div>
      <nav class="sidebar-nav" aria-label="管理后台导航">
        <button
          v-for="item in navItems"
          :key="item.id"
          class="nav-button"
          :class="{ active: activeView === item.id }"
          :aria-current="activeView === item.id ? 'page' : undefined"
          @click="switchView(item.id)"
        >
          <span class="nav-icon" :class="`nav-icon-${item.id}`">{{ item.icon }}</span>
          <span class="nav-label">{{ item.label }}</span>
          <span v-if="item.id === 'community' && overview?.stats.pending_reports" class="nav-badge">
            {{ overview.stats.pending_reports }}
          </span>
        </button>
      </nav>

      <div class="sidebar-note">
        <div class="sidebar-note-dot"></div>
        <div>
          <div class="sidebar-note-title">第一版管理后台</div>
          <div class="sidebar-note-copy">单管理员 · 无角色体系<br />敏感素材默认不可见</div>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="admin-mini">
          <div class="admin-avatar">{{ admin.display_name?.[0] || '管' }}</div>
          <div class="admin-mini-copy">
            <div class="admin-mini-name">{{ admin.display_name }}</div>
            <div class="admin-mini-role">超级管理员</div>
          </div>
        </div>
        <button class="logout-button" title="退出登录" @click="logout">↗</button>
      </div>
    </aside>

    <main class="main-area">
      <header class="main-header">
        <div>
          <div class="page-kicker mono">{{ currentPage.kicker }}</div>
          <h1 class="serif page-title">{{ currentPage.title }}</h1>
        </div>
        <div class="header-actions">
          <div class="status-pill"><span class="status-dot"></span> API 已连接</div>
          <button class="ghost-button" :disabled="loading" @click="refreshCurrent">
            {{ loading ? '刷新中…' : '刷新数据' }}
          </button>
          <button class="icon-button" title="退出" @click="logout">⏻</button>
        </div>
      </header>

      <div class="content-scroll">
        <div v-if="actionError" class="page-error" role="alert">
          <strong>操作未完成</strong>
          <span>{{ actionError }}</span>
          <button aria-label="关闭错误提示" @click="actionError = ''">×</button>
        </div>

        <section v-if="activeView === 'overview'" class="view overview-view">
          <section class="panel ops-inbox" aria-labelledby="ops-inbox-title">
            <div class="ops-inbox-heading">
              <h2 id="ops-inbox-title" class="serif">运营待办</h2>
              <time class="muted">{{ todayLabel }}</time>
            </div>
            <div class="ops-queues">
              <button type="button" class="ops-queue" @click="switchView('salon')">
                <span class="ops-queue-label">商家入驻待审核</span>
                <strong class="ops-count">{{ overview?.stats.pending_merchants ?? '—' }}</strong>
                <span class="ops-queue-link">打开审核队列 <span aria-hidden="true">›</span></span>
              </button>
              <button type="button" class="ops-queue" @click="openPendingReports">
                <span class="ops-queue-label">社区举报待处理</span>
                <strong class="ops-count">{{ overview?.stats.pending_reports ?? '—' }}</strong>
                <span class="ops-queue-link">打开举报队列 <span aria-hidden="true">›</span></span>
              </button>
            </div>
          </section>

          <div v-if="overview" class="stat-grid">
            <article v-for="stat in statCards" :key="stat.key" class="stat-card">
              <div class="stat-card-top">
                <span class="stat-icon">{{ stat.icon }}</span>
                <span class="stat-label">{{ stat.label }}</span>
              </div>
              <div class="stat-value serif">{{ stat.value }}</div>
              <div class="stat-foot">{{ stat.note }}</div>
            </article>
          </div>

          <div class="overview-columns">
            <article class="panel index-panel">
              <div class="panel-head">
                <div>
                  <div class="panel-kicker mono">RAG INDEX</div>
                  <h3 class="serif">社区知识库</h3>
                </div>
                <span class="soft-pill">{{ overview?.stats.index_pending || 0 }} 待处理</span>
              </div>
              <div class="index-summary">
                <div class="index-number serif">{{ overview?.stats.index_done || 0 }}</div>
                <div class="index-copy">
                  <span>条公开作品已进入检索索引</span>
                  <span class="muted">文本检索演示模式 · Qdrant 接入位预留</span>
                </div>
              </div>
              <div class="index-progress">
                <div class="progress-track">
                  <div class="progress-fill" :style="{ width: indexPercent + '%' }"></div>
                </div>
                <span class="mono">{{ indexPercent }}% HEALTHY</span>
              </div>
              <div class="panel-actions">
                <button class="primary-button small" :disabled="rebuilding" @click="rebuildIndex">
                  {{ rebuilding ? '重建中…' : '重建社区索引' }}
                </button>
                <span class="panel-hint">只处理公开、已发布的帖子</span>
              </div>
            </article>

            <article class="panel quick-panel">
              <div class="panel-head">
                <div>
                  <div class="panel-kicker mono">QUICK ACTIONS</div>
                  <h3 class="serif">日常维护</h3>
                </div>
              </div>
              <button class="quick-row" @click="switchView('colors')">
                <span class="quick-icon">◌</span>
                <span class="quick-copy">
                  <strong>维护颜色库</strong>
                  <small>编辑色号、色系与上下架状态</small>
                </span>
                <span class="quick-arrow">→</span>
              </button>
              <button class="quick-row" @click="switchView('logs')">
                <span class="quick-icon">✧</span>
                <span class="quick-copy">
                  <strong>查看操作记录</strong>
                  <small>登录、内容处理、颜色变更均有记录</small>
                </span>
                <span class="quick-arrow">→</span>
              </button>
            </article>
          </div>

          <article class="panel recent-panel">
            <div class="panel-head">
              <div>
                <div class="panel-kicker mono">RECENT ACTIVITY</div>
                <h3 class="serif">最近操作</h3>
              </div>
              <button class="text-button" @click="switchView('logs')">查看全部 →</button>
            </div>
            <div v-if="overview?.recent_audits?.length" class="activity-list">
              <div v-for="log in overview.recent_audits" :key="log.id" class="activity-row">
                <span class="activity-dot"></span>
                <span class="activity-action">{{ actionLabel(log.action) }}</span>
                <span class="activity-target mono">{{ log.target_type }} / {{ log.target_id || '—' }}</span>
                <span class="activity-time">{{ formatTime(log.created_at) }}</span>
              </div>
            </div>
            <div v-else class="empty-block">还没有操作记录。</div>
          </article>
        </section>

        <section v-else-if="activeView === 'users'" class="view">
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

        <section v-else-if="activeView === 'community'" class="view">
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

        <section v-else-if="activeView === 'colors'" class="view">
          <div class="toolbar">
            <div>
              <div class="toolbar-title serif">甲油胶颜色库</div>
              <div class="toolbar-sub">颜色会出现在用户的创作台，色号会进入作品配方。</div>
            </div>
            <div class="toolbar-spacer"></div>
            <span class="table-caption">显示 {{ filteredColors.length }} / {{ colors.length }} 个色号</span>
            <button class="primary-button small" @click="openColorModal()">＋ 新增颜色</button>
          </div>
          <div class="list-filters">
            <input v-model="colorQuery" aria-label="搜索色号或名称" placeholder="搜索色号或名称" />
            <label>色系 <select v-model="colorFamily"><option value="">全部</option><option v-for="(label, value) in colorFamilies" :key="value" :value="value">{{ label }}</option></select></label>
            <label>材质 <select v-model="colorFinish"><option value="">全部</option><option v-for="(label, value) in finishes" :key="value" :value="value">{{ label }}</option></select></label>
            <label>状态 <select v-model="colorStatus"><option value="">全部</option><option value="active">上架</option><option value="hidden">下架</option></select></label>
          </div>

          <div class="color-grid-card">
            <div v-for="color in filteredColors" :key="color.id" class="color-admin-card">
              <ColorSwatch :hex="color.hex" :finish="color.finish" />
              <div class="color-admin-copy">
                <div class="color-code mono">{{ color.code }}</div>
                <div class="cell-title">{{ color.name }}</div>
                <div class="color-family">{{ familyLabel(color.color_family) }} · {{ finishLabel(color.finish) }}</div>
                <div v-if="color.is_new" class="color-new">本期新色</div>
              </div>
              <div class="color-admin-actions">
                <span class="status-badge" :class="`status-${color.status}`">{{ color.status === 'active' ? '上架' : '下架' }}</span>
                <div class="color-buttons">
                  <button class="table-button" @click="openColorModal(color)">编辑</button>
                  <button class="table-button" @click="toggleColorStatus(color)">
                    {{ color.status === 'active' ? '下架' : '上架' }}
                  </button>
                </div>
              </div>
            </div>
          </div>
          <div v-if="!filteredColors.length" class="empty-block">没有符合条件的色号。</div>
        </section>

        <SalonReview v-else-if="activeView === 'salon'" :key="salonRefresh" />
        <TryonOperations v-else-if="activeView === 'tryon'" :key="tryonUserId ?? 'all'" ref="tryonOperations" :initial-user-id="tryonUserId"
          @session-error="handleError" />
        <section v-else-if="activeView === 'logs'" class="view">
          <div class="toolbar">
            <div>
              <div class="toolbar-title serif">操作记录</div>
              <div class="toolbar-sub">只读审计日志，所有高风险操作都记录操作人、时间与对象。</div>
            </div>
            <div class="toolbar-spacer"></div>
            <span class="table-caption">共 {{ pages.logs.total }} 条记录</span>
          </div>

          <div class="table-card">
            <table>
              <thead>
                <tr>
                  <th>时间</th>
                  <th>操作</th>
                  <th>对象</th>
                  <th>管理员</th>
                  <th>IP</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="log in logs" :key="log.id">
                  <td class="mono cell-muted">{{ formatDateTime(log.created_at) }}</td>
                  <td><span class="audit-action">{{ actionLabel(log.action) }}</span></td>
                  <td class="mono">{{ log.target_type || '—' }} / {{ log.target_id || '—' }}</td>
                  <td>#{{ log.admin_id }}</td>
                  <td class="mono cell-muted">{{ log.ip || '—' }}</td>
                </tr>
              </tbody>
            </table>
            <div v-if="!logs.length" class="empty-block">还没有操作记录。</div>
          </div>
          <PageControls v-bind="pages.logs" @change="goToPage('logs', $event)" />
        </section>

        <div class="content-bottom">
          <span>甲语 NAILTALE · ADMIN CONSOLE</span>
          <span>第一版 · 单管理员</span>
        </div>
      </div>
    </main>

    <div v-if="colorModalOpen" class="modal-backdrop" @click.self="colorModalOpen = false">
      <div class="modal-card color-modal">
        <div class="modal-head">
          <div>
            <div class="panel-kicker mono">{{ editingColorId ? 'EDIT COLOR' : 'NEW COLOR' }}</div>
            <h3 class="serif">{{ editingColorId ? '编辑颜色' : '新增颜色' }}</h3>
          </div>
          <button class="icon-button" @click="colorModalOpen = false">×</button>
        </div>
        <div class="form-grid">
          <label>
            <span>色号</span>
            <input v-model="colorForm.code" :disabled="Boolean(editingColorId)" class="modal-input mono" />
          </label>
          <label>
            <span>名称</span>
            <input v-model="colorForm.name" class="modal-input" />
          </label>
          <label>
            <span>品牌</span>
            <input v-model="colorForm.brand" class="modal-input" />
          </label>
          <label>
            <span>颜色</span>
            <div class="hex-field">
              <input v-model="colorForm.hex" class="modal-input mono" />
              <input v-model="colorForm.hex" class="color-picker" type="color" />
            </div>
          </label>
          <label>
            <span>色系</span>
            <select v-model="colorForm.color_family" class="modal-input">
              <option v-for="(label, value) in colorFamilies" :key="value" :value="value">{{ label }}</option>
            </select>
          </label>
          <label>
            <span>质感</span>
            <select v-model="colorForm.finish" class="modal-input">
              <option v-for="(label, value) in finishes" :key="value" :value="value">{{ label }}</option>
            </select>
          </label>
          <label>
            <span>状态</span>
            <select v-model="colorForm.status" class="modal-input">
              <option value="active">上架</option>
              <option value="hidden">下架</option>
            </select>
          </label>
          <label>
            <span>排序</span>
            <input v-model.number="colorForm.sort_order" type="number" class="modal-input" />
          </label>
        </div>
        <div class="color-edit-preview">
          <ColorSwatch :hex="colorForm.hex" :finish="colorForm.finish" />
          <label><input v-model="colorForm.is_new" type="checkbox" /> 加入创作页「本期新色」</label>
        </div>
        <div v-if="modalError" class="form-error" role="alert">{{ modalError }}</div>
        <div class="modal-actions">
          <button class="ghost-button" @click="colorModalOpen = false">取消</button>
          <button class="primary-button" :disabled="savingColor" @click="saveColor">
            {{ savingColor ? '保存中…' : editingColorId ? '保存修改' : '创建颜色' }}
          </button>
        </div>
      </div>
    </div>

    <dialog ref="reviewDialog" class="review-dialog" aria-labelledby="review-title" @close="clearReview" @cancel="reviewSaving && $event.preventDefault()">
      <div class="modal-head">
        <h3 id="review-title" class="serif">{{ reviewHeading }}</h3>
        <button class="icon-button" aria-label="关闭详情" :disabled="reviewSaving" @click="reviewDialog.close()">×</button>
      </div>
      <p v-if="reviewError" class="form-error" role="alert">{{ reviewError }}</p>
      <p v-if="reviewLoading" role="status">正在加载详情…</p>
      <template v-if="reviewData && review.kind === 'phone'">
        <p class="revealed-user-phone mono">{{ reviewData.phone }}</p>
        <p class="cell-muted">本次查看已记入操作记录。</p>
      </template>
      <template v-else-if="reviewData && review.kind === 'membership'">
        <dl class="review-balances">
          <div><dt>免费试戴余额</dt><dd>{{ reviewData.free_remaining }} 次</dd></div>
          <div><dt>会员试戴余额</dt><dd>{{ reviewData.member_remaining }} 次</dd></div>
          <div><dt>有效期至</dt><dd>{{ formatDateTime(reviewData.expires_at) }}</dd></div>
        </dl>
        <h4>最近 10 笔会员订单</h4>
        <ul v-if="reviewData.orders.length" class="review-orders">
          <li v-for="order in reviewData.orders" :key="order.id">
            <strong>{{ order.paid_at ? '模拟已支付' : '待模拟支付' }}</strong>
            <span>¥{{ (order.price_cents / 100).toFixed(2) }} · {{ formatDateTime(order.created_at) }}</span>
          </li>
        </ul>
        <p v-else class="cell-muted">暂无会员订单。</p>
      </template>
      <template v-else-if="reviewData">
        <p v-if="review.kind === 'reports'" class="review-reason"><strong>举报原因</strong> {{ review.item.reason }}</p>
        <div v-if="reviewData.post">
          <h4>{{ reviewData.post.title }}</h4>
          <p class="cell-muted">{{ reviewData.post.author?.nickname }} · {{ postStatusLabel(reviewData.post.status) }}</p>
          <p class="review-caption">{{ reviewData.post.caption }}</p>
          <div v-if="reviewPhotos.length" class="review-gallery">
            <a v-for="(url, i) in reviewPhotos" :key="i" :href="url" target="_blank" rel="noopener noreferrer">
              <img :src="url" :alt="`作品原图 ${i + 1}`" />
            </a>
          </div>
        </div>
        <p v-else class="cell-muted">原帖已不可查看。</p>
        <blockquote v-if="reviewData.comment">
          <strong>被举报评论 · {{ commentStatusLabel(reviewData.comment.status) }}</strong>
          <p class="review-caption">{{ reviewData.comment.content }}</p>
        </blockquote>
        <template v-if="review.kind === 'reports'">
          <label v-if="review.item.status === 'pending'" class="review-note">处理备注
            <textarea v-model="reviewNote" class="modal-input" rows="3" maxlength="500" placeholder="填写处理依据（选填）"></textarea>
          </label>
          <p v-else-if="reviewData.note" class="review-caption"><strong>处理备注</strong> {{ reviewData.note }}</p>
          <div v-if="review.item.status === 'pending'" class="modal-actions">
            <button class="ghost-button" :disabled="reviewSaving" @click="saveReport('rejected')">驳回</button>
            <button class="ghost-button" :disabled="reviewSaving" @click="saveReport('resolved')">标记已处理</button>
            <button v-if="canHideReportTarget" class="primary-button" :disabled="reviewSaving" @click="saveReport('resolved', true)">下架内容并处理</button>
          </div>
        </template>
        <div v-else-if="['published', 'hidden'].includes(reviewData.post?.status)" class="modal-actions">
          <button class="primary-button" :disabled="reviewSaving" @click="reviewPostStatus">{{ reviewData.post.status === 'published' ? '下架作品' : '恢复作品' }}</button>
        </div>
      </template>
    </dialog>

    <div v-if="quotaModalOpen" class="modal-backdrop" @click.self="quotaModalOpen = false">
      <div class="modal-card quota-modal">
        <div class="modal-head">
          <div>
            <div class="panel-kicker mono">USER QUOTA</div>
            <h3 class="serif">调整免费试戴额度</h3>
          </div>
          <button class="icon-button" @click="quotaModalOpen = false">×</button>
        </div>
        <p class="modal-copy">为 <strong>{{ quotaUser?.nickname }}</strong> 调整剩余 AI 试戴次数。不会展示或修改该用户的私密素材。</p>
        <label class="quota-field">
          <span>剩余次数</span>
          <input v-model.number="quotaDraft" type="number" min="0" max="1000" class="modal-input" />
        </label>
        <div class="modal-actions">
          <button class="ghost-button" @click="quotaModalOpen = false">取消</button>
          <button class="primary-button" :disabled="savingQuota" @click="saveQuota">
            {{ savingQuota ? '保存中…' : '保存额度' }}
          </button>
        </div>
      </div>
    </div>

    <transition name="toast">
      <div v-if="toastMessage" class="toast-message">
        <span class="toast-dot"></span>{{ toastMessage }}
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { getToken, login, request, reviewImage, setToken } from './api'
import ColorSwatch from './ColorSwatch.vue'
import PageControls from './PageControls.vue'
import SalonReview from './SalonReview.vue'
import TryonOperations from './TryonOperations.vue'

const isDev = import.meta.env.DEV
const admin = ref(null)
const loggingIn = ref(false)
const loginError = ref('')
const loginForm = reactive({
  username: 'admin',
  password: isDev ? 'NailAdmin!2026' : '',
})

const activeView = ref('overview')
const salonRefresh = ref(0)
const tryonOperations = ref(null)
const tryonUserId = ref(null)
const loading = ref(false)
const actionError = ref('')
const toastMessage = ref('')
let toastTimer = null

const overview = ref(null)
const users = ref([])
const userQuery = ref('')
const userSearch = ref('')
const posts = ref([])
const comments = ref([])
const reports = ref([])
const communityTab = ref('posts')
const reportStatus = ref('pending')
const colors = ref([])
const logs = ref([])
const lists = { users, posts, comments, reports, logs }
const pages = reactive(Object.fromEntries(
  Object.keys(lists).map(key => [key, { page: 1, total: 0, limit: key === 'logs' ? 50 : 30, busy: false }]),
))
const listRequests = {}
const rebuilding = ref(false)
const colorQuery = ref('')
const colorFamily = ref('')
const colorFinish = ref('')
const colorStatus = ref('')
const filteredColors = computed(() => {
  const query = colorQuery.value.trim().toLowerCase()
  return colors.value.filter(color =>
    (!query || [color.code, color.name].some(value => value.toLowerCase().includes(query))) &&
    (!colorFamily.value || color.color_family === colorFamily.value) &&
    (!colorFinish.value || color.finish === colorFinish.value) &&
    (!colorStatus.value || color.status === colorStatus.value))
})
const reviewDialog = ref(null)
const review = ref(null)
const reviewData = ref(null)
const reviewNote = ref('')
const reviewError = ref('')
const reviewLoading = ref(false)
const reviewSaving = ref(false)
let reviewRequest = 0
const reviewHeading = computed(() => ({
  membership: review.value?.item.nickname + ' · 会员与订单',
  phone: review.value?.item.nickname + ' · 手机号',
  posts: '作品详情',
  reports: '举报详情',
})[review.value?.kind] || '详情')
const reviewPhotos = computed(() => (reviewData.value?.post?.images || []).map(reviewImage).filter(Boolean))
const canHideReportTarget = computed(() => reviewData.value?.has_target &&
  (reviewData.value.comment || reviewData.value.post)?.status === 'published')

const colorModalOpen = ref(false)
const editingColorId = ref(null)
const modalError = ref('')
const savingColor = ref(false)
const colorForm = reactive({
  brand: 'NAILTALE',
  code: '',
  name: '',
  hex: '#D5BBA4',
  color_family: 'nude',
  finish: 'gloss',
  status: 'active',
  sort_order: 0,
  is_new: false,
})

const quotaModalOpen = ref(false)
const quotaUser = ref(null)
const quotaDraft = ref(0)
const savingQuota = ref(false)

const navItems = [
  { id: 'overview', label: '总览', icon: '◐', kicker: 'OVERVIEW', title: '运营总览' },
  { id: 'users', label: '用户', icon: '◌', kicker: 'MEMBERS', title: '用户管理' },
  { id: 'community', label: '社区审核', icon: '◫', kicker: 'COMMUNITY', title: '社区审核' },
  { id: 'colors', label: '颜色库', icon: '◍', kicker: 'GEL LIBRARY', title: '颜色库' },
  { id: 'salon', label: '商家审核', icon: '◇', kicker: 'NAIL STUDIOS', title: '商家审核' },
  { id: 'tryon', label: 'AI 试戴任务', icon: '✦', kicker: 'AI TRY-ON', title: 'AI 试戴任务' },
  { id: 'logs', label: '操作记录', icon: '✧', kicker: 'AUDIT TRAIL', title: '操作记录' },
]

const colorFamilies = {
  nude: '裸色',
  rose: '玫瑰',
  red: '红色',
  caramel: '焦糖',
  earth: '大地',
  cool: '冷调',
  green: '绿色',
  dark: '深色',
  special: '特别',
}

const finishes = {
  gloss: '亮面',
  cat: '猫眼',
  matte: '磨砂',
  french: '法式',
  chrome: '镜面',
  pearl: '贝母',
  glitter: '碎钻',
}

const currentPage = computed(() => navItems.find((item) => item.id === activeView.value) || navItems[0])
const todayLabel = computed(() =>
  new Date().toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai', year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' }),
)
const indexPercent = computed(() => {
  if (!overview.value) return 0
  const done = overview.value.stats.index_done || 0
  const pending = overview.value.stats.index_pending || 0
  return done + pending === 0 ? 0 : Math.round((done / (done + pending)) * 100)
})
const statCards = computed(() => {
  const stats = overview.value?.stats || {}
  return [
    { key: 'users', icon: '◌', label: '注册用户', value: stats.total_users || 0, note: `今日 +${stats.new_users_today || 0}` },
    { key: 'posts', icon: '◫', label: '公开作品', value: stats.published_posts || 0, note: '社区可试戴内容' },
    { key: 'reports', icon: '◇', label: '待处理举报', value: stats.pending_reports || 0, note: '需要审核关注' },
    { key: 'generations', icon: '✦', label: '今日试戴提交 · 北京时间', value: stats.generations_today || 0,
      note: `成功 ${stats.generations_succeeded_today || 0} · 失败 ${stats.generations_failed_today || 0}` },
  ]
})

async function submitLogin() {
  loginError.value = ''
  loggingIn.value = true
  try {
    const result = await login(loginForm.username.trim(), loginForm.password)
    setToken(result.access_token)
    admin.value = result.admin
    await loadOverview()
  } catch (error) {
    loginError.value = error.message || '登录失败'
  } finally {
    loggingIn.value = false
  }
}

async function restoreSession() {
  if (!getToken()) return
  try {
    admin.value = await request('/admin/me')
    await loadOverview()
  } catch {
    logout()
  }
}

function logout() {
  reviewDialog.value?.close()
  clearReview()
  setToken('')
  admin.value = null
  overview.value = null
  userQuery.value = ''
  userSearch.value = ''
  users.value = []
  tryonUserId.value = null
  activeView.value = 'overview'
}

function switchView(view, userId = null) {
  if (view === 'tryon') tryonUserId.value = userId
  activeView.value = view
  actionError.value = ''
  loadCurrent()
}

function refreshCurrent() {
  loadCurrent()
}

function openTryonJobs(userId) {
  switchView('tryon', userId)
}

let currentLoad = 0
async function loadCurrent() {
  if (!admin.value) return
  const id = ++currentLoad
  loading.value = true
  const view = activeView.value
  try {
    if (view === 'overview') await loadOverview()
    else if (view === 'colors') await loadColors()
    else if (view === 'salon') salonRefresh.value++
    else if (view === 'tryon') await tryonOperations.value?.refresh()
    else await loadPage(view === 'community' ? communityTab.value : view)
  } catch (error) {
    handleError(error)
  } finally {
    if (id === currentLoad) loading.value = false
  }
}

async function loadOverview() {
  overview.value = await request('/admin/overview')
}

function openPendingReports() {
  communityTab.value = 'reports'
  reportStatus.value = 'pending'
  pages.reports.page = 1
  switchView('community')
}

function switchCommunity(tab) {
  communityTab.value = tab
  actionError.value = ''
  loadCurrent()
}

async function goToPage(key, page) {
  if (key === 'users') userSearch.value = userQuery.value.trim()
  actionError.value = ''
  try {
    await loadPage(key, page)
  } catch (error) {
    handleError(error)
  }
}

async function loadPage(key, target = pages[key].page) {
  const page = pages[key]
  const ticket = Symbol(key)
  listRequests[key] = ticket
  const token = getToken()
  const filters = new URLSearchParams({ limit: page.limit, offset: (target - 1) * page.limit })
  const phone = key === 'users' && isPhoneSearch(userSearch.value) ? userSearch.value.replace(/[ -]/g, '') : ''
  if (key === 'users' && userSearch.value && !phone) filters.set('q', userSearch.value)
  if (key === 'reports' && reportStatus.value) filters.set('status', reportStatus.value)
  page.busy = true
  try {
    const endpoint = key === 'logs' ? 'audit-logs' : key
    const data = phone
      ? await request('/admin/users/phone-lookup', { method: 'POST', body: { phone } })
      : await request(`/admin/${endpoint}?${filters}`)
    if (listRequests[key] !== ticket || getToken() !== token) return
    const lastPage = Math.max(1, Math.ceil(data.total / page.limit))
    if (target > lastPage) return await loadPage(key, lastPage)
    lists[key].value = data[key]
    page.total = data.total
    page.page = target
  } catch (error) {
    if (listRequests[key] === ticket && getToken() === token) throw error
  } finally {
    if (listRequests[key] === ticket) page.busy = false
  }
}

function isPhoneSearch(value) {
  return /^(?:\+86)?1[3-9][0-9]{9}$/.test(value.replace(/[ -]/g, ''))
}

async function loadColors() {
  const data = await request('/admin/colors')
  colors.value = data.colors || []
}

function handleError(error) {
  if (error.status === 401 || error.status === 403) {
    logout()
    loginError.value = '登录已失效，请重新进入。'
    return
  }
  actionError.value = error.message || '请求失败'
}

function showToast(message) {
  toastMessage.value = message
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toastMessage.value = ''
  }, 2400)
}

async function toggleUserStatus(user) {
  try {
    const status = user.status === 'active' ? 'disabled' : 'active'
    await request(`/admin/users/${user.id}`, { method: 'PATCH', body: { status } })
    user.status = status
    showToast(status === 'active' ? '用户已恢复' : '用户已禁用')
    await loadOverview()
  } catch (error) {
    handleError(error)
  }
}

function openQuota(user) {
  quotaUser.value = user
  quotaDraft.value = user.generation_quota
  quotaModalOpen.value = true
}

async function saveQuota() {
  if (!quotaUser.value) return
  savingQuota.value = true
  try {
    await request(`/admin/users/${quotaUser.value.id}`, {
      method: 'PATCH',
      body: { generation_quota: Number(quotaDraft.value) || 0 },
    })
    quotaUser.value.generation_quota = Number(quotaDraft.value) || 0
    quotaModalOpen.value = false
    showToast('生成额度已更新')
  } catch (error) {
    handleError(error)
  } finally {
    savingQuota.value = false
  }
}

async function toggleFeatured(post) {
  try {
    await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { featured: !post.featured } })
    post.featured = !post.featured
    showToast(post.featured ? '已设为精选' : '已取消精选')
  } catch (error) {
    handleError(error)
  }
}

async function togglePostStatus(post) {
  try {
    const next = post.status === 'published' ? 'hidden' : 'published'
    const result = await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { status: next } })
    post.status = result.status
    post.embedding_status = result.embedding_status
    showToast(next === 'published' ? '作品已恢复' : '作品已下架')
  } catch (error) {
    handleError(error)
  }
}

async function toggleCommentStatus(comment) {
  try {
    const next = comment.status === 'published' ? 'hidden' : 'published'
    await request(`/admin/comments/${comment.id}`, { method: 'PATCH', body: { status: next } })
    comment.status = next
    showToast(next === 'published' ? '评论已恢复' : '评论已隐藏')
  } catch (error) {
    handleError(error)
  }
}

function clearReview() {
  reviewRequest += 1
  review.value = null
  reviewData.value = null
  reviewLoading.value = false
  reviewSaving.value = false
  reviewError.value = ''
}

async function showReview(kind, item) {
  clearReview()
  const ticket = reviewRequest
  review.value = { kind, item }
  reviewNote.value = ''
  reviewLoading.value = true
  reviewDialog.value.showModal()
  const route = kind === 'phone' || kind === 'membership' ? `users/${item.id}/${kind}` : `${kind}/${item.id}`
  try {
    const data = await request(`/admin/${route}`, kind === 'phone' ? { method: 'POST' } : undefined)
    if (ticket === reviewRequest) reviewData.value = kind === 'posts' ? { post: data } : data
  } catch (error) {
    if (ticket === reviewRequest) showReviewError(error)
  } finally {
    if (ticket === reviewRequest) reviewLoading.value = false
  }
}

function showReviewError(error) {
  if ([401, 403].includes(error.status)) handleError(error)
  else reviewError.value = error.message || '加载失败'
}

async function saveReport(status, hideTarget = false) {
  if (reviewSaving.value) return
  const { item } = review.value
  const ticket = reviewRequest
  reviewSaving.value = true
  reviewError.value = ''
  try {
    const body = { status, hide_target: hideTarget, note: reviewNote.value }
    await request(`/admin/reports/${item.id}`, { method: 'PATCH', body })
    if (ticket !== reviewRequest) return
    reviewDialog.value.close()
    showToast(hideTarget ? '内容已下架，举报已处理' : status === 'resolved' ? '举报已处理' : '举报已驳回')
    await Promise.all([loadOverview(), loadPage('reports')])
  } catch (error) {
    if (reviewDialog.value?.open && ticket === reviewRequest) showReviewError(error)
    else if (admin.value) handleError(error)
  } finally {
    if (ticket === reviewRequest) reviewSaving.value = false
  }
}

async function reviewPostStatus() {
  if (reviewSaving.value) return
  const post = reviewData.value.post
  const ticket = reviewRequest
  const status = post.status === 'published' ? 'hidden' : 'published'
  reviewSaving.value = true
  reviewError.value = ''
  try {
    await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { status } })
    if (ticket !== reviewRequest) return
    post.status = status
    showToast(status === 'published' ? '作品已恢复' : '作品已下架')
    if (communityTab.value === 'posts') await loadPage('posts')
  } catch (error) {
    if (ticket === reviewRequest) showReviewError(error)
  } finally {
    if (ticket === reviewRequest) reviewSaving.value = false
  }
}

async function rebuildIndex() {
  rebuilding.value = true
  try {
    const result = await request('/admin/index/rebuild', { method: 'POST' })
    showToast(result.failed
      ? `索引已写入 ${result.indexed} 条，失败 ${result.failed} 条，可重建重试`
      : `索引已重建：${result.indexed} 条作品`)
    await loadOverview()
  } catch (error) {
    handleError(error)
  } finally {
    rebuilding.value = false
  }
}

function openColorModal(color = null) {
  modalError.value = ''
  editingColorId.value = color?.id || null
  Object.assign(colorForm, {
    brand: color?.brand || 'NAILTALE',
    code: color?.code || '',
    name: color?.name || '',
    hex: color?.hex || '#D5BBA4',
    color_family: color?.color_family || 'nude',
    finish: color?.finish || 'gloss',
    status: color?.status || 'active',
    sort_order: color?.sort_order || 0,
    is_new: Boolean(color?.is_new),
  })
  colorModalOpen.value = true
}

async function saveColor() {
  modalError.value = ''
  if (!colorForm.code.trim() || !colorForm.name.trim() || !/^#[0-9a-fA-F]{6}$/.test(colorForm.hex)) {
    modalError.value = '请填写有效的色号、名称和十六进制颜色。'
    return
  }
  savingColor.value = true
  try {
    if (editingColorId.value) {
      const body = {
        brand: colorForm.brand,
        name: colorForm.name,
        hex: colorForm.hex,
        color_family: colorForm.color_family,
        finish: colorForm.finish,
        status: colorForm.status,
        sort_order: Number(colorForm.sort_order) || 0,
        is_new: colorForm.is_new,
      }
      await request(`/admin/colors/${editingColorId.value}`, { method: 'PATCH', body })
    } else {
      await request('/admin/colors', {
        method: 'POST',
        body: {
          ...colorForm,
          sort_order: Number(colorForm.sort_order) || 0,
        },
      })
    }
    colorModalOpen.value = false
    showToast(editingColorId.value ? '颜色已更新' : '颜色已创建')
    await loadColors()
  } catch (error) {
    modalError.value = error.message || '保存失败'
  } finally {
    savingColor.value = false
  }
}

async function toggleColorStatus(color) {
  try {
    const status = color.status === 'active' ? 'hidden' : 'active'
    await request(`/admin/colors/${color.id}`, { method: 'PATCH', body: { status } })
    color.status = status
    showToast(status === 'active' ? '颜色已上架' : '颜色已下架')
  } catch (error) {
    handleError(error)
  }
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${date.getFullYear()}/${String(date.getMonth() + 1).padStart(2, '0')}/${String(date.getDate()).padStart(2, '0')}`
}

function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${formatDate(value)} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function userStatusLabel(value) {
  return { active: '正常', disabled: '已禁用', deleted: '已注销' }[value] || value
}

function postStatusLabel(value) {
  return { published: '已发布', hidden: '已下架', deleted: '已删除', draft: '草稿' }[value] || value
}

function commentStatusLabel(value) {
  return { published: '公开', hidden: '已隐藏', deleted: '已删除' }[value] || value
}

function reportStatusLabel(value) {
  return { pending: '待处理', resolved: '已处理', rejected: '已驳回' }[value] || value
}

function indexLabel(value) {
  return { indexed: '已索引', pending: '待索引', failed: '失败', hidden: '已移除', none: '未索引' }[value] || value
}

function actionLabel(action) {
  const map = {
    'admin.login': '登录后台',
    'user.update': '调整用户',
    'user.phone_view': '查看用户手机号',
    'post.update': '处理作品',
    'comment.update': '处理评论',
    'report.update': '处理举报',
    'salon_merchant.review': '审核商家',
    'color.create': '新增颜色',
    'color.update': '编辑颜色',
    'index.rebuild': '重建索引',
  }
  return map[action] || action
}

function familyLabel(value) {
  return colorFamilies[value] || value
}

function finishLabel(value) {
  return finishes[value] || value
}

onMounted(restoreSession)
</script>

<style scoped>
.user-phone-cell { white-space: nowrap; }
.user-phone-cell .table-button { margin-left: 6px; }
.revealed-user-phone { margin: 10px 0; font-size: 26px; font-variant-numeric: tabular-nums; }
.list-filters, .list-pages, .color-edit-preview {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 14px;
}
.list-filters { margin: 0 0 16px; }
.list-filters label, .color-edit-preview label { display: inline-flex; align-items: center; gap: 6px; }
.list-filters input, .list-filters select {
  min-height: 38px;
  border: 1px solid var(--line);
  border-radius: 9px;
  padding: 6px 10px;
  background: var(--paper);
  color: var(--ink);
  font: inherit;
}
.list-filters input { width: min(240px, 100%); }
.list-pages { justify-content: flex-end; margin-top: 16px; color: var(--muted); }
.list-pages span { margin-right: auto; }
.color-edit-preview { margin-top: 14px; }
.color-new { color: #7e4b24; font-size: 11px; margin-top: 3px; }
.post-cover { width: 42px; height: 46px; object-fit: cover; border-radius: 10px; flex: none; }
.post-title-link { text-align: left; }
.review-dialog {
  width: min(620px, calc(100% - 28px));
  max-height: min(86vh, 780px);
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 22px;
  background: var(--paper);
  color: var(--ink);
}
.review-dialog::backdrop { background: #231a16a0; }
.review-dialog h4 { margin: 16px 0 6px; font-size: 16px; }
.review-caption { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.65; }
.review-gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(105px, 1fr)); gap: 8px; }
.review-gallery img { display: block; width: 100%; height: 115px; object-fit: cover; border-radius: 9px; }
.review-dialog blockquote { margin: 16px 0; padding: 10px 14px; border-left: 3px solid var(--gold); background: var(--cream); }
.review-note { display: grid; gap: 6px; margin-top: 14px; }
.review-note textarea { height: auto; min-height: 72px; resize: vertical; }
.review-balances { display: flex; flex-wrap: wrap; gap: 12px 28px; }
.review-balances dd { margin: 4px 0 0; font-weight: 650; }
.review-orders { padding: 0; list-style: none; }
.review-orders li { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 5px; padding: 9px 0; border-bottom: 1px solid var(--line); }
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(420px, 0.94fr) 1.06fr;
  background: var(--cream);
}

.login-art {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  padding: 42px 52px;
  background:
    radial-gradient(circle at 78% 10%, rgba(136, 91, 57, 0.3), transparent 38%),
    radial-gradient(circle at 8% 100%, rgba(125, 67, 63, 0.24), transparent 45%),
    #1c1511;
  color: #f4e6d6;
  display: flex;
  flex-direction: column;
}

.login-orb {
  position: absolute;
  border: 1px solid rgba(215, 180, 139, 0.14);
  border-radius: 50%;
  pointer-events: none;
}

.orb-a {
  width: 520px;
  height: 520px;
  right: -160px;
  top: -190px;
}

.orb-b {
  width: 330px;
  height: 330px;
  right: -58px;
  top: -88px;
}

.login-brand {
  position: relative;
  z-index: 2;
}

.login-brand-cn {
  font-size: 22px;
  letter-spacing: 8px;
  color: #f5e9db;
}

.login-brand-en {
  margin-top: 5px;
  font-size: 8px;
  letter-spacing: 5px;
  color: #b98f62;
}

.login-art-content {
  position: relative;
  z-index: 2;
  margin-top: auto;
  margin-bottom: auto;
  padding: 50px 0 150px;
}

.login-kicker {
  display: flex;
  align-items: center;
  gap: 9px;
  font-family: 'Manrope', sans-serif;
  font-size: 7px;
  letter-spacing: 2.2px;
  color: #bea184;
}

.login-kicker span {
  width: 22px;
  height: 1px;
  background: #b98b5d;
}

.login-art h1 {
  margin: 22px 0 0;
  font-size: clamp(42px, 4vw, 58px);
  font-weight: 400;
  line-height: 1.4;
  letter-spacing: 2px;
  color: #f5e9da;
}

.login-art h1 em {
  color: #d4af83;
  font-style: italic;
}

.login-art p {
  margin: 22px 0 0;
  font-size: 11px;
  line-height: 2;
  color: #a7927f;
  letter-spacing: 0.3px;
}

.login-nails {
  position: absolute;
  z-index: 1;
  right: 12%;
  top: 20%;
  width: 210px;
  height: 320px;
  opacity: 0.9;
}

.login-nail {
  position: absolute;
  width: 58px;
  height: 128px;
  border-radius: 50% 50% 37% 37% / 55% 55% 45% 45%;
  border: 1px solid rgba(255, 243, 228, 0.18);
  box-shadow: 0 22px 40px rgba(0, 0, 0, 0.28);
}

.nail-a {
  left: 5px;
  top: 65px;
  transform: rotate(-24deg);
  background: linear-gradient(145deg, #e7c8ad, #b07b59);
}

.nail-b {
  left: 83px;
  top: 5px;
  width: 63px;
  height: 144px;
  transform: rotate(-4deg);
  background: linear-gradient(145deg, #4c3630, #2a1c18);
}

.nail-c {
  right: 1px;
  top: 95px;
  transform: rotate(22deg);
  background: linear-gradient(145deg, #d4a6a1, #995f5d);
}

.login-art-footer {
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  font-family: 'Manrope', sans-serif;
  font-size: 7px;
  letter-spacing: 1.6px;
  color: #776456;
}

.login-panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px;
  background:
    radial-gradient(circle at 85% 15%, rgba(232, 215, 196, 0.62), transparent 30%),
    var(--cream);
}

.login-card {
  width: min(400px, 100%);
}

.login-card-kicker {
  font-size: 7px;
  letter-spacing: 2.4px;
  color: var(--gold);
}

.login-card h2 {
  margin: 13px 0 0;
  font-size: 36px;
  font-weight: 400;
  letter-spacing: 2px;
  color: var(--ink);
}

.login-copy {
  margin: 9px 0 0;
  font-size: 11px;
  color: var(--muted);
  line-height: 1.8;
}

.login-form {
  margin-top: 31px;
}

.field-label {
  display: block;
  margin: 16px 0 7px;
  font-size: 9px;
  font-weight: 500;
  color: #66503e;
  letter-spacing: 0.5px;
}

.text-input,
.modal-input {
  width: 100%;
  height: 46px;
  border: 1px solid rgba(98, 71, 50, 0.16);
  border-radius: 12px;
  padding: 0 14px;
  background: rgba(255, 251, 245, 0.72);
  color: var(--ink);
  outline: none;
  transition: border-color 160ms ease, box-shadow 160ms ease;
}

.text-input:focus,
.modal-input:focus {
  border-color: rgba(168, 119, 76, 0.6);
  box-shadow: 0 0 0 3px rgba(184, 134, 85, 0.09);
}

.primary-button,
.ghost-button,
.icon-button,
.table-button,
.text-button {
  border: 0;
  background: none;
  color: inherit;
}

.primary-button {
  height: 46px;
  padding: 0 22px;
  border-radius: 23px;
  background: var(--espresso);
  color: #f9eddf;
  font-size: 10px;
  letter-spacing: 0.5px;
  box-shadow: 0 8px 18px rgba(48, 32, 21, 0.16);
  transition: transform 150ms ease, box-shadow 150ms ease;
}

.primary-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 24px rgba(48, 32, 21, 0.2);
}

.primary-button:disabled {
  opacity: 0.55;
  cursor: wait;
}

.primary-button.small {
  height: 35px;
  padding: 0 16px;
  border-radius: 18px;
  font-size: 9px;
}

.login-button {
  width: 100%;
  margin-top: 26px;
}

.form-error {
  margin-top: 12px;
  padding: 9px 11px;
  border-radius: 8px;
  background: rgba(163, 71, 74, 0.08);
  color: #93434a;
  font-size: 10px;
  line-height: 1.5;
}

.dev-hint {
  display: flex;
  gap: 6px;
  align-items: flex-start;
  margin-top: 14px;
  padding: 9px 11px;
  border-radius: 8px;
  background: rgba(219, 204, 184, 0.35);
  color: #927b65;
  font-size: 8px;
  line-height: 1.6;
}

.hint-dot {
  width: 4px;
  height: 4px;
  margin-top: 4px;
  border-radius: 50%;
  background: var(--gold);
  flex: none;
}

.admin-shell {
  display: flex;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
  background: var(--cream);
}

.sidebar {
  position: relative;
  flex: none;
  width: 242px;
  height: 100%;
  padding: 27px 18px 18px;
  background:
    radial-gradient(circle at 100% 0%, rgba(147, 101, 65, 0.22), transparent 36%),
    #1f1814;
  color: #f1e4d4;
  display: flex;
  flex-direction: column;
}

.sidebar-brand {
  padding: 0 10px 27px;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
}

.brand-mark {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 23px;
  letter-spacing: 5px;
}

.brand-sub {
  margin-top: 5px;
  font-size: 6px;
  letter-spacing: 2.4px;
  color: #9d8066;
}

.sidebar-section-label {
  padding: 0 11px;
  margin-bottom: 8px;
  font-family: 'Manrope', sans-serif;
  font-size: 6px;
  letter-spacing: 1.8px;
  color: #715f50;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.nav-button {
  width: 100%;
  height: 43px;
  padding: 0 11px;
  border: 1px solid transparent;
  border-radius: 11px;
  background: transparent;
  color: #a89480;
  display: flex;
  align-items: center;
  gap: 10px;
  text-align: left;
  transition: background 160ms ease, color 160ms ease, border-color 160ms ease;
}

.nav-button:hover {
  color: #e3d1be;
  background: rgba(255, 244, 229, 0.04);
}

.nav-button.active {
  color: #f6eadc;
  background: rgba(225, 196, 158, 0.1);
  border-color: rgba(215, 184, 146, 0.12);
}

.nav-icon {
  width: 18px;
  font-family: Georgia, serif;
  font-size: 16px;
  color: #b9956f;
  text-align: center;
}

.nav-icon-users {
  font-size: 17px;
}

.nav-label {
  flex: 1;
  font-size: 13px;
  letter-spacing: 0.4px;
}

.nav-badge {
  min-width: 16px;
  height: 16px;
  padding: 0 5px;
  border-radius: 8px;
  background: #9c5e4d;
  color: #f9e9d9;
  font-family: 'Manrope', sans-serif;
  font-size: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.sidebar-note {
  margin-top: auto;
  margin-bottom: 18px;
  padding: 11px 10px;
  border: 1px solid rgba(212, 184, 151, 0.1);
  border-radius: 10px;
  display: flex;
  gap: 7px;
  background: rgba(255, 246, 232, 0.025);
}

.sidebar-note-dot {
  flex: none;
  width: 4px;
  height: 4px;
  margin-top: 4px;
  border-radius: 50%;
  background: #b99064;
}

.sidebar-note-title {
  font-size: 8px;
  color: #c4ae97;
}

.sidebar-note-copy {
  margin-top: 4px;
  font-size: 6.5px;
  line-height: 1.7;
  color: #7c6958;
}

.sidebar-footer {
  padding-top: 16px;
  border-top: 1px solid rgba(213, 185, 153, 0.1);
  display: flex;
  align-items: center;
  gap: 8px;
}

.admin-mini {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.admin-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #7e5d46;
  color: #f4e7d8;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}

.admin-mini-copy {
  min-width: 0;
}

.admin-mini-name {
  font-size: 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: #d8c1a9;
}

.admin-mini-role {
  margin-top: 2px;
  font-size: 6px;
  color: #846e5a;
}

.logout-button {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid rgba(215, 184, 148, 0.16);
  background: transparent;
  color: #9c7f65;
  font-family: Georgia, serif;
  font-size: 15px;
}

.main-area {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(circle at 95% 0%, rgba(234, 215, 196, 0.54), transparent 23%),
    var(--cream);
}

.main-header {
  flex: none;
  min-height: 84px;
  padding: 22px 36px 15px;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
}

.page-kicker {
  font-size: 6.5px;
  letter-spacing: 2px;
  color: var(--gold);
}

.page-title {
  margin: 4px 0 0;
  font-size: 26px;
  font-weight: 500;
  letter-spacing: 1.4px;
  color: var(--ink);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-pill {
  min-height: 36px;
  padding: 0 10px;
  display: flex;
  align-items: center;
  gap: 6px;
  border-radius: 14px;
  border: 1px solid rgba(104, 80, 57, 0.12);
  background: rgba(255, 250, 242, 0.5);
  font-size: 12px;
  color: #68543f;
}

.status-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #7c8a6b;
}

.ghost-button {
  min-height: 36px;
  padding: 0 12px;
  border: 1px solid rgba(104, 80, 57, 0.16);
  border-radius: 14px;
  color: #755d49;
  font-size: 12px;
  transition: background 150ms ease;
}

.ghost-button:hover {
  background: rgba(255, 251, 245, 0.7);
}

.ghost-button.small {
  height: 32px;
  padding: 0 13px;
  font-size: 8px;
}

.ghost-button:disabled {
  opacity: 0.5;
}

.icon-button {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 1px solid rgba(104, 80, 57, 0.14);
  color: #846a54;
  font-family: Georgia, serif;
  font-size: 15px;
}

.content-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 27px 36px 20px;
}

.view {
  animation: fade-in 220ms ease;
}

.ops-inbox { display: grid; gap: 12px; }
.ops-inbox-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.ops-inbox-heading h2 { margin: 0; font-size: 24px; }
.ops-inbox-heading time { font-size: 12px; }
.ops-queues { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.ops-queue { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; text-align: left; gap: 4px 10px; padding: 13px; border: 1px solid #ddc6b3; border-radius: 11px; background: #f7eade; color: #493327; cursor: pointer; }
.ops-queue:hover { border-color: #a77b59; background: #f1e0d0; }
.ops-queue-label { font-size: 14px; font-weight: 650; }
.ops-count { grid-row: span 2; font-size: 28px; line-height: 1; font-variant-numeric: tabular-nums; }
.ops-queue-link { color: #704f3a; font-size: 12px; }

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-top: 15px;
}

.stat-card {
  padding: 15px 16px 13px;
  border: 1px solid var(--line);
  border-radius: 15px;
  background: rgba(252, 247, 239, 0.78);
}

.stat-card-top {
  display: flex;
  align-items: center;
  gap: 7px;
}

.stat-icon {
  color: var(--gold);
  font-family: Georgia, serif;
  font-size: 14px;
}

.stat-label {
  color: var(--muted);
  font-size: 13px;
}

.stat-value {
  margin-top: 12px;
  font-size: 31px;
  line-height: 1;
  color: #34261e;
}

.stat-foot {
  margin-top: 7px;
  font-size: 11px;
  color: var(--muted);
}

.overview-columns {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.75fr);
  gap: 14px;
  margin-top: 16px;
}

.panel {
  padding: 17px 18px;
  background: rgba(252, 247, 239, 0.82);
  border: 1px solid var(--line);
  border-radius: 17px;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.panel-kicker {
  color: #b3997e;
  font-size: 5.8px;
  letter-spacing: 1.7px;
}

.panel h3 {
  margin: 4px 0 0;
  font-size: 17px;
  font-weight: 500;
  letter-spacing: 0.7px;
  color: #3b2c21;
}

.soft-pill {
  height: 21px;
  padding: 0 8px;
  display: flex;
  align-items: center;
  border-radius: 11px;
  background: #efe1d1;
  color: #92735a;
  font-size: 6.5px;
}

.index-summary {
  margin-top: 19px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.index-number {
  font-size: 36px;
  line-height: 1;
  color: #5b4030;
}

.index-copy {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 7.5px;
  color: #76604e;
}

.index-copy .muted {
  color: #b19b86;
  font-size: 6.5px;
}

.index-progress {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.progress-track {
  flex: 1;
  height: 4px;
  border-radius: 4px;
  background: #eadccc;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: 4px;
  background: linear-gradient(90deg, #b78858, #d2ae83);
  transition: width 250ms ease;
}

.index-progress > span {
  color: #a2856a;
  font-size: 6px;
  letter-spacing: 1px;
  white-space: nowrap;
}

.panel-actions {
  margin-top: 17px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.panel-hint {
  color: #ab937e;
  font-size: 6.5px;
}

.quick-panel .panel-head {
  margin-bottom: 8px;
}

.quick-row {
  width: 100%;
  padding: 10px 2px;
  border: 0;
  border-bottom: 1px solid var(--line);
  background: none;
  display: flex;
  align-items: center;
  gap: 9px;
  text-align: left;
}

.quick-row:last-of-type {
  border-bottom: 0;
}

.quick-icon {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: rgba(237, 225, 212, 0.7);
  color: #9a7652;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, serif;
  font-size: 12px;
}

.quick-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.quick-copy strong {
  color: #604b3a;
  font-size: 8.5px;
  font-weight: 500;
}

.quick-copy small {
  color: #ad947f;
  font-size: 6.5px;
}

.quick-arrow {
  color: #ad8c6d;
  font-family: Georgia, serif;
  font-size: 14px;
}

.recent-panel {
  margin-top: 14px;
}

.text-button {
  padding: 0;
  color: #9b7959;
  font-size: 7px;
}

.activity-list {
  margin-top: 11px;
}

.activity-row {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 31px;
  border-top: 1px solid rgba(107, 82, 60, 0.08);
  font-size: 7.5px;
  color: #75604e;
}

.activity-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #b18358;
}

.activity-action {
  width: 90px;
}

.activity-target {
  flex: 1;
  color: #ac957e;
  font-size: 6.5px;
}

.activity-time {
  color: #ae9781;
  font-size: 6.5px;
}

.toolbar {
  min-height: 42px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 13px;
}

.toolbar-title {
  font-size: 17px;
  color: #3b2c21;
}

.toolbar-sub {
  margin-top: 3px;
  font-size: 12px;
  color: var(--muted);
}

.toolbar-spacer {
  flex: 1;
}

.search-wrap {
  width: 240px;
  min-height: 42px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  border-radius: 17px;
  border: 1px solid rgba(101, 77, 56, 0.16);
  background: rgba(255, 251, 245, 0.68);
}

.search-glyph {
  color: #9e846d;
  font-family: Georgia, serif;
  font-size: 17px;
}

.search-wrap input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: #4a3729;
  font-size: 14px;
}

.table-caption {
  color: #ab927b;
  font-size: 7px;
}

.table-card {
  overflow-x: auto;
  border-radius: 15px;
  border: 1px solid var(--line);
  background: rgba(252, 247, 239, 0.8);
}

table {
  width: 100%;
  min-width: 620px;
  border-collapse: collapse;
}

th {
  height: 39px;
  padding: 0 15px;
  background: rgba(238, 227, 214, 0.5);
  text-align: left;
  color: #67513e;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.3px;
  border-bottom: 1px solid rgba(101, 77, 55, 0.1);
}

td {
  height: 61px;
  padding: 9px 15px;
  border-bottom: 1px solid rgba(101, 77, 55, 0.075);
  color: #5f4b3a;
  font-size: 13px;
  vertical-align: middle;
}

tbody tr:last-child td {
  border-bottom: 0;
}

tbody tr:hover {
  background: rgba(255, 251, 245, 0.6);
}

.align-right {
  text-align: right;
}

.user-cell,
.post-cell {
  display: flex;
  align-items: center;
  gap: 9px;
}

.table-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff5e9;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 10px;
  flex: none;
}

.cell-title {
  color: #4b392b;
  font-size: 9px;
  line-height: 1.45;
}

.cell-title.small {
  font-size: 8px;
}

.cell-muted {
  color: #a78e78;
  font-size: 7px;
  line-height: 1.4;
}

.clamp-one {
  max-width: 260px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.post-cell .cell-muted {
  max-width: 280px;
  margin-top: 3px;
}

.post-tone {
  width: 36px;
  height: 42px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: rgba(255, 249, 240, 0.7);
  flex: none;
  overflow: hidden;
}

.post-tone-mark {
  font-size: 14px;
  opacity: 0.7;
}

.tag-line {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  margin-top: 3px;
}

.tag-line span {
  color: #ad8c6c;
  font-size: 6.5px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  height: 21px;
  padding: 0 8px;
  border-radius: 11px;
  font-size: 6.8px;
  white-space: nowrap;
}

.status-active,
.status-published,
.index-indexed {
  background: rgba(121, 137, 105, 0.12);
  color: #657556;
}

.status-disabled,
.status-hidden,
.index-hidden,
.status-deleted,
.index-failed {
  background: rgba(157, 104, 80, 0.1);
  color: #9a6c52;
}

.index-pending,
.report-pending {
  background: rgba(186, 143, 92, 0.12);
  color: #a17850;
}

.report-resolved {
  background: rgba(121, 137, 105, 0.12);
  color: #657556;
}

.report-rejected {
  background: rgba(142, 120, 104, 0.12);
  color: #8b7561;
}

.table-button {
  height: 27px;
  padding: 0 9px;
  border: 1px solid rgba(104, 78, 55, 0.14);
  border-radius: 14px;
  color: #806550;
  font-size: 7px;
  margin-left: 4px;
  transition: background 150ms ease, color 150ms ease;
}

.table-button:hover {
  background: rgba(235, 222, 207, 0.6);
}

.table-button.danger {
  color: #9c574a;
  border-color: rgba(156, 87, 74, 0.19);
}

.comment-cell {
  max-width: 300px;
  line-height: 1.6;
  font-size: 8px;
}

.segmented-tabs {
  display: inline-flex;
  padding: 3px;
  margin-bottom: 15px;
  border-radius: 15px;
  background: rgba(232, 219, 204, 0.65);
}

.segmented-tabs button {
  height: 30px;
  padding: 0 15px;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: #987f69;
  font-size: 8px;
}

.segmented-tabs button.active {
  background: var(--espresso-soft);
  color: #f5e9da;
}

.segmented-tabs span {
  margin-left: 3px;
  font-family: 'Manrope', sans-serif;
  font-size: 6.5px;
  opacity: 0.65;
}

.report-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.report-card {
  padding: 15px 17px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: rgba(252, 247, 239, 0.8);
  display: flex;
  align-items: center;
  gap: 16px;
}

.report-main {
  flex: 1;
  min-width: 0;
}

.report-top {
  display: flex;
  align-items: center;
  gap: 9px;
}

.report-id {
  color: #b2967d;
  font-size: 6px;
  letter-spacing: 1px;
}

.report-time {
  margin-left: auto;
  color: #b09983;
  font-size: 6.5px;
}

.report-title {
  margin: 8px 0 0;
  font-size: 14px;
  font-weight: 400;
  color: #4b392b;
}

.report-meta {
  display: flex;
  gap: 15px;
  margin-top: 5px;
  color: #a38b75;
  font-size: 6.8px;
}

.report-actions {
  flex: none;
  display: flex;
  gap: 6px;
  align-items: center;
}

.color-grid-card {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(235px, 1fr));
  gap: 10px;
}

.color-admin-card {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 11px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: rgba(252, 247, 239, 0.8);
}

.color-admin-swatch {
  width: 42px;
  height: 50px;
  flex: none;
  border-radius: 46% 46% 37% 37% / 38% 38% 52% 52%;
  position: relative;
  overflow: hidden;
  border: 1px solid rgba(255, 249, 239, 0.65);
  box-shadow:
    inset 0 2px 4px rgba(255, 255, 255, 0.3),
    0 3px 7px rgba(66, 44, 28, 0.12);
}

.swatch-shine {
  position: absolute;
  left: 10px;
  top: 7px;
  width: 7px;
  height: 15px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.3);
  transform: rotate(-20deg);
}

.color-admin-copy {
  flex: 1;
  min-width: 0;
}

.color-code {
  color: #ac8c6b;
  font-size: 6px;
  letter-spacing: 0.4px;
}

.color-admin-copy .cell-title {
  margin-top: 3px;
}

.color-family {
  margin-top: 3px;
  color: #a8907a;
  font-size: 6.5px;
}

.color-admin-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 7px;
}

.color-buttons {
  display: flex;
  gap: 3px;
}

.color-buttons .table-button {
  margin-left: 0;
  padding: 0 7px;
  font-size: 6.5px;
}

.audit-action {
  color: #65503f;
  font-size: 8px;
}

.content-bottom {
  display: flex;
  justify-content: space-between;
  padding: 22px 2px 2px;
  font-family: 'Manrope', sans-serif;
  font-size: 6px;
  letter-spacing: 1.2px;
  color: #b5a08a;
}

.empty-block {
  padding: 30px 15px;
  color: #ab947f;
  font-size: 8px;
  text-align: center;
}

.form-error {
  margin-top: 12px;
}

.page-error {
  margin-bottom: 14px;
  padding: 10px 13px;
  border: 1px solid rgba(163, 71, 74, 0.14);
  border-radius: 9px;
  background: rgba(163, 71, 74, 0.06);
  color: #924349;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 8px;
}

.page-error strong {
  font-weight: 500;
}

.page-error span {
  flex: 1;
  color: #a05b5f;
  font-size: 7.5px;
}

.page-error button {
  border: 0;
  background: none;
  color: #996267;
  font-size: 15px;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 80;
  background: rgba(27, 20, 15, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  animation: fade-in 160ms ease;
}

.modal-card {
  width: min(460px, calc(100vw - 40px));
  max-height: calc(100dvh - 32px);
  overflow-y: auto;
  padding: 23px;
  border-radius: 19px;
  background: var(--paper);
  box-shadow: 0 25px 70px rgba(35, 23, 14, 0.24);
  animation: modal-in 180ms ease;
}

@keyframes modal-in {
  from {
    opacity: 0;
    transform: translateY(8px) scale(0.99);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 17px;
}

.modal-head h3 {
  margin: 4px 0 0;
  font-size: 21px;
  font-weight: 500;
  letter-spacing: 0.8px;
  color: var(--ink);
}

.modal-copy {
  margin: 0 0 17px;
  color: #917a65;
  font-size: 8px;
  line-height: 1.8;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.form-grid label {
  display: flex;
  flex-direction: column;
  gap: 5px;
  color: #806751;
  font-size: 8px;
}

.modal-input {
  height: 38px;
  border-radius: 9px;
  font-size: 9px;
}

.hex-field {
  display: flex;
  align-items: center;
  gap: 7px;
}

.hex-field .modal-input {
  flex: 1;
}

.color-picker {
  width: 38px;
  height: 38px;
  padding: 2px;
  border: 1px solid rgba(98, 71, 50, 0.16);
  border-radius: 9px;
  background: var(--paper);
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 21px;
}

.quota-modal .modal-input {
  margin-top: 5px;
}

.quota-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  color: #806751;
  font-size: 8px;
}

.quota-modal .modal-actions {
  margin-top: 17px;
}

.toast-message {
  position: fixed;
  z-index: 120;
  right: 28px;
  bottom: 28px;
  min-height: 38px;
  padding: 10px 15px;
  border-radius: 20px;
  background: var(--espresso);
  color: #f7eadb;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 9px;
  box-shadow: 0 10px 28px rgba(49, 32, 20, 0.2);
}

.toast-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #cba16f;
}

.toast-enter-active,
.toast-leave-active {
  transition: opacity 180ms ease, transform 180ms ease;
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(5px);
}

@media (max-width: 1180px) {
  .sidebar {
    width: 210px;
  }

  .main-header {
    padding-left: 24px;
    padding-right: 24px;
  }

  .content-scroll {
    padding-left: 24px;
    padding-right: 24px;
  }

  .overview-columns {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 920px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .login-art {
    display: none;
  }

  .login-panel {
    padding: 28px;
  }

  .admin-shell {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    height: auto;
    flex-direction: row;
    align-items: center;
    gap: 12px;
    padding: calc(8px + env(safe-area-inset-top)) 12px 8px;
  }

  .sidebar-brand {
    flex: none;
    padding: 0 0 0 3px;
  }

  .brand-mark {
    font-size: 18px;
  }

  .brand-sub,
  .sidebar-section-label,
  .sidebar-note,
  .sidebar-footer {
    display: none;
  }

  .sidebar-nav {
    flex: 1;
    min-width: 0;
    flex-direction: row;
    overflow-x: auto;
  }

  .nav-button {
    width: auto;
    flex: none;
    padding: 0 11px;
    white-space: nowrap;
  }

  .main-area {
    min-height: 0;
  }

  .main-header {
    min-height: 70px;
    align-items: center;
    gap: 8px;
    padding-block: 10px;
  }

  .page-title {
    font-size: 23px;
  }

  .content-scroll {
    padding-block: 16px 20px;
  }
}

@media (max-width: 620px) {
  .main-header,
  .content-scroll {
    padding-inline: 14px;
  }

  .main-header .status-pill {
    display: none;
  }

  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
  }

  .ops-queue { padding: 9px; gap: 4px; }
  .ops-count { font-size: 22px; }

  .toolbar {
    align-items: flex-start;
  }

  .toolbar-spacer {
    display: none;
  }

  .search-wrap {
    width: 100%;
  }

  .sidebar .nav-button {
    min-height: 44px;
    padding-inline: 9px;
  }

  .sidebar .nav-icon {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .view,
  .modal-backdrop,
  .modal-card {
    animation: none;
  }
}
</style>
