from marshmallow import Schema, fields, pre_load, validate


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

class AdminRoleRequestSchema(RoleRequestSchema):
    """Role request with requester information."""

    first_name = fields.Str(dump_only=True)
    last_name = fields.Str(dump_only=True)
    email = fields.Email(dump_only=True)


class RejectRoleRequestSchema(Schema):
    """Validation schema for rejecting a role request."""

    reject_reason = fields.Str(
        required=True,
        validate=validate.Length(
            min=1,
            max=2000,
        ),
    )

    @pre_load
    def strip_reason(self, data, **kwargs):
        if isinstance(data, dict):
            reason = data.get("reject_reason")

            if isinstance(reason, str):
                data = {
                    **data,
                    "reject_reason": reason.strip(),
                }

        return data


role_request_schema = RoleRequestSchema()
role_requests_schema = RoleRequestSchema(many=True)

admin_role_request_schema = AdminRoleRequestSchema()
admin_role_requests_schema = AdminRoleRequestSchema(many=True)

reject_role_request_schema = RejectRoleRequestSchema()