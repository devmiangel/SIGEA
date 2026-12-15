import { useState, useMemo, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import TabList from "../../../../components/TabList/TabList"
import { Header } from "../../../../components/Tettles-Buttons/Title"
import AgricultureIcon from '@mui/icons-material/Agriculture'
import UserRequest from "../../../../components/UserRequest/UserRequest"
import UPPReviewCard from "../../../../components/UPPReviewCard/UPPReviewCard"
import Swal from 'sweetalert2'
import { getMisUPs } from "../../../../services/upsService"
import { useCurrentDataUser } from "../../../../hooks/currentUserHook"
import { useSolicitudes } from "../../../../hooks/useSolicitudes"
import { useMisVisitas } from "../../../../hooks/useMisVisitas"
import { generarInformeVisita } from "../../../../services/documentosService"
import { descargarBlob } from "../../../../utils/downloadBlob"
import { formatFecha } from "../../../../utils/dateHelpers"
import PaginationBar from "../../../../components/PaginationBar/PaginationBar"
import { abrirModalNuevaSolicitud } from "../../../../components/AgroModals/NuevaSolicitudModal"
import { mostrarInfoSolicitud } from "../../../../components/AgroModals/AlertRequestInfoModal"
import { AGRO_COLORS } from "../../../../utils/agroConstants"
import { useCargarAlMontar } from '../../../../hooks/useCargarAlMontar'

export default function ProductorView(){
    const navigate = useNavigate()
    const { user } = useCurrentDataUser()
    const { solicitudes, loading, crear } = useSolicitudes(user)
    const {
        visitas, count: countVisitas, page, setPage, pageSize,
        loading: loadingVisitas, error: errorVisitas,
    } = useMisVisitas({ estado: 'realizadas' })
    const [activeTab, setActiveTab] = useState('Mis UPs')
    const [ups, setUps] = useState([])
    const [loadingUps, setLoadingUps] = useState(true)
    const [descargandoId, setDescargandoId] = useState(null)

    const cargarUps = useCallback(async () => {
        setLoadingUps(true)
        try {
            const data = await getMisUPs()
            setUps(data)
        } catch {
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar tus unidades productivas.',
                confirmButtonColor: AGRO_COLORS.primary
            })
        } finally {
            setLoadingUps(false)
        }
    }, [])

    useCargarAlMontar(cargarUps)

    const handleAgregarUnidad = async () => {
        try {
            const ups = await getMisUPs()
            const result = await abrirModalNuevaSolicitud(ups)

            if (result.isConfirmed) {
                const res = await crear(result.value)
                if (res.ok) {
                    Swal.fire({
                        icon: 'success',
                        title: 'Solicitud creada',
                        text: 'Tu solicitud ha sido enviada correctamente.',
                        confirmButtonColor: AGRO_COLORS.primary,
                        timer: 2000,
                        timerProgressBar: true
                    })
                } else {
                    Swal.fire({
                        icon: 'error',
                        title: 'Error',
                        text: res.error?.response?.data?.error || 'No se pudo crear la solicitud. Intenta de nuevo.',
                        confirmButtonColor: AGRO_COLORS.primary
                    })
                }
            }
        } catch {
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudo crear la solicitud. Intenta de nuevo.',
                confirmButtonColor: AGRO_COLORS.primary
            })
        }
    }

    const handleDescargarInforme = async (visita) => {
        if (!visita?.id || descargandoId) return
        setDescargandoId(visita.id)
        try {
            const { blob, nombreArchivo } = await generarInformeVisita(visita.id)
            descargarBlob(blob, nombreArchivo)
        } catch {
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudo generar el informe. Intenta de nuevo.',
                confirmButtonColor: AGRO_COLORS.primary
            })
        } finally {
            setDescargandoId(null)
        }
    }

    const contentTabs = useMemo(() => [
        { id: 1, title: 'Mis UPs', content: ups },
        { id: 2, title: 'Solicitudes', content: solicitudes },
        { id: 3, title: 'Historial de visitas', content: visitas }
    ], [ups, solicitudes, visitas])

    const currentContent = contentTabs.find(t => t.title === activeTab)?.content

    return (
        <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 px-3 py-4 sm:gap-5 sm:px-5 sm:py-6">
            <Header
                componentLogo={<AgricultureIcon sx={{ fontSize: 40, color: 'ActiveCaption' }} />}
                headerText={'Mis Unidades Productivas'}
                message={'Gestiona tus unidades productivas registradas y en proceso de aprobación.'}
                colorLogo={'#3e9a8a'}
                firstButton={
                    <button
                        onClick={handleAgregarUnidad}
                        className="w-full shrink-0 rounded-xl bg-[#005C39] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-[#004d2f] sm:w-auto"
                    >
                        Generar solicitud
                    </button>
                }
            />

            <section className="min-h-[60vh] rounded-2xl border border-gray-200 bg-white p-3 shadow-sm sm:p-5">
                <div className="-mx-1 overflow-x-auto px-1 pb-1">
                    <TabList
                        categories={contentTabs.map(t => t.title)}
                        active={activeTab}
                        onChange={setActiveTab}
                    />
                </div>
                <div className="mt-4 sm:mt-6">
                    {activeTab === 'Mis UPs' ? (
                        loadingUps ? (
                            <p className="py-8 text-center text-sm text-gray-500">Cargando unidades productivas...</p>
                        ) : currentContent.length === 0 ? (
                            <p className="rounded-xl border border-dashed border-gray-300 bg-[#f4f9f7] py-8 text-center text-sm text-gray-500">
                                No tienes unidades productivas registradas.
                            </p>
                        ) : (
                            <div className="grid grid-cols-1 gap-3">
                                {currentContent.map((up) => (
                                    <UPPReviewCard
                                        key={up.id}
                                        up={up}
                                        onClick={() => navigate(`/usuario/extension_agropecuaria/up/${up.id}`)}
                                    />
                                ))}
                            </div>
                        )
                    ) : activeTab === 'Solicitudes' ? (
                        loading ? (
                            <p className="py-8 text-center text-sm text-gray-500">Cargando solicitudes...</p>
                        ) : currentContent.length === 0 ? (
                            <p className="rounded-xl border border-dashed border-gray-300 bg-[#f4f9f7] py-8 text-center text-sm text-gray-500">
                                No tienes solicitudes registradas.
                            </p>
                        ) : (
                            <div className="grid grid-cols-1 gap-3">
                                {currentContent.map((s, i) => (
                                    <UserRequest
                                        key={s.id}
                                        numero={i + 1}
                                        solicitud={s}
                                        onClick={() => mostrarInfoSolicitud(s, i + 1, user)}
                                    />
                                ))}
                            </div>
                        )
                    ) : (
                        loadingVisitas ? (
                            <p className="py-8 text-center text-sm text-gray-500">Cargando visitas...</p>
                        ) : errorVisitas ? (
                            <p className="py-8 text-center text-sm text-red-600">No se pudieron cargar tus visitas. Intenta de nuevo.</p>
                        ) : countVisitas === 0 ? (
                            <p className="rounded-xl border border-dashed border-gray-300 bg-[#f4f9f7] py-8 text-center text-sm text-gray-500">
                                Aún no tienes visitas realizadas.
                            </p>
                        ) : (
                            <>
                                <div className="flex flex-col gap-3">
                                    {visitas.map((v) => (
                                        <div
                                            key={v.id}
                                            className="flex flex-col gap-3 rounded-xl border border-gray-200 bg-white p-4 sm:flex-row sm:items-center sm:justify-between"
                                        >
                                            <div className="min-w-0">
                                                <div className="flex flex-wrap items-center gap-2">
                                                    <p className="text-sm font-semibold text-gray-900">
                                                        {v.tipo_visita_label ?? 'Visita'} · {formatFecha(v.FechaYHoraVisita)}
                                                    </p>
                                                    <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-green-700">
                                                        Realizada
                                                    </span>
                                                </div>
                                                <p className="mt-1 text-xs text-gray-500">
                                                    Predio: {v.solicitud_info?.predio ?? '—'}
                                                    {v.solicitud_info?.ruea ? ` · RUEA ${v.solicitud_info.ruea}` : ''}
                                                    {' · '}Funcionario: {v.funcionario_info?.nombre ?? '—'}
                                                </p>
                                            </div>
                                            <button
                                                type="button"
                                                onClick={() => handleDescargarInforme(v)}
                                                disabled={descargandoId === v.id}
                                                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-[#015d3b] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#004d2f] disabled:cursor-not-allowed disabled:opacity-50"
                                            >
                                                {descargandoId === v.id ? 'Generando...' : 'Descargar informe'}
                                            </button>
                                        </div>
                                    ))}
                                </div>
                                <PaginationBar
                                    page={page}
                                    count={countVisitas}
                                    pageSize={pageSize}
                                    onPageChange={setPage}
                                    loading={loadingVisitas}
                                />
                            </>
                        )
                    )}
                </div>
            </section>
        </div>
    )
}
