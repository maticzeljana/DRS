from marshmallow import Schema, fields


class RoleRequestSchema(Schema):
    """Serialization schema for role requests."""

    id = fields.Int(dump_only=True)
    user_id = fields.Int(dump_only=True)
    status = fields.Str(dump_only=True)
    reject_reason = fields.Str(
        allow_none=True,
        dump_only=True,
    )
    created_at = fields.DateTime(dump_only=True)


role_request_schema = RoleRequestSchema()
role_requests_schema = RoleRequestSchema(many=True)