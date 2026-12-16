import { useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { formatRp } from '../api';

export default function AiStudioTab({
  restaurantId,
  evaluation,
  lastTuneResult,
  aiRunning,
  onTuneModel,
  onTrainModel,
}) {
  const [cfg, setCfg] = useState({
    rf_n_estimators: evaluation?.config?.rf_n_estimators ?? 32,
    rf_max_depth: evaluation?.config?.rf_max_depth ?? 6,
    gb_n_estimators: evaluation?.config?.gb_n_estimators ?? 40,
    model_override: evaluation?.config?.model_override ?? 'auto',
  });

  if (!evaluation) return null;
  const imp = evaluation.impact_simulation || {};

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Studio Model AI</h1>
          <p className="text-sm text-[#57534E] mt-1">
            Latih, evaluasi, dan optimalkan model prediksi permintaan AI secara kronologis tanpa data leakage.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-3 py-1.5 rounded-full text-xs font-semibold bg-[#ECFDF5] text-[#14532D] border border-[#BBF7D0]">
            Engine: {evaluation.engine}
          </span>
          <button
            type="button"
            disabled={aiRunning}
            onClick={() => onTuneModel(restaurantId)}
            className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white disabled:opacity-50"
          >
            {aiRunning ? 'Sedang Auto-Tune...' : 'Auto-Tune & Latih Model AI'}
          </button>
        </div>
      </div>

      {lastTuneResult?.trials?.length > 0 && (
        <section className="bg-white border border-[#A7F3D0] rounded-2xl p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h2 className="text-base font-bold">Hasil Auto-Tune Hyperparameter</h2>
              <p className="text-xs text-[#57534E]">
                Profil terpilih: <strong>{lastTuneResult.selected_profile}</strong> · Model aktif:{' '}
                <strong>{lastTuneResult.active_model_name}</strong> (WAPE{' '}
                {lastTuneResult.after_metrics?.wape}%)
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#ECFDF5] text-[#14532D]">
              Validasi Internal {lastTuneResult.inner_val_days} Hari
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#E5E2D9] text-left text-xs uppercase text-[#57534E]">
                  <th className="py-2">Profil</th>
                  <th className="py-2">Model</th>
                  <th className="py-2">Inner-Val WAPE</th>
                  <th className="py-2">Inner-Val MAE</th>
                  <th className="py-2">Inner-Val RMSE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E2D9]">
                {lastTuneResult.trials.map((t, idx) => (
                  <tr key={`${t.profile}-${t.model_version}`} className={idx === 0 ? 'bg-[#ECFDF5]' : ''}>
                    <td className="py-2 font-semibold">
                      {t.profile}{' '}
                      {idx === 0 && (
                        <span className="ml-1.5 px-2 py-0.5 text-[11px] rounded-full bg-[#14532D] text-white">
                          TERPILIH
                        </span>
                      )}
                    </td>
                    <td className="py-2">{t.model_name}</td>
                    <td className="py-2 tabular-nums">{t.inner_val_wape}%</td>
                    <td className="py-2 tabular-nums">{t.inner_val_mae}</td>
                    <td className="py-2 tabular-nums">{t.inner_val_rmse}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-1">Pelatihan AI Kustom</h2>
        <p className="text-xs text-[#57534E] mb-3">
          Sesuaikan parameter Random Forest &amp; Gradient Boosting lalu latih ulang model prediksi cabang.
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-3">
          <div>
            <label className="block text-xs font-semibold mb-1">RF Trees ({cfg.rf_n_estimators})</label>
            <input
              type="range"
              min="16"
              max="80"
              step="4"
              value={cfg.rf_n_estimators}
              onChange={(e) => setCfg({ ...cfg, rf_n_estimators: Number(e.target.value) })}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">RF Max Depth ({cfg.rf_max_depth})</label>
            <input
              type="range"
              min="3"
              max="10"
              value={cfg.rf_max_depth}
              onChange={(e) => setCfg({ ...cfg, rf_max_depth: Number(e.target.value) })}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">GB Trees ({cfg.gb_n_estimators})</label>
            <input
              type="range"
              min="16"
              max="80"
              step="4"
              value={cfg.gb_n_estimators}
              onChange={(e) => setCfg({ ...cfg, gb_n_estimators: Number(e.target.value) })}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Pilihan Model</label>
            <select
              value={cfg.model_override}
              onChange={(e) => setCfg({ ...cfg, model_override: e.target.value })}
              className="w-full px-3 py-1.5 text-sm rounded-lg border border-[#D4CFC3]"
            >
              <option value="auto">Otomatis (WAPE Terendah)</option>
              <option value="ensemble-context-v1">Hybrid Ensemble (RF + GB)</option>
              <option value="rf-context-v1">Random Forest</option>
              <option value="gb-context-v1">Gradient Boosting</option>
            </select>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            disabled={aiRunning}
            onClick={() =>
              onTrainModel({
                restaurant_id: restaurantId,
                rf_n_estimators: cfg.rf_n_estimators,
                rf_max_depth: cfg.rf_max_depth,
                gb_n_estimators: cfg.gb_n_estimators,
                model_override: cfg.model_override,
                trigger_source: 'ui',
              })
            }
            className="px-4 py-2 text-sm font-semibold rounded-lg bg-[#059669] text-white disabled:opacity-50"
          >
            {aiRunning ? 'Sedang Melatih...' : 'Latih Model Sekarang'}
          </button>
          <span className="text-xs text-[#57534E]">
            Terakhir dilatih: <strong>{evaluation.trained_at}</strong> ({evaluation.train_duration_ms || 0} ms)
          </span>
        </div>
      </section>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-3">Evaluasi Model (Holdout Kronologis 28 Hari)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E5E2D9] text-left text-xs uppercase text-[#57534E]">
                <th className="py-2">Model</th>
                <th className="py-2">MAE</th>
                <th className="py-2">RMSE</th>
                <th className="py-2">WAPE (%)</th>
                <th className="py-2">Overproduction</th>
                <th className="py-2">Stockout</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E2D9]">
              {(evaluation.models || []).map((m) => (
                <tr
                  key={m.model_version}
                  className={m.model_version === evaluation.active_model_version ? 'bg-[#ECFDF5]' : ''}
                >
                  <td className="py-2.5 font-semibold">{m.model_name}</td>
                  <td className="py-2.5 tabular-nums">{m.mae}</td>
                  <td className="py-2.5 tabular-nums">{m.rmse}</td>
                  <td className="py-2.5 font-bold tabular-nums">{m.wape}%</td>
                  <td className="py-2.5 tabular-nums">{m.overproduction_rate}%</td>
                  <td className="py-2.5 tabular-nums">{m.stockout_rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-3">Backtest 28 Hari: Aktual vs Prediksi AI</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={evaluation.daily_backtest || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E2D9" />
              <XAxis dataKey="date" tickFormatter={(v) => String(v).slice(5)} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="actual_sold" name="Aktual" stroke="#1C1917" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="ai_forecast" name="Prediksi AI" stroke="#059669" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="baseline_forecast" name="Baseline" stroke="#78716C" strokeDasharray="4 4" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
          <div className="p-3 rounded-xl bg-[#ECFDF5]">
            <div className="text-xs text-[#14532D]">Pengurangan Waste (SDG #12)</div>
            <div className="text-lg font-extrabold">
              -{imp.waste_reduction_pct}% ({imp.waste_saved_kg} kg)
            </div>
          </div>
          <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E2D9]">
            <div className="text-xs text-[#57534E]">Penghematan Biaya</div>
            <div className="text-lg font-extrabold">{formatRp(imp.cost_saved_idr)}</div>
          </div>
          <div className="p-3 rounded-xl bg-[#ECFDF5]">
            <div className="text-xs text-[#14532D]">Emisi Dicegah (SDG #13)</div>
            <div className="text-lg font-extrabold">{imp.estimated_co2e_saved_kg} kg CO₂e</div>
          </div>
        </div>
      </section>

      <section className="bg-white border border-[#E5E2D9] rounded-2xl p-5 shadow-sm">
        <h2 className="text-base font-bold mb-3">Riwayat Pelatihan Model</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E5E2D9] text-left text-xs uppercase text-[#57534E]">
                <th className="py-2">Waktu</th>
                <th className="py-2">Sumber</th>
                <th className="py-2">Model Aktif</th>
                <th className="py-2">WAPE</th>
                <th className="py-2">MAE</th>
                <th className="py-2">Catatan</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E2D9]">
              {(evaluation.training_history || []).slice(0, 8).map((r) => (
                <tr key={r.id}>
                  <td className="py-2 text-xs tabular-nums">{r.created_at}</td>
                  <td className="py-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                        r.trigger_source === 'auto_tune' || r.trigger_source === 'ui'
                          ? 'bg-[#ECFDF5] text-[#14532D]'
                          : 'bg-[#FAF9F6] text-[#57534E] border border-[#E5E2D9]'
                      }`}
                    >
                      {String(r.trigger_source || 'api').toUpperCase()}
                    </span>
                  </td>
                  <td className="py-2 font-semibold">{r.active_model_name}</td>
                  <td className="py-2 tabular-nums">{r.best_wape}%</td>
                  <td className="py-2 tabular-nums">{r.best_mae}</td>
                  <td className="py-2 text-xs text-[#57534E]">{r.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
