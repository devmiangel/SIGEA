from .catalogs import (
    TipoUPSerializer,
    ActividadUPSerializer,
    UnidadesSerializer,
    AsociatividadesSerializer,
    FuentesAguaSerializer,
    ArchivosUPSerializer,
    DetalleUPSerializer,
    ProductosUPsSerializer,
    ProduccionUPAgricolaSerializer,
    ProduccionUPAgroindustrialSerializer,
    GrupoAnimalSerializer,
    TiposAvesSerializer,
    PropositosSerializer,
    AnimalesSerializer,
    AnimalesUpsSerializer,
    RazasSerializer,
    ProductosApicolasSerializer,
    DetalleBovinosSerializer,
    DetalleAvesSerializer,
    DetallePorcinosSerializer,
    DetalleEquinosSerializer,
    DetalleCaprinosSerializer,
    DetalleOvinosSerializer,
    DetalleConejosSerializer,
    DetalleCuriesSerializer,
    DetallePecesSerializer,
    DetalleApicolasSerializer,
)
from .up import UPSerializer, UP_RELACIONADAS
from .info_personal import InfoPersonalCaracterizacionSerializer
from .info_predio import InfoPredioCaracterizacionSerializer
from .info_up import InfoUPCaracterizacionSerializer
from .info_agricola import InfoProduccionAgricolaSerializer
from .info_agroindustrial import InfoProduccionAgroindustrialSerializer
from .info_animales import InfoProduccionAnimalSerializer
from .info_adicional import InfoAdicionalCaracterizacionSerializer
