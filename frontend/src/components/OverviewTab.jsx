import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { formatNum, formatRp } from '../api';

function RiskBadge({ risk }) {
  const map = {
    high: 'bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]',
    medium: 'bg-[#FFFBEB] text-[#92400E] border-[#FDE68A]',
    low: 'bg-[#ECFDF5] text-[#14532D] border-[#A7F3D0]',
  };
  const label =
    risk === 'high' ? 'Risiko Sisa Tinggi' : risk === 'medium' ? 'Risiko Sedang' : 'Risiko Rendah';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${map[risk] || map.low}`}>
      {label}
    </span>
  );
}

export default function OverviewTab({
  summary,
  ingredientsPlan,
  targetDate,
  showGuide,
  onToggleGuide,
  onJumpTab,
  onUpdateSafety,
}) {
  if (!summary?.has_data) return null;

  const r = summary.restaurant;
  const k = summary.kpis;
  const imp = summary.impact_simulation;
  const safetyPct = Math.round(Number(r.safety_stock_pct || 0.1) * 100);
  const alertList = (ingredientsPlan?.ingredients || []).filter((x) => x.status !== 'healthy').slice(0, 5);

  const safetyModes = [
    { label: 'Hemat Limbah (6%)', val: 0.06, pref: 'low_waste', active: safetyPct <= 6 },
    { label: 'Seimbang (10%)', val: 0.10, pref: 'balanced', active: safetyPct > 6 && safetyPct <= 11 },
    { label: 'Anti Habis (15%)', val: 0.15, pref: 'no_stockout', active: safetyPct > 11 },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#1C1917]">
            Ringkasan Operasional — {r.name}
          </h1>
          <p className="text-sm text-[#57534E] mt-1">
            {r.location} · Kapasitas dapur {formatNum(r.kitchen_capacity)} porsi/hari · Model aktif:{' '}
            <strong>{summary.active_model.name}</strong> ({summary.engine})
          </p>
        </div>

        <div className="inline-flex bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl p-1 gap-1">
          {safetyModes.map((m) => (
            <button
              key={m.pref}
              type="button"
              onClick={() => onUpdateSafety(m.val, m.pref)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                m.active ? 'bg-white text-[#14532D] shadow-sm' : 'text-[#57534E] hover:text-[#1C1917]'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {showGuide && (
        <section className="bg-white border border-[#E5E2D9] border-l-4 border-l-[#059669] rounded-2xl p-4 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div>
              <strong className="text-sm text-[#14532D]">Alur Kerja Harian WasteLess (4 Langkah Mudah)</strong>
              <span className="text-xs text-[#57534E] ml-2">Klik langkah untuk langsung menuju halamannya.</span>
            </div>
            <button
              type="button"
              onClick={onToggleGuide}
              className="text-xs font-semibold text-[#57534E] hover:text-[#1C1917]"
            >
              Sembunyikan
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 mt-3">
            {[
              { step: 'Langkah 1', title: 'Cek Prediksi Besok', desc: 'Simulasikan cuaca, promo, atau acara sekitar.', tab: 'forecast' },
              {
                step: 'Langkah 2',
                title: 'Setujui Rencana Masak',
                desc: `${k.next_day_approved_menus}/${k.next_day_total_menus} menu disetujui untuk ${targetDate}.`,
                tab: 'production',
              },
              { step: 'Langkah 3', title: 'Catat Penjualan & Sisa', desc: 'Input aktual akhir hari sebagai feedback loop AI.', tab: 'waste' },
              { step: 'Langkah 4', title: 'Evaluasi & Latih AI', desc: 'Auto-Tune hyperparameter & cek akurasi model AI.', tab: 'ai' },
            ].map((item) => (
              <button
                key={item.tab}
                type="button"
                onClick={() => onJumpTab(item.tab)}
                className="bg-[#FAF9F6] hover:bg-[#ECFDF5] border border-[#E5E2D9] hover:border-[#059669] rounded-xl p-3 text-left transition"
              >
                <div className="text-[11px] font-bold uppercase text-[#059669]">{item.step}</div>
                <div className="text-sm font-bold text-[#1C1917] mt-0.5">{item.title}</div>
                <div className="text-xs text-[#57534E] mt-0.5">{item.desc}</div>
              </button>
            ))}
          </div>
        </section>
      )}

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Penjualan 30 Hari</div>
          <div className="text-2xl font-extrabold tabular-nums mt-1">{formatNum(k.total_sold)} porsi</div>
          <div className="text-xs text-[#57534E] mt-1">
            Omzet {formatRp(k.total_revenue)} · Stockout {k.stockout_rate_pct}%
          </div>
        </div>

        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Prediksi &amp; Rencana ({targetDate})</div>
          <div className="text-2xl font-extrabold text-[#14532D] tabular-nums mt-1">
            {formatNum(k.next_day_forecast_portions)} porsi
          </div>
          <div className="text-xs text-[#57534E] mt-1">
            Saran masak: <strong>{formatNum(k.next_day_recommended_prep)} porsi</strong>
          </div>
        </div>

        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="flex items-center justify-between gap-2 text-xs font-semibold text-[#57534E]">
            <span>Food Waste 30 Hari</span>
            <span className="px-2 py-0.5 rounded-full text-[11px] bg-[#ECFDF5] text-[#14532D]">
              {k.waste_delta_pct > 0 ? `+${k.waste_delta_pct}%` : `${k.waste_delta_pct}%`}
            </span>
          </div>
          <div className="text-2xl font-extrabold text-[#DC2626] tabular-nums mt-1">{k.total_waste_kg} kg</div>
          <div className="text-xs text-[#57534E] mt-1">
            Nilai {formatRp(k.total_waste_cost)} · Overprod {k.overproduction_rate_pct}%
          </div>
        </div>

        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Potensi Hemat AI (SDG #12 &amp; #13)</div>
          <div className="text-2xl font-extrabold text-[#059669] tabular-nums mt-1">
            -{imp.waste_reduction_pct}% limbah
          </div>
          <div className="text-xs text-[#57534E] mt-1">
            Hemat {imp.waste_saved_kg} kg ({formatRp(imp.cost_saved_idr)}) · {imp.estimated_co2e_saved_kg} kg CO₂e
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3 mb-4">
            <div>
              <h2 className="text-base font-bold">Produksi vs Penjualan Aktual (30 Hari)</h2>
              <p className="text-xs text-[#57534E]">
                Jarak antara garis produksi dan penjualan mencerminkan kelebihan produksi harian.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onJumpTab('forecast')}
              className="px-3 py-1.5 text-xs font-semibold rounded-lg border border-[#D4CFC3] hover:bg-[#FAF9F6]"
            >
              Buka Simulator
            </button>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary.daily_series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E2D9" />
                <XAxis dataKey="date" tickFormatter={(v) => String(v).slice(5)} tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Area
                  type="monotone"
                  dataKey="units_sold"
                  name="Aktual Terjual"
                  stroke="#059669"
                  fill="#059669"
                  fillOpacity={0.14}
                  strokeWidth={2}
                />
                <Line
                  type="monotone"
                  dataKey="units_produced"
                  name="Total Diproduksi"
                  stroke="#D97706"
                  strokeDasharray="4 4"
                  strokeWidth={2}
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="flex flex-col gap-4">
          <div className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-2">
              <h2 className="text-base font-bold">Menu Berisiko Sisa Tinggi</h2>
              <button
                type="button"
                onClick={() => onJumpTab('production')}
                className="text-xs font-semibold text-[#059669] hover:underline"
              >
                Tinjau
              </button>
            </div>
            <div className="divide-y divide-[#E5E2D9]">
              {(summary.top_risk_menus || []).map((m) => (
                <div key={m.menu_id} className="py-2.5 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold">{m.menu_name}</div>
                    <div className="text-xs text-[#57534E]">
                      Prediksi {m.predicted_portions} porsi · Sisa {m.historical_overproduction_pct}%
                    </div>
                  </div>
                  <RiskBadge risk={m.overproduction_risk} />
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
            <h2 className="text-base font-bold mb-2">Prioritas Bahan Baku (FEFO)</h2>
            {alertList.length === 0 ? (
              <p className="text-xs text-[#57534E]">Semua bahan baku aman.</p>
            ) : (
              <div className="divide-y divide-[#E5E2D9]">
                {alertList.map((a) => (
                  <div key={a.ingredient_id} className="py-2.5">
                    <div className="text-sm font-semibold">{a.name}</div>
                    <div className="text-xs text-[#57534E]">{a.priority_note}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
