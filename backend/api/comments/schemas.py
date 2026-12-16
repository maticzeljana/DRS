from marshmallow import Schema, fields, validate


class CommentInSchema(Schema):
    """Šta klijent šalje pri ostavljanju komentara."""

    title = fields.String(required=True, validate=validate.Length(min=2, max=120))
    text = fields.String(required=True, validate=validate.Length(min=1, max=2000))


class CommentOutSchema(Schema):
    """Šta server vraća klijentu."""

    id = fields.Integer()
    user_id = fields.Integer()
    author_name = fields.String()
    location_id = fields.Integer()
    title = fields.String()
    text = fields.String()
    image_url = fields.String(allow_none=True)
    created_at = fields.DateTime()


comment_in = CommentInSchema()
comment_out = CommentOutSchema()
comments_out = CommentOutSchema(many=True)
