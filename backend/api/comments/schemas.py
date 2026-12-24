from marshmallow import Schema, fields, pre_load, validate


class CommentInSchema(Schema):
    """Šta klijent šalje pri ostavljanju komentara."""

    title = fields.String(required=True, validate=validate.Length(min=2, max=120))
    text = fields.String(required=True, validate=validate.Length(min=1, max=2000))

    @pre_load
    def _strip_strings(self, data, **_kwargs):
        # Razmaci se uklanjaju PRE provere dužine: naslov ili tekst od samih
        # razmaka postaje "" i ne prolazi, pa se ni imejl autoru ne šalje.
        if not isinstance(data, dict):
            return data
        return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}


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
