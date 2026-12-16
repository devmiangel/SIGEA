from rest_framework import viewsets
from rest_framework.response import Response

from SIGEAsite.permissions import SigeaModelPermissionMixin

from ..models import (
    Sectores, Veredas, TiposTenencias, Seguros, TiposRegistrosICA,
    AccesosCredito, UsosSuelo,
)

from ..serializers import (
    SectoresSerializer,
    VeredasSerializer,
    TiposTenenciasSerializer,
    SegurosSerializer,
    TiposRegistrosICASerializer,
    AccesosCreditoSerializer,
    UsosSueloSerializer,
)

class SectoresViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = Sectores.objects.all()
    serializer_class = SectoresSerializer

class VeredasViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = Veredas.objects.all()
    serializer_class = VeredasSerializer

class TiposTenenciasViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = TiposTenencias.objects.all()
    serializer_class = TiposTenenciasSerializer

class SegurosViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = Seguros.objects.all()
    serializer_class = SegurosSerializer

    def create(self, request, *args, **kwargs):
        nombre = (request.data.get('NombreSeguro') or '').strip()
        if nombre:
            obj = Seguros.objects.filter(NombreSeguro=nombre).first()
            if obj is not None:
                return Response(self.get_serializer(obj).data, status=200)
        return super().create(request, *args, **kwargs)

class TiposRegistrosICAViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = TiposRegistrosICA.objects.all()
    serializer_class = TiposRegistrosICASerializer

    def create(self, request, *args, **kwargs):
        codigo = (request.data.get('CodigoICA') or '').strip()
        if codigo:
            obj = TiposRegistrosICA.objects.filter(CodigoICA=codigo).first()
            if obj is not None:
                return Response(self.get_serializer(obj).data, status=200)
        return super().create(request, *args, **kwargs)

class AccesosCreditoViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = AccesosCredito.objects.all()
    serializer_class = AccesosCreditoSerializer

    def create(self, request, *args, **kwargs):
        nombre = (request.data.get('AccesoCredito') or '').strip()
        if nombre:
            obj = AccesosCredito.objects.filter(AccesoCredito__iexact=nombre).first()
            if obj is not None:
                return Response(self.get_serializer(obj).data, status=200)
        return super().create(request, *args, **kwargs)

class UsosSueloViewSet(SigeaModelPermissionMixin, viewsets.ModelViewSet):
    queryset = UsosSuelo.objects.all()
    serializer_class = UsosSueloSerializer

    def create(self, request, *args, **kwargs):
        nombre = (request.data.get('UsoSuelo') or '').strip()
        if nombre:
            obj = UsosSuelo.objects.filter(UsoSuelo__iexact=nombre).first()
            if obj is not None:
                return Response(self.get_serializer(obj).data, status=200)
        return super().create(request, *args, **kwargs)
