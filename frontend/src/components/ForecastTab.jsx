import { useState } from 'react';
import { formatNum } from '../api';

const PRESETS = [
  { id: 'normal', label: 'Hari Kerja Normal', weather: 'Sunny', has_promo: false, is_holiday: false, local_event: false },
  { id: 'rain', label: 'Hari Hujan Deras', weather: 'Rain', has_promo: false, is_holiday: false, local_event: false },
  { id: 'promo', label: 'Diskon / Promo Aktif', weather: 'Cloudy', has_promo: true, is_holiday: false, local_event: false },
  { id: 'event', label: 'Libur & Acara Lokal', weather: 'Sunny', has_promo: true, is_holiday: true, local_event: true },
];

export default function ForecastTab({
  forecast,
  weekly,
  targetDate,
  ctx,
  onChangeCtx,
  onPickDate,
  onGoPlan,
  onCreateMenu,
}) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('ALL');
  const [showModal, setShowModal] = useState(false);
  const [newMenu, setNewMenu] = useState({
    name: '',
    category: 'Main Course',
    selling_price: 42000,
    unit_cost: 19000,
    max_daily_capacity: 55,
  });

  if (!forecast) return null;

  const items = forecast.forecasts || [];
  const categories = ['ALL', ...Array.from(new Set(items.map((x) => x.category)))];
  const filtered = items.filter(
    (m) =>
      (category === 'ALL' || m.category === category) &&
      (!search || m.menu_name.toLowerCase().includes(search.toLowerCase())),
  );

  const totalPred = filtered.reduce((acc, m) => acc + m.predicted_portions, 0);
  const totalPrep = filtered.reduce((acc, m) => acc + m.recommended_additional_production, 0);

  async function submitNewMenu(e) {
    e.preventDefault();
    await onCreateMenu(newMenu);
    setShowModal(false);
    setNewMenu({ ...newMenu, name: '' });
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Prediksi Permintaan &amp; Simulator Skenario</h1>
          <p className="text-sm text-[#57534E] mt-1">
            Hari <strong>{forecast.day_name}</strong> ({forecast.day_type}), {forecast.target_date} · Model:{' '}
            <strong>{forecast.model_name}</strong>
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="px-3.5 py-2 text-sm font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
          >
            + Tambah Menu Baru
          </button>
          <button
            type="button"
            onClick={onGoPlan}
            className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white hover:bg-[#0E3B20]"
          >
            Lanjut ke Rencana Masak
          </button>
        </div>
      </div>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div>
            <h2 className="text-base font-bold">Simulator Faktor Kontekstual (What-If)</h2>
            <p className="text-xs text-[#57534E]">
              Klik skenario cepat atau atur faktor cuaca/promo/libur untuk menguji respons AI.
            </p>
          </div>
          <div className="text-sm">
            Total Prediksi: <strong className="text-[#14532D] tabular-nums">{formatNum(totalPred)} porsi</strong> ·
            Saran Masak: <strong className="tabular-nums">{formatNum(totalPrep)} porsi</strong>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 mb-4">
          {PRESETS.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onChangeCtx({ ...p, preset: p.id })}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition ${
                ctx.preset === p.id
                  ? 'bg-[#14532D] text-white border-[#14532D]'
                  : 'bg-white text-[#1C1917] border-[#D4CFC3] hover:border-[#059669]'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Perkiraan Cuaca</label>
            <select
              value={ctx.weather}
              onChange={(e) => onChangeCtx({ ...ctx, weather: e.target.value, preset: 'custom' })}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#D4CFC3] bg-white"
            >
              <option value="Sunny">Cerah (Sunny)</option>
              <option value="Cloudy">Berawan (Cloudy)</option>
              <option value="Rain">Hujan (Rain)</option>
              <option value="Storm">Hujan Badai (Storm)</option>
            </select>
          </div>

          {[
            { key: 'has_promo', label: 'Promo / Diskon', on: 'Promo Aktif (ON)', off: 'Tidak Ada Promo (OFF)' },
            { key: 'is_holiday', label: 'Hari Libur Nasional', on: 'Hari Libur (ON)', off: 'Hari Biasa (OFF)' },
            { key: 'local_event', label: 'Acara Lokal Sekitar', on: 'Ada Acara Lokal (ON)', off: 'Tidak Ada Acara (OFF)' },
          ].map((tgl) => (
            <div key={tgl.key}>
              <label className="block text-xs font-semibold mb-1">{tgl.label}</label>
              <button
                type="button"
                onClick={() => onChangeCtx({ ...ctx, [tgl.key]: !ctx[tgl.key], preset: 'custom' })}
                className={`w-full px-3 py-2 text-sm rounded-lg border font-semibold transition ${
                  ctx[tgl.key]
                    ? 'bg-[#14532D] text-white border-[#14532D]'
                    : 'bg-white text-[#1C1917] border-[#D4CFC3]'
                }`}
              >
                {ctx[tgl.key] ? tgl.on : tgl.off}
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-3">Proyeksi 7 Hari ke Depan</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
          {(weekly?.days || []).map((d) => (
            <button
              key={d.date}
              type="button"
              onClick={() => onPickDate(d.date)}
              className={`rounded-xl p-2.5 border text-center transition ${
                d.date === targetDate
                  ? 'bg-[#ECFDF5] border-[#14532D]'
                  : 'bg-[#FAF9F6] border-[#E5E2D9] hover:border-[#059669]'
              }`}
            >
              <div className="text-xs font-bold text-[#57534E]">
                {d.day_short} · {d.date.slice(5)}
              </div>
              <div className="text-base font-extrabold text-[#14532D] tabular-nums mt-0.5">
                {d.predicted_portions} porsi
              </div>
              <div className="text-[11px] text-[#57534E]">Masak {d.recommended_prep}</div>
            </button>
          ))}
        </div>
      </section>

      <div className="bg-[#FAF9F6] border border-[#E5E2D9] rounded-2xl p-3.5 flex flex-wrap items-center justify-between gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Cari nama menu..."
          className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3] bg-white w-full sm:w-64"
        />
        <div className="flex flex-wrap gap-1.5">
          {categories.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCategory(c)}
              className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                category === c
                  ? 'bg-[#14532D] text-white border-[#14532D]'
                  : 'bg-white text-[#57534E] border-[#D4CFC3]'
              }`}
            >
              {c === 'ALL' ? 'Semua Kategori' : c}
            </button>
          ))}
        </div>
      </div>

      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filtered.map((m) => (
          <div key={m.menu_id} className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h3 className="text-base font-bold">{m.menu_name}</h3>
                  <span className="px-2 py-0.5 text-xs rounded-full bg-[#F5F5F4] text-[#57534E]">
                    {m.category}
                  </span>
                  {m.is_preliminary && (
                    <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-[#F0F9FF] text-[#075985]">
                      Estimasi Awal (&lt;21 hari)
                    </span>
                  )}
                </div>
                <div className="text-xs text-[#57534E] mt-1">
                  Keyakinan: <strong>{m.confidence}</strong> · Selisih vs biasa:{' '}
                  <strong>
                    {m.delta_vs_typical >= 0 ? `+${m.delta_vs_typical}` : m.delta_vs_typical} porsi
                  </strong>
                </div>
              </div>
              <div className="text-right">
                <div className="text-xs text-[#57534E]">Prediksi</div>
                <div className="text-2xl font-extrabold text-[#14532D] tabular-nums">
                  {m.predicted_portions} porsi
                </div>
                <div className="text-xs text-[#57534E]">
                  Saran masak: <strong>{m.recommended_additional_production} porsi</strong>
                </div>
              </div>
            </div>

            <div className="mt-3 text-xs text-[#57534E] flex justify-between">
              <span>Rentang Kemungkinan AI</span>
              <span className="font-semibold tabular-nums">
                {m.lower_bound} – {m.upper_bound} porsi
              </span>
            </div>

            <div className="mt-2.5 bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl p-3">
              <div className="text-xs font-bold mb-1">Kenapa AI memprediksi angka ini?</div>
              <ul className="list-disc pl-4 text-xs text-[#57534E] space-y-0.5">
                {(m.factors || []).map((f, idx) => (
                  <li key={idx}>{f}</li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </section>

      {showModal && (
        <div className="fixed inset-0 bg-black/45 flex items-center justify-center p-4 z-50">
          <div className="bg-white border border-[#E5E2D9] rounded-2xl max-w-md w-full p-5 shadow-xl">
            <h2 className="text-lg font-bold mb-1">Tambah Menu Baru</h2>
            <p className="text-xs text-[#57534E] mb-4">
              Menu baru tanpa histori 21 hari otomatis berlabel Estimasi Awal.
            </p>
            <form onSubmit={submitNewMenu} className="flex flex-col gap-3">
              <input
                required
                placeholder="Nama menu..."
                value={newMenu.name}
                onChange={(e) => setNewMenu({ ...newMenu, name: e.target.value })}
                className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
              />
              <div className="grid grid-cols-2 gap-2.5">
                <input
                  type="number"
                  required
                  value={newMenu.selling_price}
                  onChange={(e) => setNewMenu({ ...newMenu, selling_price: Number(e.target.value) })}
                  className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                />
                <input
                  type="number"
                  required
                  value={newMenu.unit_cost}
                  onChange={(e) => setNewMenu({ ...newMenu, unit_cost: Number(e.target.value) })}
                  className="px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                />
              </div>
              <div className="flex justify-end gap-2 mt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-3.5 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                >
                  Batal
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white"
                >
                  Simpan Menu
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
