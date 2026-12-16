from marshmallow import Schema, fields


class UserSchema(Schema):
   
    id = fields.Int()
    first_name = fields.Str()
    last_name = fields.Str()
    email = fields.Str()
    birth_date = fields.Date()
    gender = fields.Str()
    country = fields.Str()
    street = fields.Str()
    street_number = fields.Str()
    role = fields.Str()
    image_url = fields.Str(allow_none=True)
    created_at = fields.DateTime()


user_schema = UserSchema()
