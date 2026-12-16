import { useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { formatNum, formatRp } from '../api';

const STAGE_LABELS = {
  unsold_food: 'Tidak Terjual',
  spoilage: 'Bahan Rusak / Expired',
  prep_waste: 'Sisa Persiapan',
};

export default function WasteTab({
  restaurantId,
  targetDate,
  menus,
  waste,
  forecast,
  onRecordWaste,
  onRecordSales,
}) {
  const [formTab, setFormTab] = useState('waste');
  const [wDraft, setWDraft] = useState({
    menu_id: menus[0]?.menu_id || '',
    waste_stage: 'unsold_food',
    unit: 'portion',
    quantity: 2,
    staff_notes: '',
  });
  const [sDraft, setSDraft] = useState({
    menu_id: menus[0]?.menu_id || '',
    units_produced: 40,
    units_sold: 36,
    auto_retrain: false,
  });

  if (!waste) return null;
  const sum = waste.summary || {};

  const activeMenu = menus.find((m) => m.menu_id === (wDraft.menu_id || menus[0]?.menu_id)) || menus[0];
  let estKg = Number(wDraft.quantity || 0);
  if (activeMenu) {
    if (wDraft.unit === 'portion') estKg *= Number(activeMenu.portion_weight_kg);
    else if (wDraft.unit === 'gram') estKg /= 1000;
  }
  const estCost = activeMenu
    ? Math.round((estKg / Number(activeMenu.portion_weight_kg || 0.4)) * Number(activeMenu.unit_cost || 15000))
    : 0;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Pantau Limbah &amp; Input Penjualan Harian</h1>
          <p className="text-sm text-[#57534E] mt-1">
            Catat sisa makanan dan penjualan aktual akhir hari sebagai feedback loop untuk model AI.
          </p>
        </div>
        <div className="flex gap-2">
          <a
            href={`/api/export/sales.csv?restaurant_id=${encodeURIComponent(restaurantId)}`}
            download
            className="px-3.5 py-2 text-sm font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
          >
            Unduh CSV Penjualan
          </a>
          <a
            href={`/api/export/waste.csv?restaurant_id=${encodeURIComponent(restaurantId)}`}
            download
            className="px-3.5 py-2 text-sm font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
          >
            Unduh CSV Limbah
          </a>
        </div>
      </div>

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Total Limbah (30 Hari)</div>
          <div className="text-2xl font-extrabold text-[#DC2626] tabular-nums mt-1">
            {sum.total_kg || 0} kg
          </div>
          <div className="text-xs text-[#57534E] mt-1">{formatNum(sum.total_portions || 0)} porsi</div>
        </div>
        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Estimasi Kerugian</div>
          <div className="text-2xl font-extrabold tabular-nums mt-1">{formatRp(sum.total_cost || 0)}</div>
          <div className="text-xs text-[#57534E] mt-1">{formatNum(sum.record_count || 0)} kejadian</div>
        </div>
        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Emisi (SDG #13)</div>
          <div className="text-2xl font-extrabold tabular-nums mt-1">{sum.co2e_kg || 0} kg CO₂e</div>
          <div className="text-xs text-[#57534E] mt-1">Faktor 2.5 kg CO₂e/kg</div>
        </div>
        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-[#57534E]">Penyumbang Terbesar</div>
          <div className="text-lg font-extrabold mt-1">{waste.by_menu?.[0]?.menu_name || '-'}</div>
          <div className="text-xs text-[#57534E] mt-1">
            {waste.by_menu?.[0] ? `${waste.by_menu[0].total_kg} kg` : ''}
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
          <h2 className="text-base font-bold mb-3">Tren Food Waste Harian (kg)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={waste.trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E2D9" />
                <XAxis dataKey="date" tickFormatter={(v) => String(v).slice(5)} tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="waste_kg"
                  name="Total Limbah (kg)"
                  stroke="#DC2626"
                  fill="#DC2626"
                  fillOpacity={0.14}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
          <div className="inline-flex bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl p-1 gap-1 mb-4">
            <button
              type="button"
              onClick={() => setFormTab('waste')}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                formTab === 'waste' ? 'bg-white text-[#14532D] shadow-sm' : 'text-[#57534E]'
              }`}
            >
              Catat Limbah
            </button>
            <button
              type="button"
              onClick={() => {
                const mid = sDraft.menu_id || menus[0]?.menu_id;
                const match = forecast?.forecasts?.find((x) => x.menu_id === mid);
                if (match) {
                  setSDraft((p) => ({
                    ...p,
                    menu_id: mid,
                    units_produced: match.approved_production ?? match.recommended_additional_production,
                  }));
                }
                setFormTab('sales');
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                formTab === 'sales' ? 'bg-white text-[#14532D] shadow-sm' : 'text-[#57534E]'
              }`}
            >
              Input Penjualan
            </button>
          </div>

          {formTab === 'waste' ? (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await onRecordWaste({
                  restaurant_id: restaurantId,
                  date: targetDate,
                  menu_id: wDraft.menu_id || menus[0]?.menu_id,
                  quantity: Number(wDraft.quantity),
                  unit: wDraft.unit,
                  waste_stage: wDraft.waste_stage,
                  reason: wDraft.waste_stage === 'spoilage' ? 'ingredient_expired' : 'not_sold',
                  disposal_method: 'compost',
                  staff_notes: wDraft.staff_notes || 'Dicatat dari dashboard',
                });
                setWDraft((p) => ({ ...p, staff_notes: '' }));
              }}
              className="flex flex-col gap-3"
            >
              <select
                value={wDraft.menu_id || menus[0]?.menu_id || ''}
                onChange={(e) => setWDraft({ ...wDraft, menu_id: e.target.value })}
                className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
              >
                {menus.map((m) => (
                  <option key={m.menu_id} value={m.menu_id}>
                    {m.name}
                  </option>
                ))}
              </select>

              <div className="flex flex-wrap gap-1.5">
                {Object.entries(STAGE_LABELS).map(([k, lbl]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setWDraft({ ...wDraft, waste_stage: k })}
                    className={`px-2.5 py-1 rounded-full text-xs font-semibold border ${
                      wDraft.waste_stage === k
                        ? 'bg-[#14532D] text-white border-[#14532D]'
                        : 'bg-white text-[#57534E] border-[#D4CFC3]'
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  step="0.1"
                  min="0.1"
                  value={wDraft.quantity}
                  onChange={(e) => setWDraft({ ...wDraft, quantity: Number(e.target.value) })}
                  className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                />
                <select
                  value={wDraft.unit}
                  onChange={(e) => setWDraft({ ...wDraft, unit: e.target.value })}
                  className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                >
                  <option value="portion">Porsi</option>
                  <option value="kg">kg</option>
                  <option value="gram">gram</option>
                </select>
              </div>

              <div className="bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl px-3 py-2 text-xs flex justify-between">
                <span>Estimasi dampak:</span>
                <strong className="text-[#DC2626] tabular-nums">
                  {estKg.toFixed(2)} kg · {formatRp(estCost)}
                </strong>
              </div>

              <button
                type="submit"
                className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white"
              >
                Simpan Catatan Limbah
              </button>
            </form>
          ) : (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await onRecordSales(
                  {
                    restaurant_id: restaurantId,
                    date: targetDate,
                    menu_id: sDraft.menu_id || menus[0]?.menu_id,
                    units_produced: Number(sDraft.units_produced),
                    units_sold: Number(sDraft.units_sold),
                  },
                  sDraft.auto_retrain,
                );
              }}
              className="flex flex-col gap-3"
            >
              <select
                value={sDraft.menu_id || menus[0]?.menu_id || ''}
                onChange={(e) => setSDraft({ ...sDraft, menu_id: e.target.value })}
                className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
              >
                {menus.map((m) => (
                  <option key={m.menu_id} value={m.menu_id}>
                    {m.name}
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-xs font-semibold">Diproduksi</label>
                  <input
                    type="number"
                    min="0"
                    value={sDraft.units_produced}
                    onChange={(e) => setSDraft({ ...sDraft, units_produced: Number(e.target.value) })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold">Terjual</label>
                  <input
                    type="number"
                    min="0"
                    value={sDraft.units_sold}
                    onChange={(e) => setSDraft({ ...sDraft, units_sold: Number(e.target.value) })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                  />
                </div>
              </div>
              <label className="flex items-center gap-2 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={sDraft.auto_retrain}
                  onChange={(e) => setSDraft({ ...sDraft, auto_retrain: e.target.checked })}
                />
                <span>Latih ulang AI setelah simpan</span>
              </label>
              <button
                type="submit"
                className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white"
              >
                Simpan Penjualan Aktual
              </button>
            </form>
          )}
        </div>
      </section>
    </div>
  );
}
