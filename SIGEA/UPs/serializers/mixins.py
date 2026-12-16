from rest_framework import serializers


def _normalizar_vacios(value):
    """Convierte recursivamente las cadenas vacias en None.

    El formulario de caracterizacion envia '' para los campos numericos
    opcionales que el funcionario deja en blanco. DRF rechaza '' en campos
    IntegerField/DecimalField/CharField sin allow_blank, asi que se normaliza
    a None antes de la validacion.
    """
    if isinstance(value, dict):
        return {k: _normalizar_vacios(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalizar_vacios(v) for v in value]
    if isinstance(value, str) and value.strip() == '':
        return None
    return value


class PermitirVaciosMixin:
    def to_internal_value(self, data):
        return super().to_internal_value(_normalizar_vacios(data))


class TextoM2M(serializers.CharField):
    """Expone una relacion M2M de catalogo como texto.

    Al leer devuelve el primer valor del catalogo (o None si esta vacia) y al
    escribir acepta texto libre; el update() crea/vincula el valor en el catalogo.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault('required', False)
        kwargs.setdefault('allow_null', True)
        kwargs.setdefault('allow_blank', True)
        kwargs.setdefault('max_length', 255)
        super().__init__(**kwargs)

    def to_representation(self, value):
        if hasattr(value, 'first'):
            obj = value.first()
            return str(obj) if obj is not None else None
        return value

    def to_internal_value(self, data):
        # Compatibilidad con el frontend anterior que enviaba booleanos.
        if isinstance(data, bool):
            data = 'Sí' if data else ''
        return super().to_internal_value(data)


def get_o_crear(model, defaults=None, **kwargs):
    """Version tolerante de get_or_create.

    get_or_create lanza MultipleObjectsReturned si existen duplicados en el
    catalogo. Aqui se recupera el primero o se crea, evitando el 500.
    """
    obj = model.objects.filter(**kwargs).first()
    if obj is None:
        values = dict(kwargs)
        values.update(defaults or {})
        obj = model.objects.create(**values)
    return obj
