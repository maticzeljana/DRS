from marshmallow import Schema, fields


class WeatherUnitsSchema(Schema):
    temperature = fields.String()
    wind_speed = fields.String()
    wind_direction = fields.String()
    pressure = fields.String()


class TemperatureSchema(Schema):
    min = fields.Float(allow_none=True)
    max = fields.Float(allow_none=True)
    avg = fields.Float(allow_none=True)


class WindSchema(Schema):
    speed_avg = fields.Float(allow_none=True)
    speed_max = fields.Float(allow_none=True)
    direction_deg = fields.Float(allow_none=True)
    direction_label = fields.String(allow_none=True)


class PressureSchema(Schema):
    avg = fields.Float(allow_none=True)
    min = fields.Float(allow_none=True)
    max = fields.Float(allow_none=True)
    change = fields.Float(allow_none=True)


class WeatherDaySchema(Schema):
    date = fields.String()
    temperature = fields.Nested(TemperatureSchema)
    wind = fields.Nested(WindSchema)
    pressure = fields.Nested(PressureSchema)
    score = fields.Integer()
    category = fields.String()
    category_label = fields.String()
    recommendation = fields.String()
    components = fields.Dict(keys=fields.String(), values=fields.Float())


class WeatherForecastSchema(Schema):
    location_id = fields.Integer()
    location_name = fields.String()
    latitude = fields.Float()
    longitude = fields.Float()
    available = fields.Boolean()
    stale = fields.Boolean()
    message = fields.String(allow_none=True)
    fetched_at = fields.String(allow_none=True)
    source = fields.String()
    units = fields.Nested(WeatherUnitsSchema)
    days = fields.List(fields.Nested(WeatherDaySchema))


weather_forecast_schema = WeatherForecastSchema()
