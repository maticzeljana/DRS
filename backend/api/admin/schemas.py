from marshmallow import Schema, fields


class AdminUserSchema(Schema):
    id = fields.Int()
    first_name = fields.Str()
    last_name = fields.Str()
    email = fields.Str()
    role = fields.Str()


admin_users_schema = AdminUserSchema(many=True)
