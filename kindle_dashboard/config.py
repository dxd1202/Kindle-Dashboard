"""Shared paths, Beijing time, and local configuration."""

from dataclasses import dataclass
from datetime import timedelta, timezone
import json
from math import isfinite
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BUILD = ROOT / "build"
BEIJING = timezone(timedelta(hours=8))
WEEKDAYS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")


@dataclass(frozen=True)
class WeatherLocation:
    city: str
    district: str
    latitude: float
    longitude: float


WEATHER_LOCATION = WeatherLocation("北京", "海淀", 39.96, 116.31)


def _parse_coordinate(value, name, limit):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} 应为数字")
    number = float(value)
    if not isfinite(number) or not -limit <= number <= limit:
        raise ValueError(f"{name} 超出有效范围")
    return number


def parse_weather_location(raw):
    if not isinstance(raw, dict):
        raise ValueError("weather_location 应为 JSON 对象")
    city = raw.get("city")
    if not isinstance(city, str) or not city.strip():
        raise ValueError("weather_location.city 应为非空文本")
    district = raw.get("district", "")
    if district is None:
        district = ""
    elif not isinstance(district, str):
        raise ValueError("weather_location.district 应为文本")
    latitude = _parse_coordinate(raw.get("latitude"), "weather_location.latitude", 90)
    longitude = _parse_coordinate(raw.get("longitude"), "weather_location.longitude", 180)
    return WeatherLocation(city.strip(), district.strip(), latitude, longitude)


def weather_location(settings=None):
    city = os.getenv("WEATHER_CITY", "").strip()
    district = os.getenv("WEATHER_DISTRICT", "").strip()
    latitude = os.getenv("WEATHER_LATITUDE", "").strip()
    longitude = os.getenv("WEATHER_LONGITUDE", "").strip()
    if any((city, district, latitude, longitude)):
        if not (city and latitude and longitude):
            raise ValueError("配置天气地点环境变量时需同时提供 WEATHER_CITY、WEATHER_LATITUDE 和 WEATHER_LONGITUDE")
        try:
            lat_value = float(latitude)
            lon_value = float(longitude)
        except ValueError:
            raise ValueError("WEATHER_LATITUDE 和 WEATHER_LONGITUDE 应为有效数字") from None
        return parse_weather_location({
            "city": city, "district": district, "latitude": lat_value, "longitude": lon_value,
        })
    if isinstance(settings, dict) and settings.get("weather_location") is not None:
        return parse_weather_location(settings["weather_location"])
    return WEATHER_LOCATION


def format_location(location):
    return f"{location.city} · {location.district}" if location.district else location.city


def load_settings():
    local = ROOT / "dashboard.local.json"
    settings = json.loads(local.read_text(encoding="utf-8")) if local.is_file() else {}
    if not isinstance(settings, dict):
        raise ValueError("dashboard.local.json 应包含一个 JSON 对象")
    if not settings.get("semester") and os.getenv("SEMESTER_START"):
        settings["semester"] = {
            "start": os.environ["SEMESTER_START"],
            "weeks": int(os.getenv("SEMESTER_WEEKS") or "18"),
        }
    return settings
