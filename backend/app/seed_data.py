"""
Simulated Restaurant Dataset Generator for WasteLess Prototype.

IMPORTANT: All records generated here are explicitly labeled `is_simulated = 1`
for prototype development, model validation, and educational demonstration.
"""

from datetime import date, timedelta
import csv
import math
import random
from app.database import CSV_PATH, DATA_DIR, get_connection, init_db


RESTAURANTS = [
    {
        "restaurant_id": "REST001",
        "name": "Warung Nusantara Menteng",
        "location": "Jakarta Pusat",
        "kitchen_capacity": 360,
        "safety_stock_pct": 0.10,
        "stockout_risk_preference": "balanced",
    },
    {
        "restaurant_id": "REST002",
        "name": "Bistro Hijau Kemang",
        "location": "Jakarta Selatan",
        "kitchen_capacity": 280,
        "safety_stock_pct": 0.08,
        "stockout_risk_preference": "low_waste",
    },
]

# Menu specs per restaurant (base weekday demand, weekend multiplier, rain sensitivity, promo boost)
MENU_CATALOG = {
    "REST001": [
        {
            "menu_id": "MENU001",
            "name": "Chicken Rice Hainan",
            "category": "Main Course",
            "selling_price": 38000,
            "unit_cost": 18000,
            "portion_weight_kg": 0.40,
            "prep_time_min": 12,
            "shelf_life_days": 1,
            "max_daily_capacity": 90,
            "available_portions": 5,
            "base_weekday": 42,
            "weekend_mult": 0.62,  # Office lunch favorite -> lower on Sunday!
            "rain_mult": 0.90,
            "promo_boost": 1.25,
        },
        {
            "menu_id": "MENU002",
            "name": "Nasi Goreng Spesial",
            "category": "Main Course",
            "selling_price": 35000,
            "unit_cost": 15000,
            "portion_weight_kg": 0.38,
            "prep_time_min": 10,
            "shelf_life_days": 1,
            "max_daily_capacity": 85,
            "available_portions": 4,
            "base_weekday": 36,
            "weekend_mult": 1.32,  # Popular on weekends
            "rain_mult": 1.12,
            "promo_boost": 1.22,
        },
        {
            "menu_id": "MENU003",
            "name": "Soto Ayam Lamongan",
            "category": "Soup",
            "selling_price": 32000,
            "unit_cost": 14000,
            "portion_weight_kg": 0.45,
            "prep_time_min": 15,
            "shelf_life_days": 1,
            "max_daily_capacity": 75,
            "available_portions": 6,
            "base_weekday": 28,
            "weekend_mult": 1.15,
            "rain_mult": 1.35,  # Hot soup spikes on rainy days!
            "promo_boost": 1.18,
        },
        {
            "menu_id": "MENU004",
            "name": "Ayam Bakar Madu",
            "category": "Main Course",
            "selling_price": 45000,
            "unit_cost": 22000,
            "portion_weight_kg": 0.42,
            "prep_time_min": 20,
            "shelf_life_days": 1,
            "max_daily_capacity": 70,
            "available_portions": 3,
            "base_weekday": 30,
            "weekend_mult": 1.40,
            "rain_mult": 0.85,
            "promo_boost": 1.30,
        },
        {
            "menu_id": "MENU005",
            "name": "Gado-Gado Betawi",
            "category": "Healthy",
            "selling_price": 28000,
            "unit_cost": 11000,
            "portion_weight_kg": 0.35,
            "prep_time_min": 8,
            "shelf_life_days": 1,
            "max_daily_capacity": 60,
            "available_portions": 4,
            "base_weekday": 24,
            "weekend_mult": 0.78,
            "rain_mult": 0.78,
            "promo_boost": 1.15,
        },
        {
            "menu_id": "MENU006",
            "name": "Mie Goreng Seafood",
            "category": "Noodles",
            "selling_price": 42000,
            "unit_cost": 21000,
            "portion_weight_kg": 0.40,
            "prep_time_min": 14,
            "shelf_life_days": 1,
            "max_daily_capacity": 65,
            "available_portions": 2,
            "base_weekday": 22,
            "weekend_mult": 1.38,
            "rain_mult": 1.08,
            "promo_boost": 1.25,
        },
    ],
    "REST002": [
        {
            "menu_id": "MENU101",
            "name": "Grilled Salmon Bowl",
            "category": "Healthy",
            "selling_price": 78000,
            "unit_cost": 42000,
            "portion_weight_kg": 0.38,
            "prep_time_min": 18,
            "shelf_life_days": 1,
            "max_daily_capacity": 60,
            "available_portions": 3,
            "base_weekday": 26,
            "weekend_mult": 1.35,
            "rain_mult": 0.88,
            "promo_boost": 1.24,
        },
        {
            "menu_id": "MENU102",
            "name": "Truffle Mushroom Pasta",
            "category": "Main Course",
            "selling_price": 68000,
            "unit_cost": 30000,
            "portion_weight_kg": 0.36,
            "prep_time_min": 15,
            "shelf_life_days": 1,
            "max_daily_capacity": 65,
            "available_portions": 4,
            "base_weekday": 29,
            "weekend_mult": 1.42,
            "rain_mult": 1.15,
            "promo_boost": 1.20,
        },
        {
            "menu_id": "MENU103",
            "name": "Chicken Pesto Panini",
            "category": "Light Bites",
            "selling_price": 52000,
            "unit_cost": 22000,
            "portion_weight_kg": 0.30,
            "prep_time_min": 10,
            "shelf_life_days": 1,
            "max_daily_capacity": 70,
            "available_portions": 5,
            "base_weekday": 34,
            "weekend_mult": 0.85,
            "rain_mult": 0.92,
            "promo_boost": 1.18,
        },
        {
            "menu_id": "MENU104",
            "name": "Roasted Pumpkin Soup",
            "category": "Soup",
            "selling_price": 45000,
            "unit_cost": 16000,
            "portion_weight_kg": 0.35,
            "prep_time_min": 12,
            "shelf_life_days": 2,
            "max_daily_capacity": 55,
            "available_portions": 4,
            "base_weekday": 19,
            "weekend_mult": 1.18,
            "rain_mult": 1.40,
            "promo_boost": 1.15,
        },
    ],
}

INGREDIENTS_CATALOG = {
    "REST001": [
        ("ING001", "Daging Ayam Fillet", "kg", 22.5, 10.0, 48000, 2),
        ("ING002", "Beras Pandan Wangi", "kg", 48.0, 15.0, 16000, 30),
        ("ING003", "Udang & Cumi Segar", "kg", 6.2, 5.0, 115000, 1),
        ("ING004", "Sayuran Segar (Kangkung, Tauge, Kubis)", "kg", 9.5, 6.0, 18000, 2),
        ("ING005", "Mie Telur Basah", "kg", 8.0, 5.0, 24000, 3),
        ("ING006", "Bumbu Soto & Rempah Segar", "kg", 5.5, 3.0, 35000, 4),
    ],
    "REST002": [
        ("ING101", "Fillet Salmon Segar", "kg", 5.8, 4.0, 245000, 1),
        ("ING102", "Jamur Champignon & Truffle Oil", "kg", 6.5, 4.0, 95000, 2),
        ("ING103", "Roti Sourdough Artisan", "loaf", 14.0, 8.0, 32000, 2),
        ("ING104", "Labu Kuning & Krim Segar", "kg", 11.0, 5.0, 28000, 3),
    ],
}

RECIPE_MAP = {
    "MENU001": [("ING001", 0.18), ("ING002", 0.15)],
    "MENU002": [("ING002", 0.16), ("ING001", 0.08)],
    "MENU003": [("ING001", 0.14), ("ING006", 0.06), ("ING004", 0.05)],
    "MENU004": [("ING001", 0.24), ("ING002", 0.15)],
    "MENU005": [("ING004", 0.22)],
    "MENU006": [("ING005", 0.16), ("ING003", 0.12), ("ING004", 0.06)],
    "MENU101": [("ING101", 0.16)],
    "MENU102": [("ING102", 0.14)],
    "MENU103": [("ING103", 0.25)],
    "MENU104": [("ING104", 0.20)],
}


def generate_simulated_data(num_days: int = 180, force: bool = False) -> dict:
    """Generate 180 days of realistic simulated restaurant sales, inventory, and waste records."""
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    existing_count = cur.execute("SELECT COUNT(*) FROM sales_records").fetchone()[0]
    if existing_count > 0 and not force:
        conn.close()
        return {"status": "already_seeded", "sales_rows": existing_count}

    if force:
        for tbl in [
            "training_runs",
            "production_recommendations",
            "food_waste_records",
            "sales_records",
            "recipes",
            "ingredients",
            "menus",
            "model_evaluations",
            "restaurants",
        ]:
            cur.execute(f"DELETE FROM {tbl}")

    rng = random.Random(42)

    # Seed restaurants
    for r in RESTAURANTS:
        cur.execute(
            """
            INSERT OR REPLACE INTO restaurants
            (restaurant_id, name, location, kitchen_capacity, safety_stock_pct, stockout_risk_preference, is_simulated)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                r["restaurant_id"],
                r["name"],
                r["location"],
                r["kitchen_capacity"],
                r["safety_stock_pct"],
                r["stockout_risk_preference"],
            ),
        )

    # Seed menus
    for rest_id, menus in MENU_CATALOG.items():
        for m in menus:
            cur.execute(
                """
                INSERT OR REPLACE INTO menus
                (menu_id, restaurant_id, name, category, selling_price, unit_cost,
                 portion_weight_kg, prep_time_min, shelf_life_days, max_daily_capacity, available_portions, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    m["menu_id"],
                    rest_id,
                    m["name"],
                    m["category"],
                    m["selling_price"],
                    m["unit_cost"],
                    m["portion_weight_kg"],
                    m["prep_time_min"],
                    m["shelf_life_days"],
                    m["max_daily_capacity"],
                    m["available_portions"],
                ),
            )

    # Seed ingredients
    for rest_id, ings in INGREDIENTS_CATALOG.items():
        for ing_id, name, unit, stock, min_stock, cost, exp in ings:
            cur.execute(
                """
                INSERT OR REPLACE INTO ingredients
                (ingredient_id, restaurant_id, name, unit, current_stock, min_stock, unit_cost, expiry_days_left)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ing_id, rest_id, name, unit, stock, min_stock, cost, exp),
            )

    # Seed recipes
    for menu_id, items in RECIPE_MAP.items():
        for ing_id, qty in items:
            cur.execute(
                "INSERT INTO recipes (menu_id, ingredient_id, qty_per_portion) VALUES (?, ?, ?)",
                (menu_id, ing_id, qty),
            )

    # Generate daily time-series ending yesterday relative to today
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=num_days - 1)

    csv_rows = []
    sales_count = 0
    waste_count = 0

    for day_idx in range(num_days):
        cur_date = start_date + timedelta(days=day_idx)
        dow = cur_date.weekday()  # 0=Mon .. 6=Sun
        is_weekend = 1 if dow >= 5 else 0
        day_type = "Weekend" if is_weekend else "Weekday"

        # Contextual features shared per day
        rain_prob = 0.32 if cur_date.month in (11, 12, 1, 2, 3) else 0.16
        r_val = rng.random()
        if r_val < rain_prob * 0.25:
            weather = "Storm"
        elif r_val < rain_prob:
            weather = "Rain"
        elif r_val < rain_prob + 0.30:
            weather = "Cloudy"
        else:
            weather = "Sunny"

        is_holiday = 1 if (cur_date.day in (1, 17) and cur_date.month % 2 == 0) else 0
        local_event = 1 if (dow == 5 and cur_date.day in (7, 14, 21, 28) and rng.random() < 0.45) else 0
        payday_mult = 1.12 if 25 <= cur_date.day <= 29 else 1.0

        seasonal = 1.0 + 0.08 * math.sin(2 * math.pi * day_idx / 90.0)
        trend = 1.0 + 0.06 * (day_idx / num_days)

        dow_factor_map = {0: 0.92, 1: 0.97, 2: 1.00, 3: 1.03, 4: 1.14, 5: 1.08, 6: 0.94}
        dow_factor = dow_factor_map[dow]

        for rest_id, menus in MENU_CATALOG.items():
            for m in menus:
                has_promo = 1 if (dow in (1, 2, 3) and rng.random() < 0.14) else 0

                demand = m["base_weekday"] * seasonal * trend * payday_mult
                if is_weekend:
                    if dow == 6 and m["weekend_mult"] < 1.0:
                        demand *= m["weekend_mult"] * 0.85
                    else:
                        demand *= m["weekend_mult"]
                else:
                    demand *= dow_factor

                if weather == "Rain":
                    demand *= m["rain_mult"]
                elif weather == "Storm":
                    demand *= max(0.65, m["rain_mult"] * 0.86)
                elif weather == "Cloudy":
                    demand *= 1.02

                if has_promo:
                    demand *= m["promo_boost"]
                if is_holiday:
                    demand *= 1.16 if m["weekend_mult"] >= 1.0 else 0.78
                if local_event:
                    demand *= 1.18

                noisy_demand = max(4, int(round(rng.gauss(demand, max(2.0, demand * 0.09)))))

                naive_fixed_prep = int(round(m["base_weekday"] * 1.18))
                intuition_est = m["base_weekday"] * (1.15 if is_weekend else 1.05) * seasonal * trend
                produced = int(round(0.45 * naive_fixed_prep + 0.55 * (intuition_est * rng.uniform(1.05, 1.20))))

                produced = max(6, min(m["max_daily_capacity"], produced))

                units_sold = min(noisy_demand, produced)
                stockout_flag = 1 if noisy_demand > produced else 0
                unsold_units = max(0, produced - units_sold)

                revenue = units_sold * m["selling_price"]
                waste_kg = round(unsold_units * m["portion_weight_kg"], 2)
                waste_cost = unsold_units * m["unit_cost"]

                cur.execute(
                    """
                    INSERT INTO sales_records
                    (restaurant_id, date, menu_id, day_type, day_of_week, is_holiday, weather,
                     has_promo, local_event, units_sold, units_produced, unsold_units,
                     stockout_flag, revenue, waste_kg, waste_cost, is_simulated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        rest_id,
                        cur_date.isoformat(),
                        m["menu_id"],
                        day_type,
                        dow,
                        is_holiday,
                        weather,
                        has_promo,
                        local_event,
                        units_sold,
                        produced,
                        unsold_units,
                        stockout_flag,
                        revenue,
                        waste_kg,
                        waste_cost,
                    ),
                )
                sales_count += 1

                if unsold_units > 0:
                    reason = (
                        "weather_drop"
                        if weather in ("Rain", "Storm") and m["rain_mult"] < 1.0
                        else "overproduction_estimate"
                    )
                    cur.execute(
                        """
                        INSERT INTO food_waste_records
                        (restaurant_id, date, menu_id, quantity, unit, portions_wasted,
                         waste_stage, reason, estimated_cost, disposal_method, staff_notes, is_simulated)
                        VALUES (?, ?, ?, ?, 'kg', ?, 'unsold_food', ?, ?, ?, ?, 1)
                        """,
                        (
                            rest_id,
                            cur_date.isoformat(),
                            m["menu_id"],
                            waste_kg,
                            unsold_units,
                            reason,
                            waste_cost,
                            "donated" if unsold_units >= 6 else "compost",
                            f"[Simulated] {unsold_units} porsi tidak terjual pada {day_type} ({weather})",
                        ),
                    )
                    waste_count += 1

                if rng.random() < 0.08:
                    stage = rng.choice(["prep_waste", "spoilage"])
                    extra_kg = round(rng.uniform(0.3, 1.4), 2)
                    extra_cost = int(round((extra_kg / m["portion_weight_kg"]) * m["unit_cost"] * 0.6))
                    cur.execute(
                        """
                        INSERT INTO food_waste_records
                        (restaurant_id, date, menu_id, quantity, unit, portions_wasted,
                         waste_stage, reason, estimated_cost, disposal_method, staff_notes, is_simulated)
                        VALUES (?, ?, ?, ?, 'kg', 0, ?, ?, ?, 'compost', ?, 1)
                        """,
                        (
                            rest_id,
                            cur_date.isoformat(),
                            m["menu_id"],
                            extra_kg,
                            stage,
                            "ingredient_expired" if stage == "spoilage" else "trimming_loss",
                            extra_cost,
                            f"[Simulated] Limbah tahap {stage}",
                        ),
                    )
                    waste_count += 1

                csv_rows.append(
                    {
                        "restaurant_id": rest_id,
                        "date": cur_date.isoformat(),
                        "menu_id": m["menu_id"],
                        "menu_name": m["name"],
                        "category": m["category"],
                        "day_type": day_type,
                        "day_of_week": dow,
                        "is_holiday": is_holiday,
                        "weather": weather,
                        "has_promo": has_promo,
                        "local_event": local_event,
                        "units_sold": units_sold,
                        "units_produced": produced,
                        "unsold_units": unsold_units,
                        "stockout_flag": stockout_flag,
                        "waste_kg": waste_kg,
                        "unit_cost": m["unit_cost"],
                        "selling_price": m["selling_price"],
                        "is_simulated": 1,
                    }
                )

    conn.commit()
    conn.close()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    return {
        "status": "seeded",
        "sales_rows": sales_count,
        "waste_rows": waste_count,
        "csv_path": str(CSV_PATH),
    }


if __name__ == "__main__":
    result = generate_simulated_data(num_days=180, force=True)
    print("Seed result:", result)
