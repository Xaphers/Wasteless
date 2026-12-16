"""
WasteLess AI Forecasting & Prescriptive Optimization Engine.

Dual-Backend Architecture:
- Uses numpy + pandas + scikit-learn when installed.
- Automatically falls back to a genuine, zero-dependency Pure-Python CART
  Random Forest + Gradient Boosting + Hybrid Ensemble engine when running
  in lean environments (pure Python 3.12 stdlib).

Implements:
1. Data validation & strictly causal (leak-free) time-series feature engineering.
2. 4-Model comparison on chronological holdout split:
   - Baseline: Same-Day-of-Week Moving Average (baseline-dow-v1)
   - Random Forest Regressor with tree-level uncertainty (rf-context-v1)
   - Gradient Boosting Regressor (gb-context-v1)
   - Hybrid Ensemble RF + GB (ensemble-context-v1)
3. Leak-free chronological nested hyperparameter optimization (`tune_hyperparameters`).
4. Prescriptive Production Recommendations, 7-day demand outlook, and FEFO
   aggregated ingredient requirements.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
import json
import math
from operator import itemgetter
import random
from statistics import mean, stdev
import time
from typing import Any

from app.database import get_connection

try:
    import numpy as np  # type: ignore
    import pandas as pd  # type: ignore
    from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor  # type: ignore
    from sklearn.metrics import mean_absolute_error, root_mean_squared_error  # type: ignore

    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


WEATHER_MAP = {"Sunny": 0, "Cloudy": 1, "Rain": 2, "Storm": 3}
DOW_NAMES_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

FEATURE_COLS = [
    "menu_code",
    "day_of_week",
    "is_weekend",
    "day_of_month",
    "month",
    "is_payday",
    "is_holiday",
    "weather_code",
    "has_promo",
    "local_event",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_std_7",
    "same_dow_mean_28",
]

DEFAULT_TRAIN_CONFIG: dict[str, Any] = {
    "rf_n_estimators": 32,
    "rf_max_depth": 6,
    "gb_n_estimators": 40,
    "gb_learning_rate": 0.08,
    "gb_max_depth": 3,
    "test_days": 28,
    "model_override": "auto",
}

# In-memory cache of trained artifacts per restaurant
_MODEL_CACHE: dict[str, dict[str, Any]] = {}


def clear_model_cache(restaurant_id: str | None = None) -> None:
    if restaurant_id is None:
        _MODEL_CACHE.clear()
    else:
        _MODEL_CACHE.pop(restaurant_id, None)


def get_engine_name() -> str:
    return "scikit-learn" if HAS_SKLEARN else "pure-python-ml"


# ---------------------------------------------------------------------------
# Pure-Python CART Decision Tree, Random Forest, and Gradient Boosting
# ---------------------------------------------------------------------------

class _TreeNode:
    __slots__ = ("feature_idx", "threshold", "left", "right", "value")

    def __init__(
        self,
        value: float,
        feature_idx: int | None = None,
        threshold: float | None = None,
        left: "_TreeNode | None" = None,
        right: "_TreeNode | None" = None,
    ) -> None:
        self.value = value
        self.feature_idx = feature_idx
        self.threshold = threshold
        self.left = left
        self.right = right


class _DecisionTreeRegressor:
    """Fast Pure-Python CART Regression Tree with exact variance-reduction splitting."""

    def __init__(
        self,
        max_depth: int = 6,
        min_samples_leaf: int = 2,
        max_features: int | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.max_depth = max_depth
        self.min_samples_leaf = max(1, min_samples_leaf)
        self.max_features = max_features
        self.rng = rng or random.Random(42)
        self.root: _TreeNode | None = None
        self.feature_gains: list[float] = []

    def fit(self, X: list[list[float]], y: list[float]) -> "_DecisionTreeRegressor":
        n_features = len(X[0]) if X else len(FEATURE_COLS)
        self.feature_gains = [0.0] * n_features
        indices = list(range(len(X)))
        self.root = self._build(X, y, indices, 0, n_features)
        return self

    def _build(
        self,
        X: list[list[float]],
        y: list[float],
        indices: list[int],
        depth: int,
        n_features: int,
    ) -> _TreeNode:
        n = len(indices)
        total_sum = 0.0
        for i in indices:
            total_sum += y[i]
        node_val = total_sum / n if n > 0 else 0.0

        if depth >= self.max_depth or n < 2 * self.min_samples_leaf:
            return _TreeNode(value=node_val)

        # Check target constancy quickly
        first_y = y[indices[0]]
        if all(y[i] == first_y for i in indices):
            return _TreeNode(value=node_val)

        if self.max_features is not None and self.max_features < n_features:
            cand_features = self.rng.sample(range(n_features), self.max_features)
        else:
            cand_features = list(range(n_features))

        parent_score = (total_sum * total_sum) / n
        best_gain = 1e-9
        best_feat = None
        best_thresh = None

        min_leaf = self.min_samples_leaf
        step = max(1, (n - 2 * min_leaf) // 12)
        key0 = itemgetter(0)

        for f in cand_features:
            pairs = sorted(((X[i][f], y[i]) for i in indices), key=key0)
            left_sum = 0.0
            last_k = -step
            for k in range(n - 1):
                xv, yv = pairs[k]
                left_sum += yv
                left_n = k + 1
                if left_n < min_leaf:
                    continue
                right_n = n - left_n
                if right_n < min_leaf:
                    break
                next_x = pairs[k + 1][0]
                if xv == next_x:
                    continue
                if step > 1 and (k - last_k) < step:
                    continue
                last_k = k
                right_sum = total_sum - left_sum
                gain = (left_sum * left_sum) / left_n + (right_sum * right_sum) / right_n - parent_score
                if gain > best_gain:
                    best_gain = gain
                    best_feat = f
                    best_thresh = 0.5 * (xv + next_x)

        if best_feat is None or best_thresh is None:
            return _TreeNode(value=node_val)

        best_left = [i for i in indices if X[i][best_feat] <= best_thresh]
        best_right = [i for i in indices if X[i][best_feat] > best_thresh]

        self.feature_gains[best_feat] += best_gain
        left_node = self._build(X, y, best_left, depth + 1, n_features)
        right_node = self._build(X, y, best_right, depth + 1, n_features)
        return _TreeNode(
            value=node_val,
            feature_idx=best_feat,
            threshold=best_thresh,
            left=left_node,
            right=right_node,
        )

    def predict_one(self, row: list[float]) -> float:
        node = self.root
        while node is not None and node.feature_idx is not None and node.threshold is not None:
            if row[node.feature_idx] <= node.threshold:
                node = node.left
            else:
                node = node.right
        return node.value if node is not None else 0.0

    def predict(self, X: list[list[float]]) -> list[float]:
        return [self.predict_one(row) for row in X]


class _PureRandomForestRegressor:
    """Bootstrap-bagged Random Forest Regressor with per-tree uncertainty estimates."""

    def __init__(
        self,
        n_estimators: int = 32,
        max_depth: int = 6,
        min_samples_leaf: int = 2,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.trees: list[_DecisionTreeRegressor] = []
        self.feature_importances_: list[float] = []

    def fit(self, X: list[list[float]], y: list[float]) -> "_PureRandomForestRegressor":
        rng = random.Random(self.random_state)
        n = len(X)
        n_features = len(X[0]) if X else len(FEATURE_COLS)
        max_feat = max(4, int(round(n_features * 0.65)))
        self.trees = []
        total_gains = [0.0] * n_features

        for _ in range(self.n_estimators):
            sample_idx = [rng.randrange(n) for _ in range(n)]
            Xs = [X[i] for i in sample_idx]
            ys = [y[i] for i in sample_idx]
            tree = _DecisionTreeRegressor(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=max_feat,
                rng=rng,
            ).fit(Xs, ys)
            self.trees.append(tree)
            for j, g in enumerate(tree.feature_gains):
                total_gains[j] += g

        gain_sum = sum(total_gains)
        if gain_sum > 0:
            self.feature_importances_ = [g / gain_sum for g in total_gains]
        else:
            self.feature_importances_ = [1.0 / n_features] * n_features
        return self

    def predict(self, X: list[list[float]]) -> list[float]:
        if not self.trees:
            return [0.0] * len(X)
        k = len(self.trees)
        out = []
        for row in X:
            s = 0.0
            for t in self.trees:
                s += t.predict_one(row)
            out.append(s / k)
        return out

    def predict_one_with_std(self, row: list[float]) -> tuple[float, float]:
        if not self.trees:
            return 0.0, 2.0
        preds = [t.predict_one(row) for t in self.trees]
        avg = sum(preds) / len(preds)
        var = sum((p - avg) ** 2 for p in preds) / len(preds)
        return avg, math.sqrt(var)


class _PureGradientBoostingRegressor:
    """Stagewise Additive Gradient Boosting Regressor fitting residuals."""

    def __init__(
        self,
        n_estimators: int = 40,
        learning_rate: float = 0.08,
        max_depth: int = 3,
        min_samples_leaf: int = 4,
        subsample: float = 0.85,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.subsample = subsample
        self.random_state = random_state
        self.init_val: float = 0.0
        self.trees: list[_DecisionTreeRegressor] = []

    def fit(self, X: list[list[float]], y: list[float]) -> "_PureGradientBoostingRegressor":
        rng = random.Random(self.random_state)
        n = len(X)
        self.init_val = sum(y) / n if n > 0 else 0.0
        preds = [self.init_val] * n
        self.trees = []
        sub_n = max(10, int(round(n * self.subsample)))

        for _ in range(self.n_estimators):
            if sub_n < n:
                idx = rng.sample(range(n), sub_n)
            else:
                idx = list(range(n))
            Xs = [X[i] for i in idx]
            residuals = [y[i] - preds[i] for i in idx]
            tree = _DecisionTreeRegressor(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=None,
                rng=rng,
            ).fit(Xs, residuals)
            self.trees.append(tree)
            lr = self.learning_rate
            for i in range(n):
                preds[i] += lr * tree.predict_one(X[i])
        return self

    def predict(self, X: list[list[float]]) -> list[float]:
        out = []
        lr = self.learning_rate
        init_v = self.init_val
        for row in X:
            val = init_v
            for t in self.trees:
                val += lr * t.predict_one(row)
            out.append(val)
        return out


# ---------------------------------------------------------------------------
# Pure-Python Metric & Data Helpers (Work with or without numpy/pandas)
# ---------------------------------------------------------------------------

def _calc_metrics(y_true: list[float], y_pred: list[float], safety_stock_pct: float) -> dict[str, float]:
    n = len(y_true)
    if n == 0:
        return {"mae": 0.0, "rmse": 0.0, "wape": 0.0, "overproduction_rate": 0.0, "stockout_rate": 0.0}

    abs_err = 0.0
    sq_err = 0.0
    true_sum = 0.0
    total_prep = 0.0
    unsold_sum = 0.0
    stockout_cnt = 0

    for yt, yp in zip(y_true, y_pred):
        yp_clamped = max(0.0, float(yp))
        err = abs(yt - yp_clamped)
        abs_err += err
        sq_err += (yt - yp_clamped) ** 2
        true_sum += abs(yt)

        prep = math.ceil(yp_clamped * (1.0 + safety_stock_pct))
        total_prep += prep
        if prep > yt:
            unsold_sum += (prep - yt)
        if yt > prep:
            stockout_cnt += 1

    mae = abs_err / n
    rmse = math.sqrt(sq_err / n)
    wape = (abs_err / true_sum * 100.0) if true_sum > 0 else 0.0
    overprod = (unsold_sum / total_prep * 100.0) if total_prep > 0 else 0.0
    stockout = (stockout_cnt / n * 100.0)
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "wape": round(wape, 2),
        "overproduction_rate": round(overprod, 2),
        "stockout_rate": round(stockout, 2),
    }


def _load_clean_rows(restaurant_id: str) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.*, m.name AS menu_name, m.category, m.unit_cost, m.selling_price,
               m.portion_weight_kg, m.max_daily_capacity, m.available_portions
        FROM sales_records s
        JOIN menus m ON s.menu_id = m.menu_id
        WHERE s.restaurant_id = ?
        ORDER BY s.menu_id ASC, s.date ASC
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    dedup: dict[tuple[str, str], dict[str, Any]] = {}
    for r in rows:
        d = dict(r)
        try:
            dt = datetime.strptime(str(d["date"])[:10], "%Y-%m-%d").date()
        except ValueError:
            continue
        units_sold = d.get("units_sold")
        if units_sold is None or int(units_sold) < 0:
            continue
        d["date_obj"] = dt
        d["date_str"] = dt.isoformat()
        d["weather"] = d.get("weather") or "Sunny"
        d["is_holiday"] = int(d.get("is_holiday") or 0)
        d["has_promo"] = int(d.get("has_promo") or 0)
        d["local_event"] = int(d.get("local_event") or 0)
        d["units_sold"] = float(units_sold)
        d["units_produced"] = float(d.get("units_produced") or 0)
        dedup[(d["menu_id"], d["date_str"])] = d

    cleaned = list(dedup.values())
    cleaned.sort(key=lambda r: (r["menu_id"], r["date_obj"]))
    return cleaned


def _engineer_feature_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    by_menu: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_menu[r["menu_id"]].append(r)

    menu_ids = sorted(by_menu.keys())
    menu_to_code = {mid: idx for idx, mid in enumerate(menu_ids)}
    feat_rows: list[dict[str, Any]] = []

    for mid in menu_ids:
        m_rows = sorted(by_menu[mid], key=lambda r: r["date_obj"])
        sold_hist: list[float] = []
        dow_hist: dict[int, list[float]] = defaultdict(list)

        for idx, r in enumerate(m_rows):
            dt: date = r["date_obj"]
            dow = dt.weekday()
            sold = r["units_sold"]

            if idx >= 14:
                lag_1 = sold_hist[-1]
                lag_7 = sold_hist[-7]
                lag_14 = sold_hist[-14]
                win_7 = sold_hist[-7:]
                rolling_mean_7 = sum(win_7) / 7.0
                rolling_std_7 = stdev(win_7) if len(win_7) >= 2 else 2.0
                same_dow_prev = dow_hist[dow][-4:]
                same_dow_mean_28 = (sum(same_dow_prev) / len(same_dow_prev)) if same_dow_prev else rolling_mean_7

                feat_vec = [
                    float(menu_to_code[mid]),
                    float(dow),
                    float(1 if dow >= 5 else 0),
                    float(dt.day),
                    float(dt.month),
                    float(1 if 25 <= dt.day <= 29 else 0),
                    float(r["is_holiday"]),
                    float(WEATHER_MAP.get(r["weather"], 0)),
                    float(r["has_promo"]),
                    float(r["local_event"]),
                    float(lag_1),
                    float(lag_7),
                    float(lag_14),
                    float(rolling_mean_7),
                    float(rolling_std_7),
                    float(same_dow_mean_28),
                ]

                feat_rows.append(
                    {
                        "date_obj": dt,
                        "date_str": r["date_str"],
                        "menu_id": mid,
                        "menu_name": r["menu_name"],
                        "units_sold": sold,
                        "units_produced": r["units_produced"],
                        "unit_cost": float(r["unit_cost"]),
                        "portion_weight_kg": float(r["portion_weight_kg"]),
                        "same_dow_mean_28": same_dow_mean_28,
                        "features": feat_vec,
                    }
                )

            sold_hist.append(sold)
            dow_hist[dow].append(sold)

    return feat_rows, menu_to_code


def _fit_and_predict_models(
    X_train: list[list[float]],
    y_train: list[float],
    X_eval: list[list[float]],
    cfg: dict[str, Any],
) -> tuple[Any, Any, list[float], list[float], list[float], list[float]]:
    rf_n = int(cfg.get("rf_n_estimators", DEFAULT_TRAIN_CONFIG["rf_n_estimators"]))
    rf_d = int(cfg.get("rf_max_depth", DEFAULT_TRAIN_CONFIG["rf_max_depth"]))
    gb_n = int(cfg.get("gb_n_estimators", DEFAULT_TRAIN_CONFIG["gb_n_estimators"]))
    gb_lr = float(cfg.get("gb_learning_rate", DEFAULT_TRAIN_CONFIG["gb_learning_rate"]))
    gb_d = int(cfg.get("gb_max_depth", DEFAULT_TRAIN_CONFIG["gb_max_depth"]))

    if HAS_SKLEARN:
        X_tr_df = pd.DataFrame(X_train, columns=FEATURE_COLS)
        X_ev_df = pd.DataFrame(X_eval, columns=FEATURE_COLS)
        y_tr_np = np.array(y_train, dtype=float)

        rf_model = RandomForestRegressor(
            n_estimators=max(40, rf_n * 3),
            max_depth=max(6, rf_d + 2),
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
        rf_model.fit(X_tr_df, y_tr_np)
        y_pred_rf = [max(0.0, float(v)) for v in rf_model.predict(X_ev_df)]

        gb_model = GradientBoostingRegressor(
            n_estimators=max(60, gb_n * 3),
            learning_rate=gb_lr,
            max_depth=gb_d,
            subsample=0.9,
            random_state=42,
        )
        gb_model.fit(X_tr_df, y_tr_np)
        y_pred_gb = [max(0.0, float(v)) for v in gb_model.predict(X_ev_df)]
        importances = [float(v) for v in rf_model.feature_importances_]
    else:
        rf_model = _PureRandomForestRegressor(
            n_estimators=rf_n,
            max_depth=rf_d,
            min_samples_leaf=2,
            random_state=42,
        ).fit(X_train, y_train)
        y_pred_rf = [max(0.0, v) for v in rf_model.predict(X_eval)]

        gb_model = _PureGradientBoostingRegressor(
            n_estimators=gb_n,
            learning_rate=gb_lr,
            max_depth=gb_d,
            min_samples_leaf=4,
            subsample=0.85,
            random_state=42,
        ).fit(X_train, y_train)
        y_pred_gb = [max(0.0, v) for v in gb_model.predict(X_eval)]
        importances = list(rf_model.feature_importances_)

    y_pred_ens = [0.5 * r + 0.5 * g for r, g in zip(y_pred_rf, y_pred_gb)]
    return rf_model, gb_model, y_pred_rf, y_pred_gb, y_pred_ens, importances


def _fit_full_models(
    X_full: list[list[float]],
    y_full: list[float],
    cfg: dict[str, Any],
) -> tuple[Any, Any, list[float]]:
    rf_n = int(cfg.get("rf_n_estimators", DEFAULT_TRAIN_CONFIG["rf_n_estimators"]))
    rf_d = int(cfg.get("rf_max_depth", DEFAULT_TRAIN_CONFIG["rf_max_depth"]))
    gb_n = int(cfg.get("gb_n_estimators", DEFAULT_TRAIN_CONFIG["gb_n_estimators"]))
    gb_lr = float(cfg.get("gb_learning_rate", DEFAULT_TRAIN_CONFIG["gb_learning_rate"]))
    gb_d = int(cfg.get("gb_max_depth", DEFAULT_TRAIN_CONFIG["gb_max_depth"]))

    if HAS_SKLEARN:
        X_df = pd.DataFrame(X_full, columns=FEATURE_COLS)
        y_np = np.array(y_full, dtype=float)
        rf_full = RandomForestRegressor(
            n_estimators=max(40, rf_n * 3),
            max_depth=max(6, rf_d + 2),
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ).fit(X_df, y_np)
        gb_full = GradientBoostingRegressor(
            n_estimators=max(60, gb_n * 3),
            learning_rate=gb_lr,
            max_depth=gb_d,
            subsample=0.9,
            random_state=42,
        ).fit(X_df, y_np)
        importances = [float(v) for v in rf_full.feature_importances_]
        return rf_full, gb_full, importances

    rf_full = _PureRandomForestRegressor(
        n_estimators=rf_n,
        max_depth=rf_d,
        min_samples_leaf=2,
        random_state=42,
    ).fit(X_full, y_full)
    gb_full = _PureGradientBoostingRegressor(
        n_estimators=gb_n,
        learning_rate=gb_lr,
        max_depth=gb_d,
        min_samples_leaf=4,
        subsample=0.85,
        random_state=42,
    ).fit(X_full, y_full)
    return rf_full, gb_full, list(rf_full.feature_importances_)


# ---------------------------------------------------------------------------
# Core Training, Evaluation & Hyperparameter Tuning
# ---------------------------------------------------------------------------

def train_and_evaluate(
    restaurant_id: str,
    force_retrain: bool = False,
    config: dict[str, Any] | None = None,
    trigger_source: str = "api",
    notes: str = "",
) -> dict[str, Any]:
    if not force_retrain and config is None and restaurant_id in _MODEL_CACHE:
        return _MODEL_CACHE[restaurant_id]

    cfg = {**DEFAULT_TRAIN_CONFIG, **(config or {})}
    t0 = time.perf_counter()

    rows = _load_clean_rows(restaurant_id)
    if not rows or len(rows) < 30:
        raise ValueError(f"Data historis tidak cukup untuk melatih model restoran {restaurant_id}.")

    conn = get_connection()
    rest_row = conn.execute(
        "SELECT safety_stock_pct, kitchen_capacity FROM restaurants WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()
    safety_pct = float(rest_row["safety_stock_pct"]) if rest_row else 0.10

    feat_rows, menu_to_code = _engineer_feature_rows(rows)
    if len(feat_rows) < 20:
        conn.close()
        raise ValueError(f"Baris fitur setelah warmup tidak mencukupi untuk {restaurant_id}.")

    unique_dates = sorted({r["date_obj"] for r in feat_rows})
    req_test_days = int(cfg.get("test_days", 28))
    test_days = min(req_test_days, max(7, len(unique_dates) // 4))
    split_date = unique_dates[-test_days]

    train_rows = [r for r in feat_rows if r["date_obj"] < split_date]
    test_rows = [r for r in feat_rows if r["date_obj"] >= split_date]

    X_train = [r["features"] for r in train_rows]
    y_train = [r["units_sold"] for r in train_rows]
    X_test = [r["features"] for r in test_rows]
    y_test = [r["units_sold"] for r in test_rows]

    y_pred_base = [r["same_dow_mean_28"] for r in test_rows]

    _, _, y_pred_rf, y_pred_gb, y_pred_ens, _ = _fit_and_predict_models(
        X_train, y_train, X_test, cfg
    )

    candidates = [
        ("Baseline (Same-DOW Moving Avg)", "baseline-dow-v1", y_pred_base),
        ("Random Forest Regressor", "rf-context-v1", y_pred_rf),
        ("Gradient Boosting Regressor", "gb-context-v1", y_pred_gb),
        ("Hybrid Ensemble (RF + GB)", "ensemble-context-v1", y_pred_ens),
    ]

    evaluations: list[dict[str, Any]] = []
    preds_by_ver: dict[str, list[float]] = {}
    for name, version, preds in candidates:
        m = _calc_metrics(y_test, preds, safety_pct)
        preds_by_ver[version] = preds
        evaluations.append(
            {
                "model_name": name,
                "model_version": version,
                "mae": m["mae"],
                "rmse": m["rmse"],
                "wape": m["wape"],
                "overproduction_rate": m["overproduction_rate"],
                "stockout_rate": m["stockout_rate"],
                "train_rows": len(train_rows),
                "test_rows": len(test_rows),
            }
        )

    override = str(cfg.get("model_override", "auto") or "auto")
    if override in preds_by_ver:
        best_eval = next(e for e in evaluations if e["model_version"] == override)
    else:
        best_eval = min(evaluations, key=lambda e: (e["wape"], e["mae"]))
    best_version = best_eval["model_version"]
    best_preds = preds_by_ver[best_version]

    # Refit active ML models on full dataset for live future forecasting
    X_full = [r["features"] for r in feat_rows]
    y_full = [r["units_sold"] for r in feat_rows]
    rf_full, gb_full, importances = _fit_full_models(X_full, y_full, cfg)

    # Persist evaluation results to SQLite
    cur = conn.cursor()
    cur.execute("DELETE FROM model_evaluations WHERE restaurant_id = ?", (restaurant_id,))
    trained_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for ev in evaluations:
        cur.execute(
            """
            INSERT INTO model_evaluations
            (restaurant_id, model_name, model_version, mae, rmse, wape,
             overproduction_rate, stockout_rate, train_rows, test_rows, is_active, trained_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                restaurant_id,
                ev["model_name"],
                ev["model_version"],
                ev["mae"],
                ev["rmse"],
                ev["wape"],
                ev["overproduction_rate"],
                ev["stockout_rate"],
                ev["train_rows"],
                ev["test_rows"],
                1 if ev["model_version"] == best_version else 0,
                trained_at,
            ),
        )

    # Daily backtest + SDG #12/#13 impact comparison on holdout window
    daily_agg: dict[str, dict[str, float]] = {}
    manual_waste_kg = 0.0
    ai_waste_kg = 0.0
    manual_waste_cost = 0.0
    ai_waste_cost = 0.0

    for row, ai_p, base_p in zip(test_rows, best_preds, y_pred_base):
        d_str = row["date_str"]
        if d_str not in daily_agg:
            daily_agg[d_str] = {
                "actual_sold": 0.0,
                "ai_forecast": 0.0,
                "baseline_forecast": 0.0,
                "manual_produced": 0.0,
                "ai_recommended_prep": 0.0,
            }
        sold = row["units_sold"]
        manual_prod = row["units_produced"]
        ai_prep = float(math.ceil(max(0.0, ai_p) * (1.0 + safety_pct)))

        daily_agg[d_str]["actual_sold"] += sold
        daily_agg[d_str]["ai_forecast"] += max(0.0, ai_p)
        daily_agg[d_str]["baseline_forecast"] += max(0.0, base_p)
        daily_agg[d_str]["manual_produced"] += manual_prod
        daily_agg[d_str]["ai_recommended_prep"] += ai_prep

        m_unsold = max(0.0, manual_prod - sold)
        a_unsold = max(0.0, ai_prep - sold)
        manual_waste_kg += m_unsold * row["portion_weight_kg"]
        ai_waste_kg += a_unsold * row["portion_weight_kg"]
        manual_waste_cost += m_unsold * row["unit_cost"]
        ai_waste_cost += a_unsold * row["unit_cost"]

    waste_saved_kg = max(0.0, manual_waste_kg - ai_waste_kg)
    cost_saved_idr = max(0.0, manual_waste_cost - ai_waste_cost)
    waste_reduction_pct = round((waste_saved_kg / manual_waste_kg) * 100, 1) if manual_waste_kg > 0 else 0.0

    daily_backtest_list = [
        {
            "date": d_str,
            "actual_sold": int(round(vals["actual_sold"])),
            "ai_forecast": int(round(vals["ai_forecast"])),
            "baseline_forecast": int(round(vals["baseline_forecast"])),
            "manual_produced": int(round(vals["manual_produced"])),
            "ai_recommended_prep": int(round(vals["ai_recommended_prep"])),
        }
        for d_str, vals in sorted(daily_agg.items())
    ]

    feature_importance = sorted(
        [
            {"feature": col, "importance": round(float(imp) * 100, 1)}
            for col, imp in zip(FEATURE_COLS, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:8]

    engine_name = get_engine_name()
    elapsed_ms = int(round((time.perf_counter() - t0) * 1000))

    # Record training run history
    cur.execute(
        """
        INSERT INTO training_runs
        (restaurant_id, trigger_source, engine, active_model_name, active_model_version,
         best_wape, best_mae, waste_reduction_pct, config_json, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            restaurant_id,
            trigger_source,
            engine_name,
            best_eval["model_name"],
            best_version,
            best_eval["wape"],
            best_eval["mae"],
            waste_reduction_pct,
            json.dumps(cfg),
            notes or f"Trained in {elapsed_ms} ms ({len(train_rows)} train / {len(test_rows)} holdout rows)",
            trained_at,
        ),
    )
    conn.commit()
    conn.close()

    bundle = {
        "restaurant_id": restaurant_id,
        "engine": engine_name,
        "trained_at": trained_at,
        "train_duration_ms": elapsed_ms,
        "config": cfg,
        "active_model_version": best_version,
        "active_model_name": best_eval["model_name"],
        "rf_model": rf_full,
        "gb_model": gb_full,
        "menu_to_code": menu_to_code,
        "evaluations": evaluations,
        "daily_backtest": daily_backtest_list,
        "feature_importance": feature_importance,
        "impact_simulation": {
            "test_window_days": int(test_days),
            "manual_waste_kg": round(manual_waste_kg, 2),
            "ai_simulated_waste_kg": round(ai_waste_kg, 2),
            "waste_saved_kg": round(waste_saved_kg, 2),
            "waste_reduction_pct": waste_reduction_pct,
            "manual_waste_cost_idr": int(round(manual_waste_cost)),
            "ai_simulated_waste_cost_idr": int(round(ai_waste_cost)),
            "cost_saved_idr": int(round(cost_saved_idr)),
            "estimated_co2e_saved_kg": round(waste_saved_kg * 2.5, 2),
            "methodology_note": (
                f"Simulasi berbasis holdout test {test_days} hari (data simulasi). "
                "Faktor emisi estimasi 2.5 kg CO2e/kg food waste."
            ),
        },
    }

    _MODEL_CACHE[restaurant_id] = bundle
    return bundle


def tune_hyperparameters(restaurant_id: str, trigger_source: str = "auto_tune") -> dict[str, Any]:
    """
    Leak-free chronological nested hyperparameter optimization.
    Evaluates profiles strictly on inner validation inside train_rows (never peeking at holdout test_rows),
    then runs a single clean evaluation on the untouched 28-day holdout test_rows.
    """
    before_bundle = train_and_evaluate(restaurant_id, force_retrain=False, trigger_source="startup")
    before_eval = next(
        e for e in before_bundle["evaluations"] if e["model_version"] == before_bundle["active_model_version"]
    )

    rows = _load_clean_rows(restaurant_id)
    conn = get_connection()
    rest_row = conn.execute(
        "SELECT safety_stock_pct FROM restaurants WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchone()
    conn.close()
    safety_pct = float(rest_row["safety_stock_pct"]) if rest_row else 0.10

    feat_rows, _ = _engineer_feature_rows(rows)
    unique_dates = sorted({r["date_obj"] for r in feat_rows})
    test_days = min(28, max(7, len(unique_dates) // 4))
    holdout_split = unique_dates[-test_days]

    # Strictly use ONLY pre-holdout training rows for inner tuning
    train_pool = [r for r in feat_rows if r["date_obj"] < holdout_split]
    train_dates = sorted({r["date_obj"] for r in train_pool})
    inner_val_days = min(21, max(7, len(train_dates) // 5))
    inner_split = train_dates[-inner_val_days]

    inner_train = [r for r in train_pool if r["date_obj"] < inner_split]
    inner_val = [r for r in train_pool if r["date_obj"] >= inner_split]

    X_in_tr = [r["features"] for r in inner_train]
    y_in_tr = [r["units_sold"] for r in inner_train]
    X_in_val = [r["features"] for r in inner_val]
    y_in_val = [r["units_sold"] for r in inner_val]

    profiles: list[tuple[str, dict[str, Any]]] = [
        (
            "compact_fast",
            {
                "rf_n_estimators": 24,
                "rf_max_depth": 5,
                "gb_n_estimators": 30,
                "gb_learning_rate": 0.10,
                "gb_max_depth": 3,
                "test_days": test_days,
            },
        ),
        (
            "balanced_default",
            {
                "rf_n_estimators": 32,
                "rf_max_depth": 6,
                "gb_n_estimators": 40,
                "gb_learning_rate": 0.08,
                "gb_max_depth": 3,
                "test_days": test_days,
            },
        ),
        (
            "deep_context",
            {
                "rf_n_estimators": 44,
                "rf_max_depth": 8,
                "gb_n_estimators": 52,
                "gb_learning_rate": 0.06,
                "gb_max_depth": 4,
                "test_days": test_days,
            },
        ),
        (
            "smooth_regularized",
            {
                "rf_n_estimators": 38,
                "rf_max_depth": 6,
                "gb_n_estimators": 56,
                "gb_learning_rate": 0.05,
                "gb_max_depth": 2,
                "test_days": test_days,
            },
        ),
    ]

    trials: list[dict[str, Any]] = []
    best_trial: dict[str, Any] | None = None

    for profile_name, p_cfg in profiles:
        _, _, p_rf, p_gb, p_ens, _ = _fit_and_predict_models(X_in_tr, y_in_tr, X_in_val, p_cfg)
        for m_ver, m_label, preds in [
            ("rf-context-v1", "Random Forest Regressor", p_rf),
            ("gb-context-v1", "Gradient Boosting Regressor", p_gb),
            ("ensemble-context-v1", "Hybrid Ensemble (RF + GB)", p_ens),
        ]:
            met = _calc_metrics(y_in_val, preds, safety_pct)
            trial = {
                "profile": profile_name,
                "model_version": m_ver,
                "model_name": m_label,
                "inner_val_wape": met["wape"],
                "inner_val_mae": met["mae"],
                "inner_val_rmse": met["rmse"],
                "config": {**p_cfg, "model_override": m_ver},
            }
            trials.append(trial)
            if best_trial is None or (trial["inner_val_wape"], trial["inner_val_mae"]) < (
                best_trial["inner_val_wape"],
                best_trial["inner_val_mae"],
            ):
                best_trial = trial

    assert best_trial is not None
    winning_cfg = best_trial["config"]
    trials_sorted = sorted(trials, key=lambda t: (t["inner_val_wape"], t["inner_val_mae"]))

    after_bundle = train_and_evaluate(
        restaurant_id=restaurant_id,
        force_retrain=True,
        config=winning_cfg,
        trigger_source=trigger_source,
        notes=(
            f"Auto-Tune ({best_trial['profile']} -> {best_trial['model_version']}) "
            f"dipilih dari {len(trials)} kandidat validasi internal {inner_val_days} hari."
        ),
    )
    after_eval = next(
        e for e in after_bundle["evaluations"] if e["model_version"] == after_bundle["active_model_version"]
    )

    return {
        "status": "tuned",
        "restaurant_id": restaurant_id,
        "engine": after_bundle["engine"],
        "trained_at": after_bundle["trained_at"],
        "train_duration_ms": after_bundle["train_duration_ms"],
        "inner_val_days": inner_val_days,
        "selected_profile": best_trial["profile"],
        "selected_config": winning_cfg,
        "active_model_name": after_bundle["active_model_name"],
        "active_model_version": after_bundle["active_model_version"],
        "before_metrics": before_eval,
        "after_metrics": after_eval,
        "wape_delta": round(after_eval["wape"] - before_eval["wape"], 2),
        "mae_delta": round(after_eval["mae"] - before_eval["mae"], 2),
        "trials": [
            {k: v for k, v in t.items() if k != "config"} for t in trials_sorted[:8]
        ],
        "evaluations": after_bundle["evaluations"],
        "impact_simulation": after_bundle["impact_simulation"],
    }


def _get_ingredient_status_for_menu(conn, menu_id: str) -> tuple[int | None, list[dict]]:
    rows = conn.execute(
        """
        SELECT r.qty_per_portion, i.ingredient_id, i.name, i.unit,
               i.current_stock, i.min_stock, i.expiry_days_left
        FROM recipes r
        JOIN ingredients i ON r.ingredient_id = i.ingredient_id
        WHERE r.menu_id = ?
        """,
        (menu_id,),
    ).fetchall()

    max_producible = None
    alerts = []
    for row in rows:
        qty = float(row["qty_per_portion"])
        stock = float(row["current_stock"])
        possible = int(math.floor(stock / qty)) if qty > 0 else 999
        if max_producible is None or possible < max_producible:
            max_producible = possible
        if row["expiry_days_left"] <= 2:
            alerts.append(
                {
                    "ingredient_id": row["ingredient_id"],
                    "name": row["name"],
                    "expiry_days_left": row["expiry_days_left"],
                    "current_stock": stock,
                    "unit": row["unit"],
                    "alert_type": "expiring_soon",
                    "message": (
                        f"Prioritaskan pemakaian {row['name']} "
                        f"(sisa {row['expiry_days_left']} hari, stok {stock} {row['unit']})"
                    ),
                }
            )
        elif stock <= row["min_stock"]:
            alerts.append(
                {
                    "ingredient_id": row["ingredient_id"],
                    "name": row["name"],
                    "expiry_days_left": row["expiry_days_left"],
                    "current_stock": stock,
                    "unit": row["unit"],
                    "alert_type": "low_stock",
                    "message": (
                        f"Stok {row['name']} mendekati batas minimum "
                        f"({stock}/{row['min_stock']} {row['unit']})"
                    ),
                }
            )
    return max_producible, alerts


def _predict_single_row(
    rf_model: Any,
    gb_model: Any,
    feature_row: list[float],
    active_ver: str,
    dow_avg: float,
    rolling_std_7: float,
) -> tuple[float, float]:
    if HAS_SKLEARN:
        X_df = pd.DataFrame([feature_row], columns=FEATURE_COLS)
        X_np = X_df.to_numpy()
        rf_tree_preds = [float(est.predict(X_np)[0]) for est in rf_model.estimators_]
        rf_pred = sum(rf_tree_preds) / len(rf_tree_preds)
        rf_var = sum((p - rf_pred) ** 2 for p in rf_tree_preds) / len(rf_tree_preds)
        rf_std = math.sqrt(rf_var)
        gb_pred = float(gb_model.predict(X_df)[0])
    else:
        rf_pred, rf_std = rf_model.predict_one_with_std(feature_row)
        gb_pred = float(gb_model.predict([feature_row])[0])

    if active_ver == "ensemble-context-v1":
        pred_val = max(1.0, round(0.5 * rf_pred + 0.5 * gb_pred, 1))
        disagreement = abs(rf_pred - gb_pred) * 0.45
        uncertainty_std = max(1.5, rf_std, disagreement, rolling_std_7 * 0.45)
    elif active_ver == "gb-context-v1":
        pred_val = max(1.0, round(gb_pred, 1))
        uncertainty_std = max(1.5, rf_std, rolling_std_7 * 0.5)
    elif active_ver == "rf-context-v1":
        pred_val = max(1.0, round(rf_pred, 1))
        uncertainty_std = max(1.5, rf_std, rolling_std_7 * 0.5)
    else:
        pred_val = max(1.0, round(dow_avg, 1))
        uncertainty_std = max(1.5, rolling_std_7 * 0.6)

    return pred_val, uncertainty_std


def forecast_and_recommend(
    restaurant_id: str,
    target_date_str: str,
    menu_ids: list[str] | None = None,
    weather: str = "Sunny",
    is_holiday: int = 0,
    has_promo: int = 0,
    local_event: int = 0,
    save_recommendations: bool = True,
) -> dict[str, Any]:
    """Generate per-menu demand forecast + explainable production recommendation."""
    bundle = train_and_evaluate(restaurant_id)
    rows = _load_clean_rows(restaurant_id)

    target_dt = datetime.strptime(target_date_str, "%Y-%m-%d").date()
    dow = target_dt.weekday()
    is_weekend = 1 if dow >= 5 else 0
    is_payday = 1 if 25 <= target_dt.day <= 29 else 0
    weather_code = WEATHER_MAP.get(weather, 0)

    conn = get_connection()
    rest = conn.execute(
        "SELECT * FROM restaurants WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchone()
    safety_pct = float(rest["safety_stock_pct"]) if rest else 0.10

    if menu_ids:
        placeholders = ",".join("?" for _ in menu_ids)
        menu_rows = conn.execute(
            f"SELECT * FROM menus WHERE restaurant_id = ? AND is_active = 1 AND menu_id IN ({placeholders})",
            [restaurant_id, *menu_ids],
        ).fetchall()
    else:
        menu_rows = conn.execute(
            "SELECT * FROM menus WHERE restaurant_id = ? AND is_active = 1 ORDER BY menu_id",
            (restaurant_id,),
        ).fetchall()

    existing_approvals = {
        r["menu_id"]: dict(r)
        for r in conn.execute(
            "SELECT * FROM production_recommendations WHERE restaurant_id = ? AND target_date = ?",
            (restaurant_id, target_date_str),
        ).fetchall()
    }

    by_menu: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_menu[r["menu_id"]].append(r)

    rf_model = bundle["rf_model"]
    gb_model = bundle["gb_model"]
    active_ver = bundle["active_model_version"]
    menu_to_code = bundle["menu_to_code"]

    results = []
    for m in menu_rows:
        mid = m["menu_id"]
        mdf = sorted(by_menu.get(mid, []), key=lambda r: r["date_obj"])
        history_len = len(mdf)
        is_low_data = history_len < 21 or mid not in menu_to_code

        if is_low_data:
            avg_sold = (sum(r["units_sold"] for r in mdf) / history_len) if history_len > 0 else 20.0
            pred_val = round(avg_sold, 1)
            uncertainty_std = max(3.0, pred_val * 0.25)
            lower_b = max(0.0, round(pred_val - 1.5 * uncertainty_std, 1))
            upper_b = round(pred_val + 1.5 * uncertainty_std, 1)
            confidence_label = "Preliminary (Data Terbatas)"
            hist_overprod_rate = 0.12
            dow_avg = avg_sold
            overall_avg = avg_sold
        else:
            sold_vals = [r["units_sold"] for r in mdf]
            lag_1 = sold_vals[-1]
            lag_7 = sold_vals[-7] if history_len >= 7 else lag_1
            lag_14 = sold_vals[-14] if history_len >= 14 else lag_7
            tail_7 = sold_vals[-7:]
            rolling_mean_7 = sum(tail_7) / len(tail_7)
            rolling_std_7 = stdev(tail_7) if len(tail_7) >= 2 else 2.5

            same_dow_vals = [r["units_sold"] for r in mdf if r["date_obj"].weekday() == dow]
            dow_avg = (
                sum(same_dow_vals[-4:]) / min(4, len(same_dow_vals))
                if same_dow_vals
                else rolling_mean_7
            )
            tail_28 = sold_vals[-28:]
            overall_avg = sum(tail_28) / len(tail_28)

            feat_row = [
                float(menu_to_code[mid]),
                float(dow),
                float(is_weekend),
                float(target_dt.day),
                float(target_dt.month),
                float(is_payday),
                float(int(is_holiday)),
                float(weather_code),
                float(int(has_promo)),
                float(int(local_event)),
                float(lag_1),
                float(lag_7),
                float(lag_14),
                float(rolling_mean_7),
                float(rolling_std_7),
                float(dow_avg),
            ]

            pred_val, uncertainty_std = _predict_single_row(
                rf_model, gb_model, feat_row, active_ver, dow_avg, rolling_std_7
            )
            lower_b = max(0.0, round(pred_val - 1.28 * uncertainty_std, 1))
            upper_b = round(pred_val + 1.28 * uncertainty_std, 1)

            cv = uncertainty_std / max(1.0, pred_val)
            if cv <= 0.14:
                confidence_label = "Tinggi"
            elif cv <= 0.24:
                confidence_label = "Sedang"
            else:
                confidence_label = "Perlu Tinjauan"

            day_label = "Weekend" if is_weekend else "Weekday"
            same_type = [r for r in mdf if r.get("day_type") == day_label][-20:]
            total_prod = sum(r["units_produced"] for r in same_type)
            total_unsold = sum(float(r.get("unsold_units") or 0) for r in same_type)
            hist_overprod_rate = (total_unsold / total_prod) if total_prod > 0 else 0.0

        available = int(m["available_portions"])
        predicted_portions = max(0, int(round(pred_val)))
        safety_stock = (
            max(1, int(math.ceil(predicted_portions * safety_pct)))
            if (safety_pct > 0 and predicted_portions > 0)
            else 0
        )
        raw_recommended = max(0, predicted_portions + safety_stock - available)

        max_by_ingredients, ing_alerts = _get_ingredient_status_for_menu(conn, mid)
        capacity_cap = int(m["max_daily_capacity"])
        capped_reason = None
        recommended = raw_recommended
        if recommended > capacity_cap:
            recommended = capacity_cap
            capped_reason = f"Dibatasi kapasitas dapur ({capacity_cap} porsi/hari)"
        if max_by_ingredients is not None and recommended > max_by_ingredients:
            recommended = max_by_ingredients
            capped_reason = f"Dibatasi stok bahan baku saat ini (maks {max_by_ingredients} porsi)"

        if hist_overprod_rate >= 0.16 or (dow_avg < overall_avg * 0.85):
            risk_level = "high"
        elif hist_overprod_rate >= 0.10 or uncertainty_std / max(1.0, pred_val) > 0.20:
            risk_level = "medium"
        else:
            risk_level = "low"

        factors = []
        pct_vs_avg = ((dow_avg - overall_avg) / max(1.0, overall_avg)) * 100
        if abs(pct_vs_avg) >= 8:
            direction = "lebih tinggi" if pct_vs_avg > 0 else "lebih rendah"
            factors.append(
                f"Pola hari {DOW_NAMES_ID[dow]} rata-rata {abs(pct_vs_avg):.0f}% {direction} "
                f"dari rata-rata harian ({dow_avg:.0f} vs {overall_avg:.0f} porsi)"
            )
        else:
            factors.append(
                f"Permintaan stabil pada hari {DOW_NAMES_ID[dow]} (rata-rata ~{dow_avg:.0f} porsi)"
            )

        if weather in ("Rain", "Storm"):
            factors.append(f"Faktor cuaca {weather} diperhitungkan oleh model kontekstual")
        if has_promo:
            factors.append("Promo aktif berpotensi meningkatkan permintaan")
        if is_holiday:
            factors.append("Hari libur nasional memengaruhi pola kunjungan pelanggan")
        if local_event:
            factors.append("Terdapat acara lokal di sekitar restoran")
        if available > 0 or safety_stock > 0:
            factors.append(
                f"Safety stock +{safety_stock} porsi ({int(round(safety_pct * 100))}%) − stok awal {available} porsi"
            )
        if capped_reason:
            factors.append(capped_reason)
        if is_low_data:
            factors.append("Peringatan: Data historis terbatas (<21 hari), hasil bersifat estimasi awal")

        explanation_text = "; ".join(factors)

        existing = existing_approvals.get(mid)
        status = existing["status"] if existing else "pending"
        approved_prod = existing["approved_production"] if existing else None
        manager_note = existing["manager_note"] if existing else ""

        if save_recommendations:
            if not existing or existing["status"] == "pending":
                conn.execute(
                    """
                    INSERT OR REPLACE INTO production_recommendations
                    (restaurant_id, target_date, menu_id, predicted_demand, lower_bound, upper_bound,
                     safety_stock, available_portions, recommended_production, approved_production,
                     status, manager_note, model_version, overproduction_risk, explanation, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 'pending', '', ?, ?, ?, CURRENT_TIMESTAMP)
                    """,
                    (
                        restaurant_id,
                        target_date_str,
                        mid,
                        pred_val,
                        lower_b,
                        upper_b,
                        safety_stock,
                        available,
                        recommended,
                        active_ver,
                        risk_level,
                        explanation_text,
                    ),
                )

        delta_vs_typical = round(pred_val - overall_avg, 1)
        delta_pct = round(((pred_val - overall_avg) / max(1.0, overall_avg)) * 100, 1)

        results.append(
            {
                "menu_id": mid,
                "menu_name": m["name"],
                "category": m["category"],
                "predicted_demand": round(pred_val, 1),
                "predicted_portions": predicted_portions,
                "baseline_typical_demand": round(overall_avg, 1),
                "delta_vs_typical": delta_vs_typical,
                "delta_pct": delta_pct,
                "lower_bound": int(round(lower_b)),
                "upper_bound": int(round(upper_b)),
                "unit": "portion",
                "safety_stock": safety_stock,
                "safety_stock_pct": round(safety_pct * 100, 1),
                "available_portions": available,
                "recommended_additional_production": recommended,
                "capped_reason": capped_reason,
                "total_planned_portions": recommended + available,
                "approved_production": approved_prod,
                "status": status,
                "manager_note": manager_note,
                "confidence": confidence_label,
                "overproduction_risk": risk_level,
                "historical_overproduction_pct": round(hist_overprod_rate * 100, 1),
                "max_by_ingredients": max_by_ingredients,
                "ingredient_alerts": ing_alerts,
                "factors": factors,
                "explanation": explanation_text,
                "model_version": active_ver,
                "is_preliminary": is_low_data,
                "requires_manager_review": True,
                "unit_cost": m["unit_cost"],
                "selling_price": m["selling_price"],
                "portion_weight_kg": m["portion_weight_kg"],
            }
        )

    if save_recommendations:
        conn.commit()
    conn.close()

    return {
        "restaurant_id": restaurant_id,
        "target_date": target_date_str,
        "day_name": DOW_NAMES_ID[dow],
        "day_type": "Weekend" if is_weekend else "Weekday",
        "context": {
            "weather": weather,
            "is_holiday": bool(is_holiday),
            "has_promo": bool(has_promo),
            "local_event": bool(local_event),
        },
        "engine": bundle["engine"],
        "model_version": active_ver,
        "model_name": bundle["active_model_name"],
        "trained_at": bundle["trained_at"],
        "is_simulated_data": True,
        "forecasts": results,
    }


def forecast_7day_outlook(
    restaurant_id: str,
    start_date_str: str,
    weather: str = "Sunny",
    is_holiday: int = 0,
    has_promo: int = 0,
    local_event: int = 0,
) -> list[dict[str, Any]]:
    """Compute 7-day rolling daily demand totals without overwriting pending recommendations."""
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    outlook = []
    for offset in range(7):
        cur_dt = start_dt + timedelta(days=offset)
        fc = forecast_and_recommend(
            restaurant_id=restaurant_id,
            target_date_str=cur_dt.isoformat(),
            weather=weather,
            is_holiday=is_holiday if offset == 0 else 0,
            has_promo=has_promo if offset == 0 else 0,
            local_event=local_event if offset == 0 else 0,
            save_recommendations=False,
        )
        items = fc["forecasts"]
        total_pred = sum(f["predicted_portions"] for f in items)
        total_prep = sum(f["recommended_additional_production"] for f in items)
        est_rev = sum(f["predicted_portions"] * int(f["selling_price"]) for f in items)
        high_risk = sum(1 for f in items if f["overproduction_risk"] == "high")
        outlook.append(
            {
                "date": cur_dt.isoformat(),
                "day_name": fc["day_name"],
                "day_short": fc["day_name"][:3],
                "day_type": fc["day_type"],
                "predicted_portions": total_pred,
                "recommended_prep": total_prep,
                "est_revenue": est_rev,
                "high_risk_count": high_risk,
            }
        )
    return outlook


def get_ingredient_requirements(restaurant_id: str, target_date_str: str) -> dict[str, Any]:
    """Aggregate total ingredient quantities needed for the day's production plan with FEFO alerts."""
    conn = get_connection()
    existing_recs = conn.execute(
        "SELECT * FROM production_recommendations WHERE restaurant_id = ? AND target_date = ?",
        (restaurant_id, target_date_str),
    ).fetchall()
    conn.close()

    if not existing_recs:
        forecast_and_recommend(restaurant_id, target_date_str, save_recommendations=True)

    conn = get_connection()
    plan_rows = conn.execute(
        """
        SELECT m.menu_id, m.name AS menu_name,
               COALESCE(pr.approved_production, pr.recommended_production, 0) AS planned_portions,
               pr.status
        FROM menus m
        LEFT JOIN production_recommendations pr
          ON m.menu_id = pr.menu_id AND pr.restaurant_id = m.restaurant_id AND pr.target_date = ?
        WHERE m.restaurant_id = ? AND m.is_active = 1
        ORDER BY m.menu_id
        """,
        (target_date_str, restaurant_id),
    ).fetchall()

    ing_rows = conn.execute(
        "SELECT * FROM ingredients WHERE restaurant_id = ? ORDER BY expiry_days_left ASC, name ASC",
        (restaurant_id,),
    ).fetchall()

    recipe_rows = conn.execute(
        """
        SELECT r.menu_id, r.ingredient_id, r.qty_per_portion
        FROM recipes r
        JOIN menus m ON r.menu_id = m.menu_id
        WHERE m.restaurant_id = ? AND m.is_active = 1
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    plan_by_menu = {r["menu_id"]: dict(r) for r in plan_rows}
    needed_map: dict[str, float] = defaultdict(float)
    menu_breakdown: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for rec in recipe_rows:
        mid = rec["menu_id"]
        p_info = plan_by_menu.get(mid)
        if not p_info:
            continue
        portions = int(p_info["planned_portions"] or 0)
        qty_needed = round(portions * float(rec["qty_per_portion"]), 2)
        needed_map[rec["ingredient_id"]] += qty_needed
        if portions > 0:
            menu_breakdown[rec["ingredient_id"]].append(
                {
                    "menu_name": p_info["menu_name"],
                    "portions": portions,
                    "qty_needed": qty_needed,
                }
            )

    items = []
    shortage_count = 0
    expiring_count = 0

    for ing in ing_rows:
        iid = ing["ingredient_id"]
        req_qty = round(needed_map.get(iid, 0.0), 2)
        cur_stock = float(ing["current_stock"])
        min_stock = float(ing["min_stock"])
        exp_days = int(ing["expiry_days_left"])
        remaining = round(cur_stock - req_qty, 2)
        shortage = round(max(0.0, req_qty - cur_stock), 2)

        if exp_days <= 2:
            status = "expiring_soon"
            expiring_count += 1
            priority_note = (
                f"FEFO Prioritas Tinggi: Habiskan stok lama (kadaluwarsa {exp_days} hari lagi)."
            )
        elif shortage > 0:
            status = "shortage"
            shortage_count += 1
            priority_note = f"Perlu belanja tambahan minimal {shortage} {ing['unit']} sebelum prep."
        elif remaining <= min_stock:
            status = "low_stock"
            priority_note = (
                f"Sisa stok setelah masak ({remaining} {ing['unit']}) mendekati batas aman ({min_stock})."
            )
        else:
            status = "healthy"
            priority_note = "Stok aman mencukupi rencana produksi."

        items.append(
            {
                "ingredient_id": iid,
                "name": ing["name"],
                "unit": ing["unit"],
                "current_stock": cur_stock,
                "min_stock": min_stock,
                "expiry_days_left": exp_days,
                "required_qty": req_qty,
                "remaining_after_prep": remaining,
                "shortage_qty": shortage,
                "status": status,
                "priority_note": priority_note,
                "used_by": menu_breakdown.get(iid, []),
            }
        )

    return {
        "restaurant_id": restaurant_id,
        "target_date": target_date_str,
        "shortage_count": shortage_count,
        "expiring_count": expiring_count,
        "ingredients": items,
    }
