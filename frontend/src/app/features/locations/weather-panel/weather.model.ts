export interface WeatherDay {
  date: string;

  temperature: {
    min: number | null;
    max: number | null;
    avg: number;
  };

  wind: {
    speed_avg: number;
    speed_max: number | null;
    direction_deg: number | null;
    direction_label: string | null;
  };

  pressure: {
    avg: number;
    min: number;
    max: number;
    change: number;
  };

  score: number;
  category: string;
  category_label: string;
  recommendation: string;

  components: {
    temperature: number;
    wind: number;
    pressure: number;
  };
}

export interface WeatherForecast {
  location_id: number;
  location_name: string;
  latitude: number;
  longitude: number;
  available: boolean;
  stale: boolean;
  message: string | null;
  fetched_at: string | null;
  source: string;

  units: {
    temperature: string;
    wind_speed: string;
    wind_direction: string;
    pressure: string;
  };

  days: WeatherDay[];
}