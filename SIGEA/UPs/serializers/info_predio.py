from rest_framework import serializers

from ..models import UP
from .mixins import PermitirVaciosMixin, get_o_crear, TextoM2M


def _aplicar_texto_m2m(predio, campo, valor):
    """Guarda el texto recibido en el catalogo M2M (lo crea si no existe)."""
    from Predios.models import AccesosCredito, UsosSuelo

    if campo == 'AccesoCredito':
        modelo, campo_catalogo = AccesosCredito, 'AccesoCredito'
    else:
        modelo, campo_catalogo = UsosSuelo, 'UsoSuelo'

    relacion = getattr(predio, campo)
    texto = (valor or '').strip()
    if texto:
        obj = get_o_crear(modelo, **{campo_catalogo: texto})
        relacion.set([obj])
    else:
        relacion.clear()


class InfoPredioCaracterizacionSerializer(PermitirVaciosMixin, serializers.ModelSerializer):
    
    NombrePredio = serializers.CharField(source='Predio.NombrePredio', required=False, max_length=255)
    AreaPredio = serializers.DecimalField(max_digits=10, decimal_places=3, source='Predio.AreaPredio', required=False, allow_null=True, min_value=0)
    RegistroICA = serializers.CharField(required=False, allow_null=True)
    
    Seguro = serializers.CharField(required=False, allow_null=True)
    AccesoCredito = TextoM2M(source='Predio.AccesoCredito')
    UsoSuelo = TextoM2M(source='Predio.UsoSuelo')
    Latitud = serializers.DecimalField(max_digits=11, decimal_places=8, source='Predio.Latitud', required=False, allow_null=True)
    Longitud = serializers.DecimalField(max_digits=11, decimal_places=8, source='Predio.Longitud', required=False, allow_null=True)
    Direccion = serializers.CharField(source='Predio.Direccion', required=False, allow_null=True, max_length=255)

    TipoTenencia = serializers.CharField(required=False, allow_null=True)
    Vereda = serializers.CharField(required=False, allow_null=True)
    Sector = serializers.CharField(required=False, allow_null=True)

    class Meta:
        model = UP
        fields = [
            'NombrePredio', 'AreaPredio', 'RegistroICA', 'Seguro', 'AccesoCredito',
            'UsoSuelo', 'Latitud', 'Longitud', 'Direccion', 'TipoTenencia', 'Vereda', 'Sector'
        ]

    def to_internal_value(self, data):
        # Normalizar coordenadas/área antes de validar:
        # '' -> None (ya lo hace el mixin), '4,6097' -> '4.6097',
        # recortar a 8 decimales para no rechazar precisión de GPS.
        data = dict(data or {})
        for campo in ('Latitud', 'Longitud', 'AreaPredio'):
            valor = data.get(campo)
            if isinstance(valor, str):
                valor = valor.strip().replace(',', '.')
                if valor == '':
                    data[campo] = None
                    continue
                try:
                    numero = float(valor)
                    decimales = 8 if campo in ('Latitud', 'Longitud') else 3
                    data[campo] = str(round(numero, decimales))
                except ValueError:
                    data[campo] = valor
        return super().to_internal_value(data)

    def validate_Latitud(self, value):
        if value is not None and (value < -90 or value > 90):
            raise serializers.ValidationError('La latitud debe estar entre -90 y 90.')
        return value

    def validate_Longitud(self, value):
        if value is not None and (value < -180 or value > 180):
            raise serializers.ValidationError('La longitud debe estar entre -180 y 180.')
        return value

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        predio = instance.Predio
        if predio:
            ret['Seguro'] = predio.Seguro.NombreSeguro if predio.Seguro else None
            ret['TipoTenencia'] = predio.TipoTenencia.TipoTenencia if predio.TipoTenencia else None
            
            sector = predio.Sector
            ret['Sector'] = sector.NombreSector if sector else None
            ret['Vereda'] = sector.Vereda.NombreVereda if sector and sector.Vereda else None
            primer_ica = predio.TiposRegistroICA.first()
            ret['RegistroICA'] = primer_ica.CodigoICA if primer_ica else None
        return ret

    def update(self, instance, validated_data):
        from django.db import transaction
        from rest_framework.exceptions import ValidationError
        from Predios.models import Seguros, TiposTenencias, Sectores, Veredas, TiposRegistrosICA

        predio_data = validated_data.pop('Predio', {})
        registro_ica_str = validated_data.pop('RegistroICA', None)
        seguro_str = validated_data.pop('Seguro', None)
        tipo_tenencia_str = validated_data.pop('TipoTenencia', None)
        sector_str = validated_data.pop('Sector', None)
        vereda_str = validated_data.pop('Vereda', None)

        with transaction.atomic():
            predio = instance.Predio
            
            # Actualizar datos básicos del Predio
            for attr, value in predio_data.items():
                if attr in ('AccesoCredito', 'UsoSuelo'):
                    _aplicar_texto_m2m(predio, attr, value)
                    continue
                setattr(predio, attr, value)
            
            # Actualizar Seguro (se crea si no existe)
            if seguro_str:
                seguro_obj = get_o_crear(Seguros, NombreSeguro=seguro_str)
                predio.Seguro = seguro_obj
            
            # Actualizar Tipo Tenencia (se crea si no existe)
            if tipo_tenencia_str:
                tenencia_obj = get_o_crear(TiposTenencias, TipoTenencia=tipo_tenencia_str)
                predio.TipoTenencia = tenencia_obj

            # Vereda y sector: el sector se identifica por nombre DENTRO de la
            # vereda elegida (dos veredas pueden tener un sector con el mismo
            # nombre). El predio solo guarda el sector; la vereda sale de el.
            vereda_obj = None
            if vereda_str:
                vereda_obj = get_o_crear(Veredas, NombreVereda=vereda_str)

            if sector_str:
                if vereda_obj:
                    sector_obj = get_o_crear(Sectores, NombreSector=sector_str, Vereda=vereda_obj)
                else:
                    sectores = Sectores.objects.filter(NombreSector=sector_str)
                    if predio.Sector_id and predio.Sector.NombreSector == sector_str:
                        sector_obj = predio.Sector
                    elif sectores.count() == 1:
                        sector_obj = sectores.first()
                    elif sectores.exists():
                        raise ValidationError({
                            'Vereda': 'Hay varios sectores con ese nombre; indique la vereda.',
                        })
                    else:
                        raise ValidationError({
                            'Sector': 'Para crear un sector nuevo primero indique la vereda.',
                            'Vereda': 'Seleccione o cree la vereda antes de definir el sector.',
                        })
                predio.Sector = sector_obj
            elif vereda_obj and not (predio.Sector_id and predio.Sector.Vereda_id == vereda_obj.id):
                # Sin sector no hay donde guardar la vereda: se avisa en lugar
                # de descartarla en silencio.
                raise ValidationError({
                    'Sector': 'Indique el sector de la vereda seleccionada.',
                })

            # Actualizar Registro ICA (varchar): se crea el codigo si no existe
            # y se asigna como unico registro del predio
            if registro_ica_str:
                ica_obj = get_o_crear(TiposRegistrosICA, CodigoICA=registro_ica_str)
                predio.TiposRegistroICA.set([ica_obj])

            predio.save()

        return instance
