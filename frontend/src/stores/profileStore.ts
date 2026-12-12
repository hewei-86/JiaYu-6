import type { Author } from '../types'
import { changeMyPassword, setAuthToken, fetchUserProfile, lookupRemoteUser, toggleRemoteFollow, updateMyProfile } from '../services/api'
import { runtime, CURRENT_USER, state, showToast } from './core'

export async function saveMyProfile(profile: { nickname: string; bio: string; avatar_data?: string }) {
  const me = await updateMyProfile(profile)
  Object.assign(CURRENT_USER, me.user)
  for (const post of [...state.remotePosts, ...state.userPosts]) {
    if (post.author.userId === me.user.userId) post.author = { ...me.user }
  }
}

export async function saveNewPassword(code: string, password: string) {
  const result = await changeMyPassword(code, password)
  setAuthToken(result.access_token)
  state.hasPassword = true
}


export async function openAuthor(target: Author | number) {
  const epoch = runtime.sessionEpoch
  state.authorLoading = true
  let userId = typeof target === 'number' ? target : target.userId
  if (!userId && typeof target !== 'number') {
    try {
      const resolved = await lookupRemoteUser(target.handle)
      userId = resolved.userId
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return
      console.warn('Unable to resolve author handle.', error)
    }
  }
  if (!userId) {
    state.authorLoading = false
    showToast('暂时无法打开这个作者')
    return
  }
  if (state.backendStatus !== 'online') {
    state.authorLoading = false
    showToast('作者主页需要连接云端后查看')
    return
  }
  try {
    const profile = await fetchUserProfile(userId)
    state.authorProfile = profile
    if (profile.isFollowing && !state.followingIds.includes(userId)) {
      state.followingIds = [...state.followingIds, userId]
    }
    if (!profile.isFollowing) {
      state.followingIds = state.followingIds.filter((id) => id !== userId)
    }
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    console.warn('Unable to load author profile.', error)
    showToast('作者主页加载失败')
  } finally {
    state.authorLoading = false
  }
}

export function closeAuthor() {
  state.authorProfile = null
}

export async function toggleFollow(userId: number) {
  const epoch = runtime.sessionEpoch
  const wasFollowing = state.followingIds.includes(userId)
  if (wasFollowing) state.followingIds = state.followingIds.filter((id) => id !== userId)
  else state.followingIds = [...state.followingIds, userId]
  state.myFollowingCount = Math.max(0, state.myFollowingCount + (wasFollowing ? -1 : 1))
  if (state.authorProfile?.userId === userId) {
    state.authorProfile.isFollowing = !wasFollowing
    state.authorProfile.followerCount = Math.max(0, state.authorProfile.followerCount + (wasFollowing ? -1 : 1))
  }
  try {
    const result = await toggleRemoteFollow(userId)
    state.followingIds = result.following
      ? Array.from(new Set([...state.followingIds, userId]))
      : state.followingIds.filter((id) => id !== userId)
    if (state.authorProfile?.userId === userId) {
      state.authorProfile.isFollowing = result.following
      state.authorProfile.followerCount = result.follower_count
    }
    showToast(result.following ? '已关注' : '已取消关注')
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    console.warn('Unable to toggle follow.', error)
    if (wasFollowing) state.followingIds = Array.from(new Set([...state.followingIds, userId]))
    else state.followingIds = state.followingIds.filter((id) => id !== userId)
    state.myFollowingCount = Math.max(0, state.myFollowingCount + (wasFollowing ? 1 : -1))
    if (state.authorProfile?.userId === userId) {
      state.authorProfile.isFollowing = wasFollowing
      state.authorProfile.followerCount = Math.max(0, state.authorProfile.followerCount + (wasFollowing ? 1 : -1))
    }
    showToast('操作失败，请稍后再试')
  }
}
