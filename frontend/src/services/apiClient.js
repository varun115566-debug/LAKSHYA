const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '');

async function request(path, { method = 'GET', token, body } = {}) {
  const headers = {
    'Content-Type': 'application/json',
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) {
    return null;
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.detail || data?.message || `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const api = {
  health: () => request('/health'),
  getMe: (token) => request('/me', { token }),
  updateProfile: (token, payload) => request('/me/profile', { method: 'PATCH', token, body: payload }),
  updatePreferences: (token, payload) =>
    request('/me/preferences', { method: 'PATCH', token, body: payload }),
  listCategories: (token) => request('/categories', { token }),
  createCategory: (token, payload) => request('/categories', { method: 'POST', token, body: payload }),
  deleteCategory: (token, categoryId) =>
    request(`/categories/${categoryId}`, { method: 'DELETE', token }),
  listTasks: (token, params = {}) => {
    const query = new URLSearchParams();
    if (params.view) query.set('view', params.view);
    if (params.categoryId) query.set('category_id', params.categoryId);
    if (params.priority) query.set('priority', params.priority);
    if (params.search?.trim()) query.set('search', params.search.trim());
    const qs = query.toString();
    return request(`/tasks${qs ? `?${qs}` : ''}`, { token });
  },
  createTask: (token, payload) => request('/tasks', { method: 'POST', token, body: payload }),
  updateTask: (token, taskId, payload) =>
    request(`/tasks/${taskId}`, { method: 'PATCH', token, body: payload }),
  deleteTask: (token, taskId) => request(`/tasks/${taskId}`, { method: 'DELETE', token }),
  // Goals (Phase 3)
  listGoals: (token, params = {}) => {
    const query = new URLSearchParams();
    if (params.status) query.set('status', params.status);
    if (params.categoryId) query.set('category_id', params.categoryId);
    const qs = query.toString();
    return request(`/goals${qs ? `?${qs}` : ''}`, { token });
  },
  createGoal: (token, payload) => request('/goals', { method: 'POST', token, body: payload }),
  updateGoal: (token, goalId, payload) =>
    request(`/goals/${goalId}`, { method: 'PATCH', token, body: payload }),
  deleteGoal: (token, goalId) => request(`/goals/${goalId}`, { method: 'DELETE', token }),
  // 9×9 Mandala Charts (Phase 3)
  getMasterChart: (token) => request('/charts/master', { token }),
  getGoalChart: (token, goalId) => request(`/charts/goal/${goalId}`, { token }),
  updateChartCenter: (token, chartId, payload) =>
    request(`/charts/${chartId}`, { method: 'PATCH', token, body: payload }),
  upsertSubgoal: (token, chartId, position, payload) =>
    request(`/charts/${chartId}/subgoals/${position}`, { method: 'PUT', token, body: payload }),
  deleteSubgoal: (token, subgoalId) =>
    request(`/charts/subgoals/${subgoalId}`, { method: 'DELETE', token }),
  upsertAction: (token, subgoalId, position, payload) =>
    request(`/charts/subgoals/${subgoalId}/actions/${position}`, {
      method: 'PUT',
      token,
      body: payload,
    }),
  deleteAction: (token, actionId) =>
    request(`/charts/actions/${actionId}`, { method: 'DELETE', token }),
  createTaskFromAction: (token, actionId, payload = {}) =>
    request(`/charts/actions/${actionId}/create-task`, {
      method: 'POST',
      token,
      body: payload,
    }),
  // Recurrence & Habits (Phase 4)
  listRecurring: (token) => request('/recurrence', { token }),
  createRecurrence: (token, payload) => request('/recurrence', { method: 'POST', token, body: payload }),
  updateRecurrenceRule: (token, ruleId, payload) =>
    request(`/recurrence/rules/${ruleId}`, { method: 'PATCH', token, body: payload }),
  updateOccurrence: (token, occurrenceId, payload) =>
    request(`/recurrence/occurrences/${occurrenceId}`, { method: 'PATCH', token, body: payload }),
  // Notes & Ideas (Phase 4)
  listNotes: (token, params = {}) => {
    const query = new URLSearchParams();
    if (params.type) query.set('type', params.type);
    if (params.categoryId) query.set('category_id', params.categoryId);
    const qs = query.toString();
    return request(`/notes${qs ? `?${qs}` : ''}`, { token });
  },
  createNote: (token, payload) => request('/notes', { method: 'POST', token, body: payload }),
  updateNote: (token, noteId, payload) =>
    request(`/notes/${noteId}`, { method: 'PATCH', token, body: payload }),
  deleteNote: (token, noteId) => request(`/notes/${noteId}`, { method: 'DELETE', token }),
  convertNoteToTask: (token, noteId) =>
    request(`/notes/${noteId}/convert-to-task`, { method: 'POST', token }),
  convertNoteToGoal: (token, noteId) =>
    request(`/notes/${noteId}/convert-to-goal`, { method: 'POST', token }),
  // Analytics (Phase 4)
  getAnalyticsSummary: (token) => request('/analytics/summary', { token }),
  // AI Features (Phase 5)
  getAIStatus: (token) => request('/ai/status', { token }),
  getDailyPlan: (token, planDate) =>
    request(`/ai/daily-plan${planDate ? `?plan_date=${planDate}` : ''}`, { token }),
  generateDailyPlan: (token, payload) =>
    request('/ai/daily-plan/generate', { method: 'POST', token, body: payload }),
  saveDailyPlanDraft: (token, planId, items) =>
    request(`/ai/daily-plan/${planId}/draft`, { method: 'PUT', token, body: { items } }),
  approveDailyPlan: (token, planId) =>
    request(`/ai/daily-plan/${planId}/approve`, { method: 'POST', token }),
  parseTaskNL: (token, text) =>
    request('/ai/parse-task', { method: 'POST', token, body: { text } }),
  suggestGoalBreakdown: (token, payload) =>
    request('/ai/goal-breakdown', { method: 'POST', token, body: payload }),
  listAccountability: (token) => request('/ai/accountability', { token }),
  accountabilityCheckIn: (token, payload) =>
    request('/ai/accountability/check-in', { method: 'POST', token, body: payload }),
  decideRecoveryPlan: (token, recoveryId, decision) =>
    request(`/ai/recovery/${recoveryId}/decide`, { method: 'POST', token, body: { decision } }),
  askAssistant: (token, message) =>
    request('/ai/assistant', { method: 'POST', token, body: { message } }),
  // Calendar & Reminders (Phase 6)
  getCalendarEvents: (token, startDate, endDate) =>
    request(`/calendar/events?start_date=${startDate}&end_date=${endDate}`, { token }),
  listReminders: (token) => request('/calendar/reminders', { token }),
  createReminder: (token, payload) =>
    request('/calendar/reminders', { method: 'POST', token, body: payload }),
  deleteReminder: (token, reminderId) =>
    request(`/calendar/reminders/${reminderId}`, { method: 'DELETE', token }),
  dispatchDueReminders: (token) =>
    request('/calendar/reminders/dispatch', { method: 'POST', token }),
  listNotifications: (token) => request('/calendar/notifications', { token }),
  markNotificationRead: (token, notificationId) =>
    request(`/calendar/notifications/${notificationId}/read`, { method: 'POST', token }),
  registerDeviceToken: (token, payload) =>
    request('/calendar/device-tokens', { method: 'POST', token, body: payload }),
  // Free Web Push (VAPID)
  getPushConfig: () => request('/notifications/push/config'),
  getPushStatus: (token) => request('/notifications/push/status', { token }),
  sendTestPush: (token) => request('/notifications/push/test', { method: 'POST', token }),
};
