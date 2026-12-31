from flask import Blueprint
from flask_jwt_extended import jwt_required

from backend.api.weather.schemas import weather_forecast_schema
from backend.services import weather_service

weather_bp = Blueprint("weather", __name__)


@weather_bp.get("/locations/<int:location_id>/weather")
@jwt_required()
def location_weather(location_id: int):
    # Uvek 200 za postojeću lokaciju: kada prognoza ne radi, odgovor ima
    # available=false ili stale=true i poruku, pa stranica lokacije radi i dalje.
    # Nepostojeća lokacija -> NotFoundError -> 404 (zajednički handler).
    forecast = weather_service.get_location_weather(location_id)
    return weather_forecast_schema.dump(forecast)
