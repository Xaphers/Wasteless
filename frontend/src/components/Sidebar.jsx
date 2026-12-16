import {
  LayoutGrid,
  TrendingUp,
  ClipboardCheck,
  Trash2,
  Cpu,
  Sprout,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Ringkasan', mobileLabel: 'Ringkas', Icon: LayoutGrid },
  { id: 'forecast', label: 'Prediksi Permintaan', mobileLabel: 'Prediksi', Icon: TrendingUp },
  { id: 'production', label: 'Rencana Masak', mobileLabel: 'Masak', Icon: ClipboardCheck },
  { id: 'waste', label: 'Pantau Limbah', mobileLabel: 'Limbah', Icon: Trash2 },
  { id: 'ai', label: 'Model AI', mobileLabel: 'Model AI', Icon: Cpu },
];

export default function Sidebar({
  restaurants,
  restaurantId,
  onBranchChange,
  targetDate,
  onDateChange,
  activeTab,
  onTabChange,
  summary,
}) {
  const pendingCount = summary?.kpis
    ? Math.max(0, (summary.kpis.next_day_total_menus || 0) - (summary.kpis.next_day_approved_menus || 0))
    : 0;

  return (
    <>
      <aside className="hidden md:flex md:w-[262px] md:flex-col md:shrink-0 bg-white border-r border-[#E5E2D9] px-4 py-5 gap-5 sticky top-0 h-screen overflow-y-auto">
        <div className="flex items-center gap-3 px-1">
          <div className="w-10 h-10 rounded-xl bg-[#14532D] text-white flex items-center justify-center shrink-0">
            <Sprout className="w-5 h-5" />
          </div>
          <div>
            <div className="text-lg font-extrabold text-[#14532D] leading-tight">WasteLess</div>
            <div className="text-xs text-[#57534E]">Asisten Dapur Berbasis AI</div>
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-[11px] font-semibold uppercase tracking-wider text-[#57534E]">
            Cabang Restoran
          </label>
          <select
            value={restaurantId}
            onChange={(e) => onBranchChange(e.target.value)}
            className="w-full px-2.5 py-2 text-sm rounded-lg border border-[#D4CFC3] bg-white focus:outline-none focus:border-[#059669]"
          >
            {restaurants.map((r) => (
              <option key={r.restaurant_id} value={r.restaurant_id}>
                {r.name}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-[11px] font-semibold uppercase tracking-wider text-[#57534E]">
            Tanggal Rencana Masak
          </label>
          <input
            type="date"
            value={targetDate}
            onChange={(e) => onDateChange(e.target.value)}
            className="w-full px-2.5 py-2 text-sm rounded-lg border border-[#D4CFC3] bg-white focus:outline-none focus:border-[#059669]"
          />
        </div>

        <nav className="flex flex-col gap-1.5 flex-1">
          {NAV_ITEMS.map(({ id, label, Icon }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onTabChange(id)}
                className={`flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm text-left transition border ${
                  active
                    ? 'bg-[#ECFDF5] text-[#14532D] border-[#BBF7D0] font-semibold'
                    : 'bg-transparent text-[#57534E] border-transparent hover:bg-[#FAF9F6] hover:text-[#1C1917] font-medium'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="flex-1">{label}</span>
                {id === 'production' && pendingCount > 0 && (
                  <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-[#D97706] text-white">
                    {pendingCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="pt-3 border-t border-[#E5E2D9] flex flex-col gap-2">
          <div className="bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#14532D]">
              <span className="w-2 h-2 rounded-full bg-[#059669]" />
              <span>Model AI Aktif</span>
            </div>
            {summary?.active_model && (
              <div className="mt-1 text-[11px] text-[#57534E] leading-snug">
                <strong className="text-[#1C1917]">{summary.active_model.name}</strong>
                <div>
                  Engine: {summary.engine} · {summary.active_model.metrics?.wape ?? '-'}% WAPE
                </div>
              </div>
            )}
          </div>
          <div className="text-xs text-center text-[#57534E]">
            Mendukung <strong>SDG #12</strong> &amp; <strong>SDG #13</strong>
          </div>
        </div>
      </aside>

      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-[#E5E2D9] grid grid-cols-5 p-1.5 z-40">
        {NAV_ITEMS.map(({ id, mobileLabel }) => (
          <button
            key={id}
            type="button"
            onClick={() => onTabChange(id)}
            className={`py-2 px-1 rounded-lg text-xs font-semibold ${
              activeTab === id ? 'bg-[#ECFDF5] text-[#14532D]' : 'text-[#57534E]'
            }`}
          >
            {mobileLabel}
          </button>
        ))}
      </nav>
    </>
  );
}
