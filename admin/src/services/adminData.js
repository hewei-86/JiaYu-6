// One in-flight response per list and session may update visible state.
export function createAdminData({ request, getToken, pages, lists, userQuery, userSearch, reportStatus,
  admin, loginError, logout, actionError, loading, activeView, communityTab, overview, colors, salonRefresh, tryonOperations }) {
  const listRequests = {}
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
    const token = getToken()
    const ticket = listRequests.overview = Symbol()
    const data = await request('/admin/overview')
    if (getToken() === token && ticket === listRequests.overview) overview.value = data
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
    if (!Number.isSafeInteger(target) || target < 1) target = 1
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
    const token = getToken()
    const ticket = listRequests.colors = Symbol()
    const data = await request('/admin/colors')
    if (getToken() !== token || ticket !== listRequests.colors) return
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


  return {loadPage,goToPage,loadCurrent,loadOverview,loadColors,handleError}
}
