import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "wasteless.db"
CSV_PATH = DATA_DIR / "simulated_restaurant_data.csv"


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS restaurants (
            restaurant_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            timezone TEXT DEFAULT 'Asia/Jakarta',
            operating_hours TEXT DEFAULT '09:00-22:00',
            kitchen_capacity INTEGER DEFAULT 350,
            safety_stock_pct REAL DEFAULT 0.10,
            stockout_risk_preference TEXT DEFAULT 'balanced',
            currency TEXT DEFAULT 'IDR',
            is_simulated INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS menus (
            menu_id TEXT PRIMARY KEY,
            restaurant_id TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            selling_price INTEGER NOT NULL,
            unit_cost INTEGER NOT NULL,
            portion_weight_kg REAL NOT NULL,
            prep_time_min INTEGER DEFAULT 15,
            shelf_life_days INTEGER DEFAULT 1,
            max_daily_capacity INTEGER DEFAULT 100,
            available_portions INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id)
        );

        CREATE TABLE IF NOT EXISTS ingredients (
            ingredient_id TEXT PRIMARY KEY,
            restaurant_id TEXT NOT NULL,
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            current_stock REAL NOT NULL,
            min_stock REAL NOT NULL,
            unit_cost REAL NOT NULL,
            expiry_days_left INTEGER NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id)
        );

        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            menu_id TEXT NOT NULL,
            ingredient_id TEXT NOT NULL,
            qty_per_portion REAL NOT NULL,
            FOREIGN KEY (menu_id) REFERENCES menus(menu_id),
            FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
        );

        CREATE TABLE IF NOT EXISTS sales_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT NOT NULL,
            date TEXT NOT NULL,
            menu_id TEXT NOT NULL,
            day_type TEXT NOT NULL,
            day_of_week INTEGER NOT NULL,
            is_holiday INTEGER DEFAULT 0,
            weather TEXT DEFAULT 'Sunny',
            has_promo INTEGER DEFAULT 0,
            local_event INTEGER DEFAULT 0,
            units_sold INTEGER NOT NULL,
            units_produced INTEGER NOT NULL,
            unsold_units INTEGER NOT NULL,
            stockout_flag INTEGER DEFAULT 0,
            revenue INTEGER NOT NULL,
            waste_kg REAL DEFAULT 0.0,
            waste_cost INTEGER DEFAULT 0,
            is_simulated INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(restaurant_id, date, menu_id),
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id),
            FOREIGN KEY (menu_id) REFERENCES menus(menu_id)
        );

        CREATE TABLE IF NOT EXISTS food_waste_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT NOT NULL,
            date TEXT NOT NULL,
            menu_id TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT DEFAULT 'kg',
            portions_wasted INTEGER DEFAULT 0,
            waste_stage TEXT NOT NULL, -- unsold_food, spoilage, prep_waste
            reason TEXT NOT NULL,
            estimated_cost INTEGER NOT NULL,
            disposal_method TEXT DEFAULT 'compost',
            staff_notes TEXT DEFAULT '',
            is_simulated INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id),
            FOREIGN KEY (menu_id) REFERENCES menus(menu_id)
        );

        CREATE TABLE IF NOT EXISTS production_recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT NOT NULL,
            target_date TEXT NOT NULL,
            menu_id TEXT NOT NULL,
            predicted_demand REAL NOT NULL,
            lower_bound REAL NOT NULL,
            upper_bound REAL NOT NULL,
            safety_stock INTEGER NOT NULL,
            available_portions INTEGER NOT NULL,
            recommended_production INTEGER NOT NULL,
            approved_production INTEGER,
            status TEXT DEFAULT 'pending', -- pending, approved, adjusted
            manager_note TEXT DEFAULT '',
            model_version TEXT NOT NULL,
            overproduction_risk TEXT NOT NULL, -- low, medium, high
            explanation TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(restaurant_id, target_date, menu_id),
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id),
            FOREIGN KEY (menu_id) REFERENCES menus(menu_id)
        );

        CREATE TABLE IF NOT EXISTS model_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT NOT NULL,
            model_name TEXT NOT NULL,
            model_version TEXT NOT NULL,
            mae REAL NOT NULL,
            rmse REAL NOT NULL,
            wape REAL NOT NULL,
            overproduction_rate REAL NOT NULL,
            stockout_rate REAL NOT NULL,
            train_rows INTEGER NOT NULL,
            test_rows INTEGER NOT NULL,
            is_active INTEGER DEFAULT 0,
            trained_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id)
        );

        CREATE TABLE IF NOT EXISTS training_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT NOT NULL,
            trigger_source TEXT DEFAULT 'api', -- api | ui | startup | auto_tune
            engine TEXT NOT NULL,              -- scikit-learn | pure-python-ml
            active_model_name TEXT NOT NULL,
            active_model_version TEXT NOT NULL,
            best_wape REAL NOT NULL,
            best_mae REAL NOT NULL,
            waste_reduction_pct REAL NOT NULL,
            config_json TEXT DEFAULT '{}',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id)
        );
        """
    )

    conn.commit()
    conn.close()
