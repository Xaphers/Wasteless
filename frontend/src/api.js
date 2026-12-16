const jsonHeaders = { 'Content-Type': 'application/json' };

async function request(url, opts = {}) {
  const res = await fetch(url, {
    headers: { ...jsonHeaders, ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || msg;
    } catch (_e) {
      // ignore parse error
    }
    throw new Error(msg);
  }
  return res.json();
}

export const formatRp = (n) => `Rp ${Math.round(Number(n || 0)).toLocaleString('id-ID')}`;
export const formatNum = (n) => Number(n || 0).toLocaleString('id-ID');

export const api = {
  getRestaurants: () => request('/api/restaurants'),
  updateSettings: (restaurantId, body) =>
    request(`/api/restaurants/${encodeURIComponent(restaurantId)}/settings`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),
  getMenus: (restaurantId) =>
    request(`/api/menus?restaurant_id=${encodeURIComponent(restaurantId)}`),
  createMenu: (body) =>
    request('/api/menus', { method: 'POST', body: JSON.stringify(body) }),
  getDashboardSummary: (restaurantId, targetDate, days = 30) =>
    request(
      `/api/dashboard/summary?restaurant_id=${encodeURIComponent(restaurantId)}&target_date=${encodeURIComponent(targetDate)}&days=${days}`,
    ),
  getDailyForecast: (restaurantId, targetDate, ctx) => {
    const q = new URLSearchParams({
      restaurant_id: restaurantId,
      target_date: targetDate,
      weather: ctx.weather,
      has_promo: String(Boolean(ctx.has_promo)),
      is_holiday: String(Boolean(ctx.is_holiday)),
      local_event: String(Boolean(ctx.local_event)),
    });
    return request(`/api/recommendations/daily?${q.toString()}`);
  },
  getWeeklyForecast: (restaurantId, startDate, ctx) => {
    const q = new URLSearchParams({
      restaurant_id: restaurantId,
      start_date: startDate,
      weather: ctx.weather,
      has_promo: String(Boolean(ctx.has_promo)),
      is_holiday: String(Boolean(ctx.is_holiday)),
      local_event: String(Boolean(ctx.local_event)),
    });
    return request(`/api/forecast/weekly?${q.toString()}`);
  },
  getIngredientPlan: (restaurantId, targetDate) =>
    request(
      `/api/recommendations/ingredients?restaurant_id=${encodeURIComponent(restaurantId)}&target_date=${encodeURIComponent(targetDate)}`,
    ),
  approveProduction: (body) =>
    request('/api/recommendations/approve', { method: 'POST', body: JSON.stringify(body) }),
  approveAllProduction: (body) =>
    request('/api/recommendations/approve-all', { method: 'POST', body: JSON.stringify(body) }),
  getWasteMonitoring: (restaurantId, days = 30) =>
    request(`/api/waste?restaurant_id=${encodeURIComponent(restaurantId)}&days=${days}`),
  recordWaste: (body) =>
    request('/api/waste', { method: 'POST', body: JSON.stringify(body) }),
  recordSales: (body) =>
    request('/api/sales', { method: 'POST', body: JSON.stringify(body) }),
  getEvaluationReport: (restaurantId) =>
    request(`/api/reports/evaluation?restaurant_id=${encodeURIComponent(restaurantId)}`),
  retrainModel: (restaurantId) =>
    request(`/api/models/retrain?restaurant_id=${encodeURIComponent(restaurantId)}`, {
      method: 'POST',
    }),
  trainModel: (body) =>
    request('/api/models/train', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  tuneModel: (restaurantId) =>
    request(`/api/models/tune?restaurant_id=${encodeURIComponent(restaurantId)}`, {
      method: 'POST',
    }),
};
