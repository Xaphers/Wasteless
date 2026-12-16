import { useCallback, useEffect, useState } from 'react';
import { api } from './api';
import Sidebar from './components/Sidebar';
import OverviewTab from './components/OverviewTab';
import ForecastTab from './components/ForecastTab';
import ProductionTab from './components/ProductionTab';
import WasteTab from './components/WasteTab';
import AiStudioTab from './components/AiStudioTab';

function todayIso() {
  const d = new Date();
  const local = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
}

export default function App() {
  const [restaurants, setRestaurants] = useState([]);
  const [menus, setMenus] = useState([]);
  const [restaurantId, setRestaurantId] = useState('REST001');
  const [targetDate, setTargetDate] = useState(todayIso);
  const [activeTab, setActiveTab] = useState('overview');
  const [showGuide, setShowGuide] = useState(true);
  const [ctx, setCtx] = useState({
    weather: 'Sunny',
    has_promo: false,
    is_holiday: false,
    local_event: false,
    preset: 'normal',
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState(null);

  const [summary, setSummary] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [weekly, setWeekly] = useState(null);
  const [ingredientsPlan, setIngredientsPlan] = useState(null);
  const [waste, setWaste] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [lastTuneResult, setLastTuneResult] = useState(null);
  const [aiRunning, setAiRunning] = useState(false);

  const notify = useCallback((message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  }, []);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [restRes, menuRes, sumRes, fcRes, wkRes, ingRes, wasteRes, evalRes] =
        await Promise.all([
          api.getRestaurants(),
          api.getMenus(restaurantId),
          api.getDashboardSummary(restaurantId, targetDate),
          api.getDailyForecast(restaurantId, targetDate, ctx),
          api.getWeeklyForecast(restaurantId, targetDate, ctx),
          api.getIngredientPlan(restaurantId, targetDate),
          api.getWasteMonitoring(restaurantId),
          api.getEvaluationReport(restaurantId),
        ]);
      setRestaurants(restRes.restaurants || []);
      setMenus(menuRes.menus || []);
      setSummary(sumRes);
      setForecast(fcRes);
      setWeekly(wkRes);
      setIngredientsPlan(ingRes);
      setWaste(wasteRes);
      setEvaluation(evalRes);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [restaurantId, targetDate, ctx]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeRest = restaurants.find((r) => r.restaurant_id === restaurantId);

  return (
    <div className="min-h-screen flex bg-[#F6F5F0] text-[#1C1917]">
      <Sidebar
        restaurants={restaurants}
        restaurantId={restaurantId}
        onBranchChange={setRestaurantId}
        targetDate={targetDate}
        onDateChange={setTargetDate}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        summary={summary}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="bg-white/90 backdrop-blur border-b border-[#E5E2D9] px-5 py-3 flex items-center justify-between gap-3 sticky top-0 z-20">
          <div className="flex items-center gap-2.5 flex-wrap">
            <span className="md:hidden font-extrabold text-[#14532D]">WasteLess</span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#FFFBEB] text-[#92400E] border border-[#FDE68A]">
              Data Simulasi (180 Hari)
            </span>
            {summary?.data_freshness && (
              <span className="hidden sm:inline text-xs text-[#57534E]">
                Diperbarui: {summary.data_freshness}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setShowGuide(true);
                setActiveTab('overview');
              }}
              className="px-3 py-1.5 text-xs font-semibold text-[#57534E] hover:text-[#1C1917]"
            >
              Panduan Harian
            </button>
            <button
              type="button"
              onClick={loadData}
              className="px-3 py-1.5 text-xs font-semibold rounded-lg border border-[#D4CFC3] bg-white hover:bg-[#FAF9F6]"
            >
              Muat Ulang
            </button>
          </div>
        </header>

        <main className="p-4 sm:p-6 pb-24 md:pb-8 max-w-7xl w-full mx-auto">
          {error ? (
            <div className="bg-white border border-[#FECACA] rounded-2xl p-6">
              <h1 className="text-lg font-bold text-[#991B1B]">Gagal Memuat Data</h1>
              <p className="text-sm text-[#57534E] mt-1">{error}</p>
              <button
                type="button"
                onClick={loadData}
                className="mt-3 px-4 py-2 text-sm font-semibold rounded-lg bg-[#14532D] text-white"
              >
                Coba Lagi
              </button>
            </div>
          ) : loading && !summary ? (
            <div className="py-16 text-center text-sm text-[#57534E]">
              Menyiapkan dashboard WasteLess AI...
            </div>
          ) : (
            <>
              {activeTab === 'overview' && (
                <OverviewTab
                  summary={summary}
                  ingredientsPlan={ingredientsPlan}
                  targetDate={targetDate}
                  showGuide={showGuide}
                  onToggleGuide={() => setShowGuide(false)}
                  onJumpTab={setActiveTab}
                  onUpdateSafety={async (safetyPct, pref) => {
                    await api.updateSettings(restaurantId, {
                      safety_stock_pct: safetyPct,
                      stockout_risk_preference: pref,
                    });
                    notify(`Safety Stock diubah menjadi ${Math.round(safetyPct * 100)}%.`);
                    loadData();
                  }}
                />
              )}

              {activeTab === 'forecast' && (
                <ForecastTab
                  forecast={forecast}
                  weekly={weekly}
                  targetDate={targetDate}
                  ctx={ctx}
                  onChangeCtx={setCtx}
                  onPickDate={setTargetDate}
                  onGoPlan={() => setActiveTab('production')}
                  onCreateMenu={async (body) => {
                    const res = await api.createMenu({ ...body, restaurant_id: restaurantId });
                    notify(`Menu "${res.menu.name}" ditambahkan!`);
                    loadData();
                  }}
                />
              )}

              {activeTab === 'production' && (
                <ProductionTab
                  forecast={forecast}
                  ingredientsPlan={ingredientsPlan}
                  restaurantName={activeRest?.name || restaurantId}
                  onApproveOne={async (menuId, qty, note) => {
                    await api.approveProduction({
                      restaurant_id: restaurantId,
                      target_date: targetDate,
                      menu_id: menuId,
                      approved_production: qty,
                      manager_note: note,
                    });
                    notify(`Rencana ${menuId} (${qty} porsi) tersimpan.`);
                    loadData();
                  }}
                  onApproveAll={async () => {
                    const res = await api.approveAllProduction({
                      restaurant_id: restaurantId,
                      target_date: targetDate,
                    });
                    notify(`${res.approved_now} menu disetujui massal!`);
                    loadData();
                  }}
                  onNotify={notify}
                />
              )}

              {activeTab === 'waste' && (
                <WasteTab
                  restaurantId={restaurantId}
                  targetDate={targetDate}
                  menus={menus}
                  waste={waste}
                  forecast={forecast}
                  onRecordWaste={async (body) => {
                    const res = await api.recordWaste(body);
                    notify(`Limbah tercatat (${res.quantity_kg} kg).`);
                    loadData();
                  }}
                  onRecordSales={async (body, autoRetrain) => {
                    await api.recordSales(body);
                    if (autoRetrain) {
                      await api.retrainModel(restaurantId);
                      notify('Penjualan tersimpan & AI dilatih ulang!');
                    } else {
                      notify('Penjualan aktual tersimpan.');
                    }
                    loadData();
                  }}
                />
              )}

              {activeTab === 'ai' && (
                <AiStudioTab
                  restaurantId={restaurantId}
                  evaluation={evaluation}
                  lastTuneResult={lastTuneResult}
                  aiRunning={aiRunning}
                  onTuneModel={async (rid) => {
                    setAiRunning(true);
                    try {
                      const res = await api.tuneModel(rid);
                      setLastTuneResult(res);
                      notify(
                        `Auto-Tune selesai! Model: ${res.active_model_name} (WAPE ${res.after_metrics?.wape}%)`,
                      );
                      await loadData();
                    } catch (err) {
                      notify(err.message, 'error');
                    } finally {
                      setAiRunning(false);
                    }
                  }}
                  onTrainModel={async (body) => {
                    setAiRunning(true);
                    try {
                      const res = await api.trainModel(body);
                      notify(
                        `Pelatihan selesai! Model aktif: ${res.active_model_name}`,
                      );
                      await loadData();
                    } catch (err) {
                      notify(err.message, 'error');
                    } finally {
                      setAiRunning(false);
                    }
                  }}
                />
              )}
            </>
          )}
        </main>
      </div>

      {toast && (
        <div
          className={`fixed right-5 bottom-20 md:bottom-5 px-4 py-2.5 rounded-xl text-sm font-semibold text-white shadow-lg z-50 ${
            toast.type === 'error' ? 'bg-[#DC2626]' : 'bg-[#14532D]'
          }`}
        >
          {toast.message}
        </div>
      )}
    </div>
  );
}
