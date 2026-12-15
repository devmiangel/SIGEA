from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from SIGEAsite.filters import filtrar_texto
from SIGEAsite.pagination import respuesta_paginada
from SIGEAsite.permissions import IsInGroup, ROLES_STAFF, usuario_en_grupo

from Usuarios.models import Administradores, Funcionarios, Productores, Usuario

from ..models import Solicitudes, Visitas, TiposVisitas, InfoVisita, Calificaciones
from ..serializers import SolicitudesSerializer, VisitasSerializer
from .consultas import (
    ERROR_PRODUCTOR_INACTIVO, MOTIVO_CARACTERIZACION, VISITAS_RELACIONADAS, filtrar_rango_fechas,
    motivo_solicitud_para_up, productor_inactivo,
)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def crear_solicitud(request):
    from UPs.models import UP

    data = request.data
    observacion = data.get('observacion')
    direccion = data.get('direccion')
    up_id = data.get('up_id')
    motivo_id = data.get('motivo_id')

    if not observacion:
        return Response({'error': 'La observación es requerida'}, status=400)

    if not direccion or not str(direccion).strip():
        return Response({'error': 'La dirección es requerida'}, status=400)

    # Permite que un funcionario/administrador cree la solicitud a nombre del
    # productor (usuario_id), igual que lo hace el productor en su módulo.
    usuario = request.user
    if usuario_id := data.get('usuario_id'):
        # Solo funcionarios/administradores pueden crear a nombre de otro usuario.
        if str(usuario_id) != str(request.user.id) and not usuario_en_grupo(request.user, *ROLES_STAFF):
            return Response({'error': 'No puede crear solicitudes a nombre de otro usuario'}, status=403)
        usuario = get_object_or_404(Usuario, id=usuario_id)

    if productor_inactivo(usuario):
        return Response({'error': ERROR_PRODUCTOR_INACTIVO}, status=400)

    up = None
    if up_id:
        up = get_object_or_404(UP, id=up_id)
        # La UP debe ser del productor a cuyo nombre se crea la solicitud.
        if up.Productor.usuario_id != usuario.id:
            return Response({'error': 'La UP no pertenece al productor de la solicitud'}, status=400)

    # Para el productor/usuario el motivo lo decide el servidor: sin UP es
    # Caracterización; con UP solo se permite si ya fue validada (Aceptada ->
    # Visita, Rechazada -> Caracterización). El staff conserva el motivo enviado.
    if not usuario_en_grupo(request.user, *ROLES_STAFF):
        if up is None:
            motivo_id = MOTIVO_CARACTERIZACION
        else:
            motivo_id, error = motivo_solicitud_para_up(up)
            if error:
                return Response({'error': error}, status=400)

    solicitud = Solicitudes.objects.create(
        UP=up,
        MotivoSolicitud_id=motivo_id or 2,
        Observacion=observacion,
        Direccion=str(direccion).strip(),
        Estado_id=1,
        Usuario=usuario
    )

    Productores.objects.get_or_create(
        usuario=usuario,
        defaults={'Estado': True}
    )

    serializer = SolicitudesSerializer(solicitud)
    return Response(serializer.data, status=201)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def crear_orden_visita(request):
    from UPs.models import UP

    funcionario = getattr(request.user, 'funcionarios', None)
    if not funcionario:
        return Response({'error': 'El usuario autenticado no es un funcionario'}, status=403)

    data = request.data
    usuario_id = data.get('usuario_id')
    up_id = data.get('up_id')
    tipo_visita_id = data.get('tipo_visita_id')
    fecha_visita = data.get('fecha_visita')
    ubicacion = data.get('ubicacion')
    direccion = data.get('direccion')
    observacion = data.get('observacion')

    errores = {}
    if not usuario_id:
        errores['usuario_id'] = 'El productor o usuario es requerido'
    if not tipo_visita_id:
        errores['tipo_visita_id'] = 'El tipo de visita es requerido'
    if not fecha_visita:
        errores['fecha_visita'] = 'La fecha y hora de la visita es requerida'
    if not direccion or not str(direccion).strip():
        errores['direccion'] = 'La dirección es requerida'
    if not observacion or not str(observacion).strip():
        errores['observacion'] = 'La descripción es requerida'

    if errores:
        return Response({'error': 'Complete todos los campos', 'campos': errores}, status=400)

    usuario = get_object_or_404(Usuario, id=usuario_id)
    if productor_inactivo(usuario):
        return Response({'error': ERROR_PRODUCTOR_INACTIVO}, status=400)
    tipo_visita = get_object_or_404(TiposVisitas, id=tipo_visita_id)

    up = None
    if up_id:
        up = get_object_or_404(UP, id=up_id)

    # Si se establece una UP activa el motivo es "Visita", de lo contrario es
    # "Caracterización" (aún no hay una UP a la que visitar).
    motivo_id = 1 if up else 2

    solicitud = Solicitudes.objects.create(
        UP=up,
        MotivoSolicitud_id=motivo_id,
        Observacion=str(observacion).strip(),
        Direccion=str(direccion).strip(),
        Estado_id=2,
        Usuario=usuario,
    )

    visita = Visitas.objects.create(
        Solicitud=solicitud,
        Funcionario=funcionario,
        Administrador=None,
        TipoVisita=tipo_visita,
        FechaYHoraVisita=fecha_visita,
        Ubicacion=str(ubicacion).strip() if ubicacion and str(ubicacion).strip() else None,
    )

    serializer = VisitasSerializer(visita)
    return Response(serializer.data, status=201)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsInGroup(*ROLES_STAFF)])
def reagendar_solicitud(request, solicitud_id):
    solicitud = get_object_or_404(Solicitudes, id=solicitud_id)

    if solicitud.Estado_id not in (1, 2):
        return Response({'error': 'La solicitud no está en un estado que permita reagendar'}, status=400)

    motivo = request.data.get('motivo_reagendamiento')
    if not motivo or not str(motivo).strip():
        return Response({'error': 'El motivo del reagendamiento es requerido'}, status=400)

    motivo = str(motivo).strip()
    novedad_actual = (solicitud.novedad or '').strip()
    nueva_novedad = f"{novedad_actual} - {motivo}" if novedad_actual else motivo

    if len(nueva_novedad) > 255:
        return Response({'error': 'La novedad no puede superar los 255 caracteres'}, status=400)

    solicitud.novedad = nueva_novedad
    solicitud.Estado_id = 4
    solicitud.save(update_fields=['Estado', 'novedad'])

    serializer = SolicitudesSerializer(solicitud)
    return Response(serializer.data, status=200)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def atender_solicitud(request, solicitud_id):
    solicitud = get_object_or_404(Solicitudes, id=solicitud_id)

    if solicitud.Estado_id not in (1, 4):
        return Response({'error': 'La solicitud no está en estado En Proceso ni Reagendado'}, status=400)

    data = request.data
    fecha_visita = data.get('fecha_visita')
    ubicacion = data.get('ubicacion')
    funcionario_id = data.get('funcionario_id')
    tipo_visita_id = data.get('tipo_visita_id')
    novedad = data.get('novedad')

    errores = {}
    if not fecha_visita:
        errores['fecha_visita'] = 'La fecha y hora de la visita es requerida'
    if not ubicacion or not str(ubicacion).strip():
        errores['ubicacion'] = 'La ubicación es requerida'
    if not funcionario_id:
        errores['funcionario_id'] = 'El funcionario es requerido'
    if not tipo_visita_id:
        errores['tipo_visita_id'] = 'El tipo de visita es requerido'

    if errores:
        return Response({'error': 'Complete todos los campos', 'campos': errores}, status=400)

    administrador = get_object_or_404(Administradores, usuario=request.user)
    funcionario = get_object_or_404(Funcionarios, id=funcionario_id)
    tipo_visita = get_object_or_404(TiposVisitas, id=tipo_visita_id)

    es_reagendamiento = solicitud.Estado_id == 4
    visita = (
        Visitas.objects.filter(Solicitud=solicitud).order_by('-id').first()
        if es_reagendamiento else None
    )

    if visita is not None:
        visita.Funcionario = funcionario
        visita.Administrador = administrador
        visita.TipoVisita = tipo_visita
        visita.FechaYHoraVisita = fecha_visita
        visita.Ubicacion = str(ubicacion).strip()
        visita.estado = False
        visita.save()
    else:
        visita = Visitas.objects.create(
            Solicitud=solicitud,
            Funcionario=funcionario,
            Administrador=administrador,
            TipoVisita=tipo_visita,
            FechaYHoraVisita=fecha_visita,
            Ubicacion=str(ubicacion).strip(),
        )

    solicitud.Estado_id = 2
    solicitud.novedad = novedad if novedad and str(novedad).strip() else None
    solicitud.save(update_fields=['Estado', 'novedad'])

    serializer = VisitasSerializer(visita)
    return Response(serializer.data, status=200)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsInGroup(*ROLES_STAFF)])
def rechazar_solicitud(request, solicitud_id):
    solicitud = get_object_or_404(Solicitudes, id=solicitud_id)

    if solicitud.Estado_id not in (1, 4):
        return Response({'error': 'La solicitud no está en estado En Proceso ni Reagendado'}, status=400)

    novedad = request.data.get('novedad')

    solicitud.Estado_id = 3
    solicitud.novedad = novedad if novedad and str(novedad).strip() else None
    solicitud.save(update_fields=['Estado', 'novedad'])

    serializer = SolicitudesSerializer(solicitud)
    return Response(serializer.data, status=200)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, IsInGroup(*ROLES_STAFF)])
def info_visita_observaciones(request, visita_id):
    visita = get_object_or_404(Visitas, id=visita_id)
    info = InfoVisita.objects.filter(Visita=visita).first()

    if request.method == 'GET':
        return Response({'ObservacionVisita': info.ObservacionVisita if info else ''})

    observacion = str(
        request.data.get('ObservacionVisita')
        or request.data.get('observaciones')
        or ''
    )

    if info is None:
        calificacion, _ = Calificaciones.objects.get_or_create(Calificacion='Sin calificación')
        info = InfoVisita.objects.create(
            Visita=visita,
            Calificacion=calificacion,
            ObservacionVisita=observacion,
            AccionSeguimiento='',
            DiagnosticoPresuntivo='',
            Acciones='',
            HoraInicio=visita.FechaYHoraVisita,
            HoraSalida=visita.FechaYHoraVisita,
        )
    else:
        info.ObservacionVisita = observacion
        info.save(update_fields=['ObservacionVisita'])

    return Response({'ObservacionVisita': info.ObservacionVisita})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def mis_visitas(request):
    funcionario = getattr(request.user, 'funcionarios', None)
    params = request.query_params
    visitas = (
        Visitas.objects
        .select_related(*VISITAS_RELACIONADAS)
        .exclude(Solicitud__Estado_id=4)
    )
    if funcionario is not None:
        visitas = visitas.filter(Funcionario=funcionario)
    else:
        # Productores/usuarios: las visitas de sus propias solicitudes.
        visitas = visitas.filter(Solicitud__Usuario=request.user)
    visitas = filtrar_rango_fechas(visitas, params)
    # Buscador del historial de visitas (productor, documento, UP, predio, tipo...).
    visitas = filtrar_texto(
        visitas,
        params.get('search'),
        [
            'Solicitud__Usuario__persona__primer_nombre',
            'Solicitud__Usuario__persona__segundo_nombre',
            'Solicitud__Usuario__persona__primer_apellido',
            'Solicitud__Usuario__persona__segundo_apellido',
            'Solicitud__Usuario__persona__numero_documento',
            'Solicitud__Usuario__email',
            'Solicitud__UP__RUEA',
            'Solicitud__UP__Predio__NombrePredio',
            'TipoVisita__TipoVisita',
            'Ubicacion',
            'Solicitud__Observacion',
        ],
    )

    # Pendientes: la más próxima primero. Realizadas: la más reciente primero.
    estado = params.get('estado')
    if estado == 'pendientes':
        visitas = visitas.filter(estado=False).order_by('FechaYHoraVisita', 'id')
    elif estado == 'realizadas':
        visitas = visitas.filter(estado=True).order_by('-FechaYHoraVisita', '-id')
    else:
        visitas = visitas.order_by('FechaYHoraVisita', 'id')

    # Siempre paginado (sin ?page= las páginas son de 200); el calendario recibe el
    # rango completo porque api.js recorre las páginas.
    return respuesta_paginada(request, visitas, VisitasSerializer)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def mis_ordenes(request):
    funcionario = getattr(request.user, 'funcionarios', None)
    if not funcionario:
        return Response({'error': 'El usuario autenticado no es un funcionario'}, status=403)

    visitas = (
        Visitas.objects
        .select_related(*VISITAS_RELACIONADAS)
        .filter(Funcionario=funcionario, Administrador__isnull=True)
        .order_by('-FechaYHoraVisita', '-id')
    )
    return respuesta_paginada(request, visitas, VisitasSerializer)
