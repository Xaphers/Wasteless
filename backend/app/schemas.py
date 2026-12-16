from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    restaurant_id: str = "REST001"
    target_date: str
    menu_ids: list[str] | None = None
    weather: str = "Sunny"
    is_holiday: bool = False
    has_promo: bool = False
    local_event: bool = False


class ProductionRecommendationRequest(BaseModel):
    restaurant_id: str = "REST001"
    target_date: str
    menu_id: str
    predicted_demand: float = Field(ge=0)
    available_portions: int = Field(default=0, ge=0)
    safety_stock_override: int | None = None


class ApproveRecommendationRequest(BaseModel):
    restaurant_id: str = "REST001"
    target_date: str
    menu_id: str
    approved_production: int = Field(ge=0)
    status: str = Field(default="approved")  # approved | adjusted
    manager_note: str = ""


class BulkApproveRequest(BaseModel):
    restaurant_id: str = "REST001"
    target_date: str
    manager_note: str = "Disetujui massal sesuai saran AI"


class RestaurantSettingsRequest(BaseModel):
    safety_stock_pct: float = Field(ge=0.0, le=0.35)
    stockout_risk_preference: str = "balanced"
    kitchen_capacity: int | None = Field(default=None, ge=50, le=5000)


class CreateMenuRequest(BaseModel):
    restaurant_id: str = "REST001"
    name: str = Field(min_length=2, max_length=120)
    category: str = "Main Course"
    selling_price: int = Field(gt=0)
    unit_cost: int = Field(gt=0)
    portion_weight_kg: float = Field(default=0.38, gt=0)
    max_daily_capacity: int = Field(default=60, gt=0)
    available_portions: int = Field(default=0, ge=0)


class TrainConfigRequest(BaseModel):
    restaurant_id: str = "REST001"
    rf_n_estimators: int = Field(default=32, ge=10, le=200)
    rf_max_depth: int = Field(default=6, ge=3, le=16)
    gb_n_estimators: int = Field(default=40, ge=10, le=200)
    gb_learning_rate: float = Field(default=0.08, ge=0.01, le=0.3)
    gb_max_depth: int = Field(default=3, ge=2, le=6)
    test_days: int = Field(default=28, ge=14, le=45)
    model_override: str = "auto"
    trigger_source: str = "api"


class SalesRecordRequest(BaseModel):
    restaurant_id: str = "REST001"
    date: str
    menu_id: str
    units_sold: int = Field(ge=0)
    units_produced: int = Field(ge=0)
    weather: str = "Sunny"
    is_holiday: bool = False
    has_promo: bool = False
    local_event: bool = False


class WasteRecordRequest(BaseModel):
    restaurant_id: str = "REST001"
    date: str
    menu_id: str
    quantity: float = Field(gt=0)
    unit: str = "kg"  # kg | gram | portion
    waste_stage: str = "unsold_food"  # unsold_food | spoilage | prep_waste
    reason: str = "not_sold"
    disposal_method: str = "compost"
    staff_notes: str = ""
