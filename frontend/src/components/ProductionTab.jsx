import { useEffect, useState } from 'react';

export default function ProductionTab({
  forecast,
  ingredientsPlan,
  restaurantName,
  onApproveOne,
  onApproveAll,
  onNotify,
}) {
  const [edits, setEdits] = useState({});

  useEffect(() => {
    const next = {};
    (forecast?.forecasts || []).forEach((m) => {
      next[m.menu_id] = {
        qty:
          m.approved_production !== null && m.approved_production !== undefined
            ? m.approved_production
            : m.recommended_additional_production,
        note: m.manager_note || '',
      };
    });
    setEdits(next);
  }, [forecast]);

  if (!forecast) return null;
  const items = forecast.forecasts || [];
  const approvedCount = items.filter((i) => i.status !== 'pending').length;
  const pct = items.length ? Math.round((approvedCount / items.length) * 100) : 0;

  async function handleCopyChecklist() {
    const lines = [
      `*CHECKLIST PREP DAPUR — ${restaurantName}*`,
      `Tanggal: ${forecast.target_date} (${forecast.day_name})`,
      '',
      ...items.map((m) => {
        const qty = edits[m.menu_id]?.qty ?? m.recommended_additional_production;
        return `- ${m.menu_name}: *${qty} porsi*`;
      }),
    ];
    try {
      await navigator.clipboard.writeText(lines.join('\n'));
      onNotify('Checklist dapur berhasil disalin!');
    } catch (_e) {
      onNotify('Gagal menyalin otomatis, gunakan tombol Cetak.', 'error');
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Rencana Masak Dapur — {forecast.target_date}</h1>
          <p className="text-sm text-[#57534E] mt-1">
            Rumus transparan: Prediksi + Safety Stock − Stok Awal. Manajer memegang keputusan akhir.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleCopyChecklist}
            className="px-3.5 py-2 text-sm font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
          >
            Salin Checklist Dapur
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="px-3.5 py-2 text-sm font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
          >
            Cetak
          </button>
          <button
            type="button"
            disabled={approvedCount === items.length}
            onClick={onApproveAll}
            className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white disabled:opacity-50"
          >
            Setujui Semua Saran AI
          </button>
        </div>
      </div>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-4 shadow-sm">
        <div className="flex justify-between items-center text-sm mb-2">
          <strong>Progres Persetujuan Manajer</strong>
          <span className="font-bold text-[#14532D] tabular-nums">
            {approvedCount} / {items.length} menu ({pct}%)
          </span>
        </div>
        <div className="h-2.5 bg-[#E7E5E4] rounded-full overflow-hidden">
          <div className="h-full bg-[#059669] rounded-full transition-all" style={{ width: `${pct}%` }} />
        </div>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((m) => {
          const ed = edits[m.menu_id] || { qty: m.recommended_additional_production, note: '' };
          return (
            <div
              key={m.menu_id}
              className={`h-full bg-white border rounded-2xl p-4 flex flex-col gap-3 shadow-sm ${
                m.status !== 'pending' ? 'border-[#86EFAC]' : 'border-[#E5E2D9]'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold">{m.menu_name}</h3>
                  <p className="text-xs text-[#57534E] mt-0.5">{m.explanation}</p>
                </div>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                    m.status === 'pending'
                      ? 'bg-[#FFFBEB] text-[#92400E] border-[#FDE68A]'
                      : 'bg-[#ECFDF5] text-[#14532D] border-[#A7F3D0]'
                  }`}
                >
                  {m.status === 'pending'
                    ? 'Menunggu'
                    : m.status === 'adjusted'
                    ? 'Disesuaikan'
                    : 'Disetujui'}
                </span>
              </div>

              <div className="mt-auto flex flex-col gap-2.5">
                <div className="bg-[#FAF9F6] border border-[#E5E2D9] rounded-xl p-2 grid grid-cols-2 sm:grid-cols-[minmax(0,1fr)_auto_minmax(0,1.15fr)_auto_minmax(0,1fr)_auto_minmax(0,1.25fr)] items-center gap-1.5">
                  <div className="flex flex-col items-center justify-center text-center py-1.5 px-1">
                    <span className="text-[11px] text-[#57534E] whitespace-nowrap">Prediksi AI</span>
                    <strong className="text-[15px] font-extrabold tabular-nums text-[#1C1917] whitespace-nowrap">
                      {m.predicted_portions}
                    </strong>
                  </div>
                  <span className="hidden sm:inline-flex w-5 h-5 rounded-full bg-[#ECEAE3] text-[#57534E] text-xs font-bold items-center justify-center">
                    +
                  </span>
                  <div className="flex flex-col items-center justify-center text-center py-1.5 px-1">
                    <span className="text-[11px] text-[#57534E] whitespace-nowrap">
                      Safety ({Math.round(Number(m.safety_stock_pct || 0))}%)
                    </span>
                    <strong className="text-[15px] font-extrabold tabular-nums text-[#1C1917] whitespace-nowrap">
                      {m.safety_stock}
                    </strong>
                  </div>
                  <span className="hidden sm:inline-flex w-5 h-5 rounded-full bg-[#ECEAE3] text-[#57534E] text-xs font-bold items-center justify-center">
                    −
                  </span>
                  <div className="flex flex-col items-center justify-center text-center py-1.5 px-1">
                    <span className="text-[11px] text-[#57534E] whitespace-nowrap">Stok Awal</span>
                    <strong className="text-[15px] font-extrabold tabular-nums text-[#1C1917] whitespace-nowrap">
                      {m.available_portions}
                    </strong>
                  </div>
                  <span className="hidden sm:inline-flex w-5 h-5 rounded-full bg-[#ECEAE3] text-[#57534E] text-xs font-bold items-center justify-center">
                    =
                  </span>
                  <div className="flex flex-col items-center justify-center text-center py-1.5 px-1 rounded-lg bg-[#ECFDF5] border border-[#BBF7D0]">
                    <span className="text-[11px] text-[#57534E] whitespace-nowrap">Saran Masak</span>
                    <strong className="text-[15px] font-extrabold tabular-nums text-[#14532D] whitespace-nowrap">
                      {m.recommended_additional_production} porsi
                    </strong>
                  </div>
                </div>

                {m.capped_reason && (
                  <div className="text-xs font-semibold text-[#D97706]">{m.capped_reason}</div>
                )}

                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        setEdits((p) => ({
                          ...p,
                          [m.menu_id]: { ...ed, qty: Math.max(0, Number(ed.qty) - 1) },
                        }))
                      }
                      className="w-9 h-9 rounded-lg border border-[#D4CFC3] font-bold"
                    >
                      −
                    </button>
                    <input
                      type="number"
                      min="0"
                      value={ed.qty}
                      onChange={(e) =>
                        setEdits((p) => ({
                          ...p,
                          [m.menu_id]: { ...ed, qty: Math.max(0, Number(e.target.value || 0)) },
                        }))
                      }
                      className="w-16 h-9 text-center rounded-lg border border-[#D4CFC3] font-bold tabular-nums"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setEdits((p) => ({
                          ...p,
                          [m.menu_id]: { ...ed, qty: Number(ed.qty) + 1 },
                        }))
                      }
                      className="w-9 h-9 rounded-lg border border-[#D4CFC3] font-bold"
                    >
                      +
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() => onApproveOne(m.menu_id, Number(ed.qty), ed.note)}
                    className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white hover:bg-[#0E3B20]"
                  >
                    Simpan ({ed.qty})
                  </button>
                </div>

                <input
                  type="text"
                  value={ed.note}
                  onChange={(e) =>
                    setEdits((p) => ({ ...p, [m.menu_id]: { ...ed, note: e.target.value } }))
                  }
                  placeholder="Catatan dapur (opsional)..."
                  className="w-full px-3 py-2 text-sm rounded-lg border border-[#D4CFC3]"
                />
              </div>
            </div>
          );
        })}
      </section>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-1">Kebutuhan Total Bahan Baku &amp; Prioritas FEFO</h2>
        <p className="text-xs text-[#57534E] mb-3">
          Shortage: {ingredientsPlan?.shortage_count || 0} · Segera kadaluwarsa:{' '}
          {ingredientsPlan?.expiring_count || 0}
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E5E2D9] text-left text-xs uppercase text-[#57534E]">
                <th className="py-2 pr-3">Bahan Baku</th>
                <th className="py-2 px-3">Butuh Masak</th>
                <th className="py-2 px-3">Stok Gudang</th>
                <th className="py-2 px-3">Umur Simpan</th>
                <th className="py-2 pl-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E2D9]">
              {(ingredientsPlan?.ingredients || []).map((i) => (
                <tr key={i.ingredient_id}>
                  <td className="py-2.5 pr-3">
                    <div className="font-semibold">{i.name}</div>
                    <div className="text-xs text-[#57534E]">{i.priority_note}</div>
                  </td>
                  <td className="py-2.5 px-3 font-bold tabular-nums">
                    {i.required_qty} {i.unit}
                  </td>
                  <td className="py-2.5 px-3 tabular-nums">
                    {i.current_stock} {i.unit}
                  </td>
                  <td className="py-2.5 px-3 tabular-nums">{i.expiry_days_left} hari</td>
                  <td className="py-2.5 pl-3 text-xs font-semibold">{i.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
