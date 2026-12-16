"""
WasteLess FastAPI Backend — REST API + Static Web Dashboard.
Supports AI Demand Forecasting, Prescriptive Production Optimization,
Sales/Waste Tracking, and Hyperparameter Auto-Tuning.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import csv
from datetime import date, datetime, timedelta
import io
import math
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.database import get_connection, init_db
from app.ml_engine import (
    clear_model_cache,
    forecast_7day_outlook,
    forecast_and_recommend,
    get_engine_name,
    get_ingredient_requirements,
    train_and_evaluate,
    tune_hyperparameters,
)
from app.schemas import (
    ApproveRecommendationRequest,
    BulkApproveRequest,
    CreateMenuRequest,
    ForecastRequest,
    ProductionRecommendationRequest,
    RestaurantSettingsRequest,
    SalesRecordRequest,
    TrainConfigRequest,
    WasteRecordRequest,
)
from app.seed_data import generate_simulated_data

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    generate_simulated_data(num_days=180, force=False)
    for rid in ("REST001", "REST002"):
        try:
            train_and_evaluate(rid, trigger_source="startup")
        except Exception as exc:
            print(f"[WasteLess] Startup model warm-up warning for {rid}: {exc}")
    yield


app = FastAPI(
    title="WasteLess API",
    description="AI-Based Restaurant Food Waste Prediction & Production Optimization",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def no_cache_static_assets(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def _get_latest_data_timestamp(conn, restaurant_id: str) -> str:
    row = conn.execute(
        "SELECT MAX(created_at) AS ts, MAX(date) AS max_date FROM sales_records WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()
    if row and row["ts"]:
        return f"{row['ts']} (Data s.d. {row['max_date']})"
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "WasteLess AI Backend",
        "version": "2.0.0",
        "engine": get_engine_name(),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/restaurants")
def list_restaurants():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM restaurants ORDER BY restaurant_id").fetchall()
    conn.close()
    return {"restaurants": [dict(r) for r in rows]}


@app.patch("/api/restaurants/{restaurant_id}/settings")
def update_restaurant_settings(restaurant_id: str, payload: RestaurantSettingsRequest):
    conn = get_connection()
    rest = conn.execute(
        "SELECT * FROM restaurants WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchone()
    if not rest:
        conn.close()
        raise HTTPException(status_code=404, detail="Restoran tidak ditemukan.")

    kitchen_cap = payload.kitchen_capacity if payload.kitchen_capacity is not None else rest["kitchen_capacity"]
    conn.execute(
        """
        UPDATE restaurants
        SET safety_stock_pct = ?, stockout_risk_preference = ?, kitchen_capacity = ?
        WHERE restaurant_id = ?
        """,
        (payload.safety_stock_pct, payload.stockout_risk_preference, kitchen_cap, restaurant_id),
    )
    conn.commit()
    updated = dict(
        conn.execute("SELECT * FROM restaurants WHERE restaurant_id = ?", (restaurant_id,)).fetchone()
    )
    conn.close()

    clear_model_cache(restaurant_id)
    return {"status": "updated", "restaurant": updated}


@app.get("/api/menus")
def list_menus(restaurant_id: str = Query(default="REST001")):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM menus WHERE restaurant_id = ? AND is_active = 1 ORDER BY menu_id",
        (restaurant_id,),
    ).fetchall()
    conn.close()
    return {"restaurant_id": restaurant_id, "menus": [dict(r) for r in rows]}


@app.post("/api/menus")
def create_menu(payload: CreateMenuRequest):
    conn = get_connection()
    rest = conn.execute(
        "SELECT restaurant_id FROM restaurants WHERE restaurant_id = ?", (payload.restaurant_id,)
    ).fetchone()
    if not rest:
        conn.close()
        raise HTTPException(status_code=404, detail="Restoran tidak ditemukan.")

    existing_ids = [
        r["menu_id"] for r in conn.execute("SELECT menu_id FROM menus ORDER BY menu_id").fetchall()
    ]
    max_num = 200
    for mid in existing_ids:
        digits = "".join(ch for ch in mid if ch.isdigit())
        if digits:
            max_num = max(max_num, int(digits))
    new_menu_id = f"MENU{max_num + 1:03d}"

    conn.execute(
        """
        INSERT INTO menus
        (menu_id, restaurant_id, name, category, selling_price, unit_cost,
         portion_weight_kg, prep_time_min, shelf_life_days, max_daily_capacity, available_portions, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, 15, 1, ?, ?, 1)
        """,
        (
            new_menu_id,
            payload.restaurant_id,
            payload.name.strip(),
            payload.category.strip(),
            payload.selling_price,
            payload.unit_cost,
            payload.portion_weight_kg,
            payload.max_daily_capacity,
            payload.available_portions,
        ),
    )
    conn.commit()
    created = dict(conn.execute("SELECT * FROM menus WHERE menu_id = ?", (new_menu_id,)).fetchone())
    conn.close()

    clear_model_cache(payload.restaurant_id)
    return {
        "status": "created",
        "menu": created,
        "note": "Menu baru memiliki data historis <21 hari sehingga otomatis ditandai 'Preliminary (Data Terbatas)' oleh AI.",
    }


@app.get("/api/inventory")
def list_inventory(restaurant_id: str = Query(default="REST001")):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM ingredients
        WHERE restaurant_id = ?
        ORDER BY expiry_days_left ASC, current_stock ASC
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()
    items = []
    for r in rows:
        d = dict(r)
        if d["expiry_days_left"] <= 2:
            d["status"] = "expiring_soon"
        elif d["current_stock"] <= d["min_stock"]:
            d["status"] = "low_stock"
        else:
            d["status"] = "healthy"
        items.append(d)
    return {"restaurant_id": restaurant_id, "ingredients": items}


@app.post("/api/forecast")
def create_forecast(payload: ForecastRequest):
    try:
        result = forecast_and_recommend(
            restaurant_id=payload.restaurant_id,
            target_date_str=payload.target_date,
            menu_ids=payload.menu_ids,
            weather=payload.weather,
            is_holiday=int(payload.is_holiday),
            has_promo=int(payload.has_promo),
            local_event=int(payload.local_event),
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/forecast/weekly")
def get_weekly_forecast_outlook(
    restaurant_id: str = Query(default="REST001"),
    start_date: str | None = Query(default=None),
    weather: str = Query(default="Sunny"),
    is_holiday: bool = Query(default=False),
    has_promo: bool = Query(default=False),
    local_event: bool = Query(default=False),
):
    if not start_date:
        start_date = date.today().isoformat()
    try:
        days = forecast_7day_outlook(
            restaurant_id=restaurant_id,
            start_date_str=start_date,
            weather=weather,
            is_holiday=int(is_holiday),
            has_promo=int(has_promo),
            local_event=int(local_event),
        )
        return {"restaurant_id": restaurant_id, "start_date": start_date, "days": days}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/recommendations/production")
def compute_production_recommendation(payload: ProductionRecommendationRequest):
    """Direct single-menu prescriptive production endpoint."""
    conn = get_connection()
    rest = conn.execute(
        "SELECT * FROM restaurants WHERE restaurant_id = ?", (payload.restaurant_id,)
    ).fetchone()
    menu = conn.execute(
        "SELECT * FROM menus WHERE restaurant_id = ? AND menu_id = ?",
        (payload.restaurant_id, payload.menu_id),
    ).fetchone()
    conn.close()

    if not rest or not menu:
        raise HTTPException(status_code=404, detail="Restoran atau menu tidak ditemukan.")

    safety_pct = float(rest["safety_stock_pct"])
    predicted_portions = max(0, int(round(payload.predicted_demand)))
    safety_stock = (
        payload.safety_stock_override
        if payload.safety_stock_override is not None
        else (
            max(1, int(math.ceil(predicted_portions * safety_pct)))
            if (safety_pct > 0 and predicted_portions > 0)
            else 0
        )
    )
    raw_rec = max(0, predicted_portions + safety_stock - payload.available_portions)
    capped_rec = min(raw_rec, int(menu["max_daily_capacity"]))

    reason = (
        f"Forecast demand ({predicted_portions}) + safety stock ({safety_stock}) "
        f"- available portions ({payload.available_portions})"
    )
    if capped_rec < raw_rec:
        reason += f", dibatasi kapasitas dapur ({menu['max_daily_capacity']} porsi)"

    return {
        "restaurant_id": payload.restaurant_id,
        "target_date": payload.target_date,
        "menu_id": payload.menu_id,
        "menu_name": menu["name"],
        "predicted_demand": payload.predicted_demand,
        "predicted_portions": predicted_portions,
        "safety_stock": safety_stock,
        "available_portions": payload.available_portions,
        "recommended_additional_production": capped_rec,
        "reason": reason,
        "requires_manager_review": True,
    }


@app.get("/api/recommendations/daily")
def get_daily_recommendations(
    restaurant_id: str = Query(default="REST001"),
    target_date: str | None = Query(default=None),
    weather: str = Query(default="Sunny"),
    is_holiday: bool = Query(default=False),
    has_promo: bool = Query(default=False),
    local_event: bool = Query(default=False),
):
    if not target_date:
        target_date = date.today().isoformat()
    return forecast_and_recommend(
        restaurant_id=restaurant_id,
        target_date_str=target_date,
        weather=weather,
        is_holiday=int(is_holiday),
        has_promo=int(has_promo),
        local_event=int(local_event),
    )


@app.get("/api/recommendations/ingredients")
def get_daily_ingredient_plan(
    restaurant_id: str = Query(default="REST001"),
    target_date: str | None = Query(default=None),
):
    if not target_date:
        target_date = date.today().isoformat()
    return get_ingredient_requirements(restaurant_id, target_date)


@app.post("/api/recommendations/approve")
def approve_recommendation(payload: ApproveRecommendationRequest):
    """Manager review & approval workflow (human-in-the-loop)."""
    conn = get_connection()
    existing = conn.execute(
        """
        SELECT id, recommended_production FROM production_recommendations
        WHERE restaurant_id = ? AND target_date = ? AND menu_id = ?
        """,
        (payload.restaurant_id, payload.target_date, payload.menu_id),
    ).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="Rekomendasi untuk tanggal & menu ini belum dibuat. Jalankan prediksi terlebih dahulu.",
        )

    final_status = (
        "adjusted"
        if payload.approved_production != existing["recommended_production"]
        else "approved"
    )
    if payload.status in ("approved", "adjusted"):
        final_status = (
            payload.status
            if payload.approved_production == existing["recommended_production"]
            else "adjusted"
        )

    conn.execute(
        """
        UPDATE production_recommendations
        SET approved_production = ?, status = ?, manager_note = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (payload.approved_production, final_status, payload.manager_note, existing["id"]),
    )
    conn.commit()
    conn.close()

    return {
        "status": final_status,
        "menu_id": payload.menu_id,
        "target_date": payload.target_date,
        "approved_production": payload.approved_production,
        "manager_note": payload.manager_note,
    }


@app.post("/api/recommendations/approve-all")
def bulk_approve_recommendations(payload: BulkApproveRequest):
    """Approve all pending recommendations for a date in one click."""
    forecast_and_recommend(payload.restaurant_id, payload.target_date, save_recommendations=True)
    conn = get_connection()
    pending = conn.execute(
        """
        SELECT id, menu_id, recommended_production
        FROM production_recommendations
        WHERE restaurant_id = ? AND target_date = ? AND status = 'pending'
        """,
        (payload.restaurant_id, payload.target_date),
    ).fetchall()

    for r in pending:
        conn.execute(
            """
            UPDATE production_recommendations
            SET approved_production = ?, status = 'approved', manager_note = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (r["recommended_production"], payload.manager_note, r["id"]),
        )
    conn.commit()
    total_rows = conn.execute(
        "SELECT COUNT(*) FROM production_recommendations WHERE restaurant_id = ? AND target_date = ?",
        (payload.restaurant_id, payload.target_date),
    ).fetchone()[0]
    conn.close()

    return {
        "status": "approved_all",
        "restaurant_id": payload.restaurant_id,
        "target_date": payload.target_date,
        "approved_now": len(pending),
        "total_menus": int(total_rows),
    }


@app.post("/api/sales")
def record_sales(payload: SalesRecordRequest):
    """Record actual daily sales and production outcomes."""
    conn = get_connection()
    menu = conn.execute(
        "SELECT * FROM menus WHERE restaurant_id = ? AND menu_id = ?",
        (payload.restaurant_id, payload.menu_id),
    ).fetchone()
    if not menu:
        conn.close()
        raise HTTPException(status_code=404, detail="Menu tidak ditemukan.")

    dt = datetime.strptime(payload.date, "%Y-%m-%d").date()
    dow = dt.weekday()
    day_type = "Weekend" if dow >= 5 else "Weekday"
    unsold = max(0, payload.units_produced - payload.units_sold)
    stockout_flag = 1 if payload.units_sold >= payload.units_produced and payload.units_produced > 0 else 0
    revenue = payload.units_sold * int(menu["selling_price"])
    waste_kg = round(unsold * float(menu["portion_weight_kg"]), 2)
    waste_cost = unsold * int(menu["unit_cost"])

    conn.execute(
        """
        INSERT INTO sales_records
        (restaurant_id, date, menu_id, day_type, day_of_week, is_holiday, weather,
         has_promo, local_event, units_sold, units_produced, unsold_units,
         stockout_flag, revenue, waste_kg, waste_cost, is_simulated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        ON CONFLICT(restaurant_id, date, menu_id) DO UPDATE SET
            units_sold = excluded.units_sold,
            units_produced = excluded.units_produced,
            unsold_units = excluded.unsold_units,
            stockout_flag = excluded.stockout_flag,
            revenue = excluded.revenue,
            waste_kg = excluded.waste_kg,
            waste_cost = excluded.waste_cost,
            weather = excluded.weather,
            is_holiday = excluded.is_holiday,
            has_promo = excluded.has_promo,
            local_event = excluded.local_event,
            is_simulated = 0,
            created_at = CURRENT_TIMESTAMP
        """,
        (
            payload.restaurant_id,
            payload.date,
            payload.menu_id,
            day_type,
            dow,
            int(payload.is_holiday),
            payload.weather,
            int(payload.has_promo),
            int(payload.local_event),
            payload.units_sold,
            payload.units_produced,
            unsold,
            stockout_flag,
            revenue,
            waste_kg,
            waste_cost,
        ),
    )

    if unsold > 0:
        conn.execute(
            """
            INSERT INTO food_waste_records
            (restaurant_id, date, menu_id, quantity, unit, portions_wasted,
             waste_stage, reason, estimated_cost, disposal_method, staff_notes, is_simulated)
            VALUES (?, ?, ?, ?, 'kg', ?, 'unsold_food', 'not_sold', ?, 'compost',
                    'Otomatis tercatat dari input penjualan aktual', 0)
            """,
            (
                payload.restaurant_id,
                payload.date,
                payload.menu_id,
                waste_kg,
                unsold,
                waste_cost,
            ),
        )

    conn.commit()
    conn.close()

    return {
        "status": "recorded",
        "restaurant_id": payload.restaurant_id,
        "date": payload.date,
        "menu_id": payload.menu_id,
        "units_sold": payload.units_sold,
        "units_produced": payload.units_produced,
        "unsold_units": unsold,
        "revenue": revenue,
        "waste_kg": waste_kg,
        "waste_cost": waste_cost,
    }


@app.get("/api/sales")
def get_sales_history(
    restaurant_id: str = Query(default="REST001"),
    menu_id: str | None = Query(default=None),
    days: int = Query(default=30, ge=7, le=180),
):
    conn = get_connection()
    max_date_row = conn.execute(
        "SELECT MAX(date) AS max_d FROM sales_records WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()
    if not max_date_row or not max_date_row["max_d"]:
        conn.close()
        return {"restaurant_id": restaurant_id, "series": [], "records": []}

    end_dt = datetime.strptime(max_date_row["max_d"], "%Y-%m-%d").date()
    start_dt = end_dt - timedelta(days=days - 1)

    params: list[Any] = [restaurant_id, start_dt.isoformat()]
    menu_filter = ""
    if menu_id and menu_id != "ALL":
        menu_filter = "AND s.menu_id = ?"
        params.append(menu_id)

    daily_rows = conn.execute(
        f"""
        SELECT s.date,
               SUM(s.units_sold) AS units_sold,
               SUM(s.units_produced) AS units_produced,
               SUM(s.unsold_units) AS unsold_units,
               SUM(s.revenue) AS revenue,
               ROUND(SUM(s.waste_kg), 2) AS waste_kg,
               SUM(s.waste_cost) AS waste_cost
        FROM sales_records s
        WHERE s.restaurant_id = ? AND s.date >= ? {menu_filter}
        GROUP BY s.date
        ORDER BY s.date ASC
        """,
        params,
    ).fetchall()
    conn.close()

    return {
        "restaurant_id": restaurant_id,
        "menu_id": menu_id or "ALL",
        "days": days,
        "series": [dict(r) for r in daily_rows],
    }


@app.post("/api/waste")
def record_food_waste(payload: WasteRecordRequest):
    """Record food waste event separated by stage (unsold_food, spoilage, prep_waste)."""
    conn = get_connection()
    menu = conn.execute(
        "SELECT * FROM menus WHERE restaurant_id = ? AND menu_id = ?",
        (payload.restaurant_id, payload.menu_id),
    ).fetchone()
    if not menu:
        conn.close()
        raise HTTPException(status_code=404, detail="Menu tidak ditemukan.")

    portion_kg = float(menu["portion_weight_kg"])
    unit_cost = int(menu["unit_cost"])

    if payload.unit == "gram":
        qty_kg = round(payload.quantity / 1000.0, 3)
        portions_wasted = int(round(qty_kg / portion_kg))
    elif payload.unit == "portion":
        portions_wasted = int(round(payload.quantity))
        qty_kg = round(payload.quantity * portion_kg, 2)
    else:
        qty_kg = round(payload.quantity, 2)
        portions_wasted = int(round(qty_kg / portion_kg))

    estimated_cost = int(round((qty_kg / portion_kg) * unit_cost))

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO food_waste_records
        (restaurant_id, date, menu_id, quantity, unit, portions_wasted,
         waste_stage, reason, estimated_cost, disposal_method, staff_notes, is_simulated)
        VALUES (?, ?, ?, ?, 'kg', ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            payload.restaurant_id,
            payload.date,
            payload.menu_id,
            qty_kg,
            portions_wasted,
            payload.waste_stage,
            payload.reason,
            estimated_cost,
            payload.disposal_method,
            payload.staff_notes,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()

    return {
        "id": new_id,
        "status": "recorded",
        "quantity_kg": qty_kg,
        "portions_wasted": portions_wasted,
        "estimated_cost": estimated_cost,
        "waste_stage": payload.waste_stage,
    }


@app.get("/api/waste")
def get_waste_monitoring(
    restaurant_id: str = Query(default="REST001"),
    days: int = Query(default=30, ge=7, le=180),
):
    conn = get_connection()
    max_date_row = conn.execute(
        "SELECT MAX(date) AS max_d FROM food_waste_records WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()
    if not max_date_row or not max_date_row["max_d"]:
        conn.close()
        return {
            "restaurant_id": restaurant_id,
            "summary": {"total_kg": 0, "total_cost": 0, "total_portions": 0, "co2e_kg": 0},
            "by_stage": [],
            "by_menu": [],
            "trend": [],
            "recent_logs": [],
        }

    end_dt = datetime.strptime(max_date_row["max_d"], "%Y-%m-%d").date()
    start_dt = end_dt - timedelta(days=days - 1)

    summary_row = conn.execute(
        """
        SELECT ROUND(COALESCE(SUM(quantity), 0), 2) AS total_kg,
               COALESCE(SUM(estimated_cost), 0) AS total_cost,
               COALESCE(SUM(portions_wasted), 0) AS total_portions,
               COUNT(*) AS record_count
        FROM food_waste_records
        WHERE restaurant_id = ? AND date >= ?
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchone()

    by_stage = conn.execute(
        """
        SELECT waste_stage,
               ROUND(SUM(quantity), 2) AS total_kg,
               SUM(estimated_cost) AS total_cost,
               COUNT(*) AS incidents
        FROM food_waste_records
        WHERE restaurant_id = ? AND date >= ?
        GROUP BY waste_stage
        ORDER BY total_kg DESC
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchall()

    by_menu = conn.execute(
        """
        SELECT w.menu_id, m.name AS menu_name, m.category,
               ROUND(SUM(w.quantity), 2) AS total_kg,
               SUM(w.portions_wasted) AS total_portions,
               SUM(w.estimated_cost) AS total_cost
        FROM food_waste_records w
        JOIN menus m ON w.menu_id = m.menu_id
        WHERE w.restaurant_id = ? AND w.date >= ?
        GROUP BY w.menu_id, m.name, m.category
        ORDER BY total_kg DESC
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchall()

    trend = conn.execute(
        """
        SELECT date,
               ROUND(SUM(quantity), 2) AS waste_kg,
               SUM(estimated_cost) AS waste_cost,
               ROUND(SUM(CASE WHEN waste_stage = 'unsold_food' THEN quantity ELSE 0 END), 2) AS unsold_kg,
               ROUND(SUM(CASE WHEN waste_stage = 'spoilage' THEN quantity ELSE 0 END), 2) AS spoilage_kg,
               ROUND(SUM(CASE WHEN waste_stage = 'prep_waste' THEN quantity ELSE 0 END), 2) AS prep_kg
        FROM food_waste_records
        WHERE restaurant_id = ? AND date >= ?
        GROUP BY date
        ORDER BY date ASC
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchall()

    recent_logs = conn.execute(
        """
        SELECT w.*, m.name AS menu_name
        FROM food_waste_records w
        JOIN menus m ON w.menu_id = m.menu_id
        WHERE w.restaurant_id = ?
        ORDER BY w.date DESC, w.id DESC
        LIMIT 25
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    total_kg = float(summary_row["total_kg"])
    return {
        "restaurant_id": restaurant_id,
        "days": days,
        "summary": {
            "total_kg": total_kg,
            "total_cost": int(summary_row["total_cost"]),
            "total_portions": int(summary_row["total_portions"]),
            "record_count": int(summary_row["record_count"]),
            "co2e_kg": round(total_kg * 2.5, 2),
        },
        "by_stage": [dict(r) for r in by_stage],
        "by_menu": [dict(r) for r in by_menu],
        "trend": [dict(r) for r in trend],
        "recent_logs": [dict(r) for r in recent_logs],
    }


@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    restaurant_id: str = Query(default="REST001"),
    target_date: str | None = Query(default=None),
    days: int = Query(default=30, ge=7, le=180),
):
    """Overview Dashboard endpoint."""
    if not target_date:
        target_date = date.today().isoformat()

    conn = get_connection()
    rest = conn.execute(
        "SELECT * FROM restaurants WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchone()
    if not rest:
        conn.close()
        raise HTTPException(status_code=404, detail="Restoran tidak ditemukan.")

    max_date_row = conn.execute(
        "SELECT MAX(date) AS max_d FROM sales_records WHERE restaurant_id = ?",
        (restaurant_id,),
    ).fetchone()
    if not max_date_row or not max_date_row["max_d"]:
        conn.close()
        return {"restaurant": dict(rest), "has_data": False}

    end_dt = datetime.strptime(max_date_row["max_d"], "%Y-%m-%d").date()
    start_dt = end_dt - timedelta(days=days - 1)
    prev_start_dt = start_dt - timedelta(days=days)

    cur_kpis = conn.execute(
        """
        SELECT COALESCE(SUM(revenue), 0) AS total_revenue,
               COALESCE(SUM(units_sold), 0) AS total_sold,
               COALESCE(SUM(units_produced), 0) AS total_produced,
               COALESCE(SUM(unsold_units), 0) AS total_unsold,
               ROUND(COALESCE(SUM(waste_kg), 0), 2) AS total_waste_kg,
               COALESCE(SUM(waste_cost), 0) AS total_waste_cost,
               ROUND(AVG(stockout_flag) * 100, 1) AS stockout_pct
        FROM sales_records
        WHERE restaurant_id = ? AND date >= ?
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchone()

    prev_kpis = conn.execute(
        """
        SELECT COALESCE(SUM(revenue), 0) AS total_revenue,
               ROUND(COALESCE(SUM(waste_kg), 0), 2) AS total_waste_kg
        FROM sales_records
        WHERE restaurant_id = ? AND date >= ? AND date < ?
        """,
        (restaurant_id, prev_start_dt.isoformat(), start_dt.isoformat()),
    ).fetchone()

    daily_series = conn.execute(
        """
        SELECT date,
               SUM(units_sold) AS units_sold,
               SUM(units_produced) AS units_produced,
               SUM(unsold_units) AS unsold_units,
               ROUND(SUM(waste_kg), 2) AS waste_kg,
               SUM(revenue) AS revenue
        FROM sales_records
        WHERE restaurant_id = ? AND date >= ?
        GROUP BY date
        ORDER BY date ASC
        """,
        (restaurant_id, start_dt.isoformat()),
    ).fetchall()

    ing_alerts = conn.execute(
        """
        SELECT * FROM ingredients
        WHERE restaurant_id = ? AND (expiry_days_left <= 2 OR current_stock <= min_stock)
        ORDER BY expiry_days_left ASC
        """,
        (restaurant_id,),
    ).fetchall()

    run_count_row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM training_runs WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchone()
    freshness = _get_latest_data_timestamp(conn, restaurant_id)
    conn.close()

    next_forecast = forecast_and_recommend(restaurant_id, target_date)
    total_next_demand = sum(f["predicted_portions"] for f in next_forecast["forecasts"])
    total_next_recommended = sum(f["recommended_additional_production"] for f in next_forecast["forecasts"])
    approved_count = sum(1 for f in next_forecast["forecasts"] if f["status"] != "pending")

    top_risk_menus = sorted(
        next_forecast["forecasts"],
        key=lambda f: (
            {"high": 3, "medium": 2, "low": 1}.get(f["overproduction_risk"], 0),
            f["historical_overproduction_pct"],
        ),
        reverse=True,
    )[:4]

    bundle = train_and_evaluate(restaurant_id)

    total_prod = int(cur_kpis["total_produced"])
    total_unsold = int(cur_kpis["total_unsold"])
    overprod_rate = round((total_unsold / total_prod) * 100, 1) if total_prod > 0 else 0.0

    prev_waste = float(prev_kpis["total_waste_kg"])
    cur_waste = float(cur_kpis["total_waste_kg"])
    waste_delta_pct = round(((cur_waste - prev_waste) / prev_waste) * 100, 1) if prev_waste > 0 else 0.0

    return {
        "has_data": True,
        "restaurant": dict(rest),
        "is_simulated_data": True,
        "data_freshness": freshness,
        "period_days": days,
        "target_date": target_date,
        "engine": bundle["engine"],
        "training_runs_count": int(run_count_row["cnt"]) if run_count_row else 0,
        "kpis": {
            "total_revenue": int(cur_kpis["total_revenue"]),
            "total_sold": int(cur_kpis["total_sold"]),
            "total_produced": total_prod,
            "total_unsold": total_unsold,
            "overproduction_rate_pct": overprod_rate,
            "total_waste_kg": cur_waste,
            "total_waste_cost": int(cur_kpis["total_waste_cost"]),
            "waste_delta_pct": waste_delta_pct,
            "stockout_rate_pct": float(cur_kpis["stockout_pct"] or 0.0),
            "next_day_forecast_portions": total_next_demand,
            "next_day_recommended_prep": total_next_recommended,
            "next_day_approved_menus": approved_count,
            "next_day_total_menus": len(next_forecast["forecasts"]),
            "estimated_co2e_kg": round(cur_waste * 2.5, 1),
        },
        "active_model": {
            "name": bundle["active_model_name"],
            "version": bundle["active_model_version"],
            "trained_at": bundle["trained_at"],
            "engine": bundle["engine"],
            "metrics": next(
                (e for e in bundle["evaluations"] if e["model_version"] == bundle["active_model_version"]),
                None,
            ),
        },
        "daily_series": [dict(r) for r in daily_series],
        "top_risk_menus": top_risk_menus,
        "ingredient_alerts": [dict(r) for r in ing_alerts],
        "impact_simulation": bundle["impact_simulation"],
    }


@app.get("/api/reports/evaluation")
def get_model_evaluation_report(restaurant_id: str = Query(default="REST001")):
    """AI Model Evaluation, Forecast vs Actual Backtest, Feature Importance & SDG Impact."""
    bundle = train_and_evaluate(restaurant_id)

    conn = get_connection()
    menu_perf = conn.execute(
        """
        SELECT m.menu_id, m.name AS menu_name, m.category,
               SUM(s.units_sold) AS sold_30d,
               SUM(s.units_produced) AS produced_30d,
               SUM(s.unsold_units) AS unsold_30d,
               ROUND(SUM(s.waste_kg), 2) AS waste_kg_30d,
               SUM(s.waste_cost) AS waste_cost_30d,
               ROUND(100.0 * SUM(s.unsold_units) / NULLIF(SUM(s.units_produced), 0), 1) AS overprod_pct,
               ROUND(100.0 * AVG(s.stockout_flag), 1) AS stockout_pct
        FROM sales_records s
        JOIN menus m ON s.menu_id = m.menu_id
        WHERE s.restaurant_id = ?
          AND s.date >= (SELECT date(MAX(date), '-29 days') FROM sales_records WHERE restaurant_id = ?)
        GROUP BY m.menu_id, m.name, m.category
        ORDER BY waste_cost_30d DESC
        """,
        (restaurant_id, restaurant_id),
    ).fetchall()

    runs = conn.execute(
        """
        SELECT * FROM training_runs
        WHERE restaurant_id = ?
        ORDER BY id DESC
        LIMIT 12
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    return {
        "restaurant_id": restaurant_id,
        "engine": bundle["engine"],
        "trained_at": bundle["trained_at"],
        "train_duration_ms": bundle.get("train_duration_ms", 0),
        "config": bundle.get("config", {}),
        "active_model_name": bundle["active_model_name"],
        "active_model_version": bundle["active_model_version"],
        "is_simulated_data": True,
        "models": bundle["evaluations"],
        "daily_backtest": bundle["daily_backtest"],
        "feature_importance": bundle["feature_importance"],
        "impact_simulation": bundle["impact_simulation"],
        "menu_performance": [dict(r) for r in menu_perf],
        "training_history": [dict(r) for r in runs],
    }


@app.post("/api/models/retrain")
def retrain_models(restaurant_id: str = Query(default="REST001")):
    bundle = train_and_evaluate(restaurant_id, force_retrain=True, trigger_source="api")
    return {
        "status": "retrained",
        "restaurant_id": restaurant_id,
        "engine": bundle["engine"],
        "active_model_name": bundle["active_model_name"],
        "active_model_version": bundle["active_model_version"],
        "trained_at": bundle["trained_at"],
        "train_duration_ms": bundle.get("train_duration_ms", 0),
        "models": bundle["evaluations"],
    }


@app.post("/api/models/train")
def train_with_config(payload: TrainConfigRequest):
    try:
        cfg = {
            "rf_n_estimators": payload.rf_n_estimators,
            "rf_max_depth": payload.rf_max_depth,
            "gb_n_estimators": payload.gb_n_estimators,
            "gb_learning_rate": payload.gb_learning_rate,
            "gb_max_depth": payload.gb_max_depth,
            "test_days": payload.test_days,
            "model_override": payload.model_override,
        }
        bundle = train_and_evaluate(
            payload.restaurant_id,
            force_retrain=True,
            config=cfg,
            trigger_source=payload.trigger_source,
            notes=f"Custom training ({payload.model_override})",
        )
        return {
            "status": "trained",
            "restaurant_id": payload.restaurant_id,
            "engine": bundle["engine"],
            "active_model_name": bundle["active_model_name"],
            "active_model_version": bundle["active_model_version"],
            "trained_at": bundle["trained_at"],
            "train_duration_ms": bundle["train_duration_ms"],
            "config": bundle["config"],
            "models": bundle["evaluations"],
            "impact_simulation": bundle["impact_simulation"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/models/tune")
def tune_models_endpoint(restaurant_id: str = Query(default="REST001")):
    try:
        return tune_hyperparameters(restaurant_id, trigger_source="auto_tune")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/training/history")
def get_training_history(
    restaurant_id: str = Query(default="REST001"),
    limit: int = Query(default=20, ge=1, le=100),
):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM training_runs
        WHERE restaurant_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (restaurant_id, limit),
    ).fetchall()
    conn.close()
    return {"restaurant_id": restaurant_id, "runs": [dict(r) for r in rows]}


@app.get("/api/export/sales.csv")
def export_sales_csv(restaurant_id: str = Query(default="REST001")):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.restaurant_id, s.date, s.menu_id, m.name AS menu_name, m.category,
               s.day_type, s.weather, s.has_promo, s.is_holiday, s.local_event,
               s.units_produced, s.units_sold, s.unsold_units, s.stockout_flag,
               s.revenue, s.waste_kg, s.waste_cost, s.is_simulated
        FROM sales_records s
        JOIN menus m ON s.menu_id = m.menu_id
        WHERE s.restaurant_id = ?
        ORDER BY s.date DESC, s.menu_id ASC
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(dict(rows[0]).keys()))
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r))
    else:
        buf.write("restaurant_id,date,menu_id,menu_name\n")

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=wasteless_sales_{restaurant_id}.csv"},
    )


@app.get("/api/export/waste.csv")
def export_waste_csv(restaurant_id: str = Query(default="REST001")):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT w.id, w.restaurant_id, w.date, w.menu_id, m.name AS menu_name,
               w.quantity, w.unit, w.portions_wasted, w.waste_stage, w.reason,
               w.estimated_cost, w.disposal_method, w.staff_notes, w.is_simulated
        FROM food_waste_records w
        JOIN menus m ON w.menu_id = m.menu_id
        WHERE w.restaurant_id = ?
        ORDER BY w.date DESC, w.id DESC
        """,
        (restaurant_id,),
    ).fetchall()
    conn.close()

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(dict(rows[0]).keys()))
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r))
    else:
        buf.write("id,restaurant_id,date,menu_id,menu_name\n")

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=wasteless_waste_{restaurant_id}.csv"},
    )


# ---------------------------------------------------------------------------
# Serve Zero-Build User-Friendly Web App at `/`
# ---------------------------------------------------------------------------

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_web_app():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {
        "service": "WasteLess AI Backend",
        "docs": "/docs",
        "health": "/api/health",
    }
