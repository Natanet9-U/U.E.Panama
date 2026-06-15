# FLUJO COMPLETO DEL DIRECTOR

**Versión:** 1.0 — Basada en el flujo real del sistema Unidad Educativa Panama

---

## LEYENDA DE ANÁLISIS

| Símbolo | Significado |
|---------|------------|
| ✅ **EXISTE** | Funcionalidad implementada y funcionando |
| ⚠️ **PARCIAL** | Existe pero incompleto o con diferencias |
| ❌ **FALTA** | No implementado |
| 🐛 **BUG** | Implementado pero con error conocido |

---

## FASE 1 — INICIO DE GESTIÓN

### 1.1 Primer ingreso al sistema

**El director entra al sistema con sus credenciales. La pantalla principal le muestra un dashboard con el estado general:**

- **Qué periodos existen** — ✅ `GET /dashboard/` → `periodo_activo` contiene el periodo activo actual (id, nombre, gestion, fechas). También se lista en `PeriodosPage` del frontend.
- **Cuáles están activos** — ✅ `estado='activo'` en el modelo Periodos. Un solo activo por gestión gracias al índice parcial `un_periodo_activo_por_gestion`.
- **Cuáles cerrados** — ✅ `estado='cerrado'`.
- **Resumen de la institución (cantidad de estudiantes, docentes, cursos)** — ✅ `GET /dashboard/` → `stats` contiene `total_estudiantes`, `total_docentes`, `total_asignaciones`, `periodos_activos`. Datos calculados con SQL directo.

**⚠️ Si es inicio de año, el sistema le muestra una alerta visible indicando que no hay periodos configurados:**
- **PARCIAL**: El dashboard muestra `periodo_activo = null` si no hay periodo activo, y `stats.periodos_activos = 0`. Pero **NO** hay una alerta visual prominente tipo banner. El frontend actual muestra "Cargando..." o datos vacíos.
- **FALTA**: Alerta temprana que guíe al director a crear periodos.

### 1.2 Configurar los periodos del año

**El director va al módulo de Periodos y crea los tres trimestres del año:**

- ✅ **Crear periodos**: `POST /periodos/` con `accion=crear`. Solo el director puede crear (`puede_habilitar_periodo`).
- ✅ **Campos**: nombre, numero, gestion, fecha_inicio, fecha_fin.
- ✅ **Estado inicial**: Todos se crean con `estado='pendiente'`.
- ✅ **Sin duplicados**: `unique_together = ('numero', 'gestion')` — no permite dos trimestres 1 en la misma gestión.
- ❌ **Validación de fechas**: El modelo tiene CHECK constraint `periodo_fecha_valida` en BD pero el servicio `crear()` **no valida** que las fechas no se superpongan entre periodos de la misma gestión. Podrías crear Trim1 (Ene-Mar) y Trim2 (Feb-May) con fechas solapadas.

**⚠️ El sistema no permite que haya dos periodos activos al mismo tiempo:**
- ✅ A nivel DB: índice parcial `un_periodo_activo_por_gestion` sobre `(gestion) WHERE estado='activo'`.
- ✅ A nivel servicio: `habilitar()` desactiva primero cualquier otro activo de la misma gestión.
- ❌ **A nivel frontend**: `PeriodosPage` permite ver todos los periodos. No hay indicación visual de que solo uno puede estar activo.

### 1.3 Verificar que la secretaria haya configurado la estructura

**El director verifica (solo lectura) que estén listos:**

| Ítem | Estado | Detalle |
|------|--------|---------|
| Grados y paralelos cargados | ✅ | `GET /catalogos/grados/`, `GET /catalogos/paralelos/` |
| Docentes asignados a materias y cursos | ✅ | `GET /courses/` con `asignacion_ids` |
| Estudiantes inscritos | ✅ | `GET /students/` o dashboard `stats.total_estudiantes` |
| Dimensiones de evaluación con puntajes | ✅ | `GET /dimensiones/`, `GET /dimensiones/config/` |

- ⚠️ El dashboard del director **no incluye una sección "checklist de inicio"** que muestre si cada área está completa. Debe navegar manualmente a cada módulo.

---

## FASE 2 — ACTIVACIÓN DEL PRIMER TRIMESTRE

### 2.1 Activar el periodo cuando llega la fecha

**El director activa el periodo — flujo completo:**

1. ✅ `POST /periodos/` con `accion=habilitar` y `periodo_id`.
2. ✅ Solo director (`puede_habilitar_periodo`).
3. ✅ Sistema registra `habilitado_por` (usuario) y `habilitado_en` (timestamp automático).
4. ✅ Estado cambia de `'pendiente'` a `'activo'`.
5. ✅ Si hay otro periodo activo en la misma gestión, lo desactiva automáticamente a `'pendiente'`.
6. ✅ Si el periodo ya fue cerrado, `habilitar()` falla porque verifica `periodo.estado != 'pendiente'`.

**⚠️ A partir de este momento los docentes pueden empezar a registrar actividades y notas:**
- ✅ Docente puede crear actividades (`puede_editar_notas_libremente`).
- ✅ Docente puede registrar notas (`guardar_notas_actividad`).
- ✅ Docente puede marcar asistencia (`marcar_asistencias` para fecha actual).

**⚠️ El sistema muestra el periodo activo de forma prominente en el dashboard de todos los usuarios:**
- ✅ `GET /dashboard/` devuelve `periodo_activo` en todas las secciones de dashboard.
- ⚠️ **Frontend**: No se ha verificado si el frontend muestra el periodo activo de forma prominente.

**❌ Si el director intenta activar un segundo periodo mientras hay uno activo:**
- ✅ Backend lo maneja: desactiva el anterior automáticamente.
- ❌ **Frontend**: No hay confirmación tipo "Esto desactivará el periodo actual. ¿Continuar?".

### 2.2 Lo que el director puede ver durante el trimestre activo

**Panel de actividad docente:**
- ❌ **FALTA**: No existe un endpoint específico que devuelva "lista de docentes + su asignación + fecha del último registro de nota". El dashboard tiene `alertas` que cuenta docentes sin notas, pero no muestra la última actividad de cada uno.
- ⚠️ **PARCIAL**: Se puede obtener navegando manualmente: `GET /audit/?tabla=actividad_notas` para filtrar por docente, pero no hay una vista consolidada.

**Historial de cambios:**
- ✅ `GET /audit/` — listado paginado con filtros por `tabla`, `registro_id`, `accion`.
- ✅ `GET /audit/` con `tabla=actividad_notas` y `registro_id=<nota_id>` — historial completo de cambios de una nota (valor_anterior → valor_nuevo).
- ✅ `GET /audit/?tabla=actividad_notas&usuario_id=<docente_id>` — todas las modificaciones de un docente.
- ❌ **FALTA**: No hay un endpoint que agregue "docente registró X notas en Y días" para detectar lotes masivos.

**Resumen de asistencias:**
- ⚠️ **PARCIAL**: Existe `GET /attendance/admin/` para vista global de asistencias. Existe `asistencia_semanal` en el dashboard del director (últimos 7 días). Pero **no hay** resumen por curso con filtro por semana o rango de fechas en un solo endpoint.

**Estado de licencias:**
- ✅ `GET /dashboard/` → `licencias_pendientes` (conteo).
- ✅ `GET /licencias/?estado=pendiente` — listado completo.

---

## FASE 3 — SEGUIMIENTO DURANTE EL TRIMESTRE

### 3.1 Revisión periódica del historial docente

**El director selecciona un docente y ve su línea de tiempo de actividad:**

- ❌ **FALTA**: No existe endpoint que devuelva "docente X: timeline de actividades registradas con fechas". El audit_log tiene los datos pero no hay agregación por docente.
- ⚠️ **PARCIAL**: Se puede obtener de forma manual consultando `GET /audit/?tabla=actividades&usuario_id=X` pero es engorroso.
- ❌ **FALTA**: No hay alerta automática para "docente sin registrar por más de N días".

**❌ Notificaciones automáticas al docente:** No existe sistema de notificaciones (ni email, ni push, ni in-app).

### 3.2 Responder requerimientos de la distrital

**Reporte semanal de asistencias en Excel:**

- ❌ **FALTA**: No existe un endpoint `/reports/attendance/` que genere Excel de asistencias por semana/curso.
- ✅ **PARCIAL**: Existe `GET /reports/download/` que descarga Excel de notas por `docente_asignacion_id`. No es lo mismo.

### 3.3 Revisar cambios de notas

**El director ve exactamente qué cambió:**

- ✅ `GET /audit/?tabla=actividad_notas&registro_id=<id>` devuelve historial con valor_anterior, valor_nuevo, usuario, fecha.
- ✅ `GET /reports/audit-summary/` — resumen agregado por usuario.
- ❌ **FALTA**: Vista específica "Cambios de notas del periodo X" que filtre por todas las notas del periodo activo.

---

## FASE 4 — CIERRE DEL TRIMESTRE

### 4.1 Verificar que todos los docentes completaron sus notas

- ✅ `GET /dashboard/` del director devuelve `alertas`: "X docentes aun no registran notas en el periodo activo".
- ✅ `GET /dashboard/` de la secretaria devuelve `cierres_pendientes`: docentes que no han cerrado su periodo.
- ❌ **FALTA**: Vista específica "Estado de notas por docente" que muestre qué asignaciones tienen notas completas vs incompletas.

### 4.2 Cerrar el periodo

**⚠️ EL DIRECTOR NO CIERRA EL PERIODO — LO HACE LA SECRETARIA:**
- ✅ `POST /periodos/` con `accion=cerrar` — solo `puede_cerrar_periodo` que es **secretaria exclusivamente**.
- ⚠️ **Según el flujo del usuario**, el director "cierra el periodo completo". Pero el sistema actual solo permite cerrar a la secretaria. **Posible discrepancia**: quizás el director debería poder cerrar, o el "cierre" del que habla es verificar que la secretaria lo haga.
- ✅ **Validación de cierre**: Antes de cerrar, verifica que TODAS las actividades del periodo tengan al menos una nota. Si falta alguna, rechaza con lista detallada.

### 4.3 Exportar resumen final del trimestre

- ✅ `GET /reports/download/?docente_asignacion_id=X&periodo_id=Y&formato=xlsx` — Excel por asignación.
- ✅ `GET /reports/download/?docente_asignacion_id=X&periodo_id=Y&formato=docx` — Word por asignación.
- ✅ `GET /report-card/download/?estudiante_id=X&gestion=2026` — PDF boletín por estudiante.
- ❌ **FALTA**: "Boletín centralizado de notas de TODOS los cursos para ese trimestre" — no existe exportación masiva.

---

## FASE 5 — REAPERTURA DE PERIODO

### 5.1 y 5.2 Reapertura (caso excepcional)

**⚠️ A NIVEL DE PERIODO — NO EXISTE:**
- ❌ **FALTA**: `PeriodoService.reabrir()` no existe. No se puede cambiar un periodo de `'cerrado'` a `'activo'` nuevamente.
- ⚠️ **Existe a nivel de docente**: `CierreService.reabrir_docente()` permite al director reabrir el cierre de un docente específico, pero el periodo sigue en estado `'cerrado'`.
- ❌ **FALTA**: Registro obligatorio de motivo para reapertura (el `reabrir_docente` actual abre sin exigir motivo — solo registra quién y cuándo).

---

## FASE 6 — TRANSICIÓN AL SIGUIENTE TRIMESTRE

### 6.1 Activar el segundo trimestre

- ✅ Mismo flujo que Fase 2. Director `habilitar()` el segundo periodo.
- ✅ Desactiva automáticamente el primero (si sigue activo — aunque debería estar cerrado).
- ⚠️ **NOTA**: El sistema actual no FUERZA que el periodo anterior esté cerrado antes de activar el siguiente. El director podría activar el Trim2 mientras el Trim1 sigue activo.

### 6.2 Persistencia entre trimestres

- ✅ Estudiantes, docentes, asignaciones, configuración de dimensiones no cambian entre trimestres.
- ✅ Los datos son por `gestion` y las relaciones usan ese campo.

---

## FASE 7 — FIN DE GESTIÓN

### 7.1 Cerrar el tercer trimestre

- ❌ **FALTA**: No existe el concepto de "gestión finalizada". No hay campo `gestion.activa` ni marca de cierre de año.
- ❌ **FALTA**: Una vez cerrado el tercer trimestre, los datos deberían pasar a solo lectura permanente. Actualmente se podrían reabrir docentes individualmente sin límite.

### 7.2 Reportes de cierre de año

| Reporte | Estado | Notas |
|---------|--------|-------|
| Notas finales por materia y trimestre | ✅ PARCIAL | Existe por estudiante (`/report-card/`) pero no masivo |
| Resumen de asistencias del año completo | ❌ FALTA | No existe reporte de asistencias agregado |
| Historial de cambios del año para auditoría | ✅ | `/audit/` con filtros |
| Listado de estudiantes con más ausencias | ❌ FALTA | No existe |

### 7.3 Inicio de siguiente gestión

- ❌ **FALTA**: No hay proceso de "archivar gestión anterior y preparar nueva". Actualmente se crean cursos manualmente con `gestion=2026`, `gestion=2027`, etc.
- ✅ Los datos persisten en BD por gestión, por lo que "archivar" es simplemente filtrar por gestión.

---

## RESUMEN DE ACCIONES DEL DIRECTOR — LO QUE EXISTE VS LO QUE FALTA

### ✅ Lo que ya funciona correctamente

| Acción | Endpoint / Método |
|--------|------------------|
| Ver dashboard con stats, alertas, periodo activo | `GET /dashboard/` |
| Crear periodos | `POST /periodos/` con `accion=crear` |
| Activar periodo | `POST /periodos/` con `accion=habilitar` |
| Ver detalle de periodo | `GET /periodos/<id>/` |
| Actualizar periodo | `PUT /periodos/<id>/` |
| Eliminar periodo (soft) | `DELETE /periodos/<id>/` |
| Ver historial completo de cambios de notas | `GET /audit/?tabla=actividad_notas` |
| Ver dashboard con alertas de docentes sin notas | `GET /dashboard/` → `alertas` |
| Ver resumen de asistencias semanal | `GET /dashboard/` → `asistencia_semanal` |
| Ver promedio por asignatura | `GET /dashboard/` → `promedio_por_asignatura` |
| Ver distribución de rendimiento | `GET /dashboard/` → `rendimiento` |
| Ver estudiantes destacados (top 5) | `GET /dashboard/` → `estudiantes_destacados` |
| Descargar notas por asignación en Excel | `GET /reports/download/` con `formato=xlsx` |
| Descargar notas por asignación en Word | `GET /reports/download/` con `formato=docx` |
| Descargar boletín por estudiante en PDF | `GET /report-card/download/` |
| Marcar periodo como enviado al ministerio | `POST /periodos/<id>/marcar-enviado/` |
| Reabrir cierre de docente individual | `POST /cierre/` con `accion=reabrir` |
| Ver/marcar asistencia con motivo | `POST /attendance/` con `motivo` |
| Ver calendario de asistencias | `GET /attendance/calendar/` |
| Ver licencias pendientes | `GET /licencias/?estado=pendiente` |
| Aprobar/rechazar licencias | `POST /licencias/<id>/aprobar/` |

### ⚠️ Lo que existe pero está incompleto

| Acción | Problema |
|--------|----------|
| Alerta de inicio de gestión sin periodos | Dashboard muestra `periodo_activo=null` pero sin guía para crear periodos |
| Detección de docentes inactivos | Dashboard cuenta "docentes sin notas" pero no muestra la última fecha de actividad |
| Reporte semanal de asistencias | Existe `asistencia_semanal` en JSON pero no descargable en Excel |
| Cierre de periodo | Solo la secretaria puede cerrar; el director no tiene esa opción (confirmar si debe tenerla) |

### ❌ Lo que falta completamente

| Acción | Prioridad | Notas |
|--------|-----------|-------|
| **Notificaciones automáticas** a docentes sobre cierre próximo | Alta | No hay sistema de notificaciones (email/push/in-app) |
| Vista consolidada "actividad por docente" con timeline | Alta | No existe endpoint que agregue últimas fechas de registro por docente |
| Alerta de "docente sin registrar por N días" | Alta | Requiere notificaciones + umbral configurable |
| Exportación masiva de notas de todos los cursos | Media | Existe por asignación individual pero no por periodo completo |
| Exportación de asistencias por rango de fechas en Excel | Media | Solicitado por dirección distrital |
| Reapertura de periodo completo (estado cerrado → activo) | Media | Solo existe reapertura por docente |
| Motivo obligatorio en reapertura de docente | Media | Actualmente no guarda motivo |
| Checklist de inicio de gestión (setup completo) | Baja | Guía visual para el director al iniciar el año |
| Validación de no solapamiento de fechas entre periodos | Baja | No hay cruce de fechas entre periodos de la misma gestión |
| Marca de "gestión finalizada" con solo lectura permanente | Baja | No existe concepto de cierre de año fiscal |
| Exportación masiva de boletines | Baja | Solo existe por estudiante individual |
| Forzar cierre de periodo anterior antes de activar siguiente | Baja | Actualmente se puede tener dos activos (el servicio desactiva el anterior automáticamente) |

---

## PROBLEMAS REPORTADOS POR EL USUARIO

### 1. "No se ve el promedio de los estudiantes"

- ✅ El backend SÍ calcula y devuelve `promedio_por_asignatura` en `GET /dashboard/`.
- ⚠️ **Posible causa frontend**: El dashboard del director en frontend puede no estar mostrando esta sección. Revisar `DashboardPage.jsx`.
- ✅ El course detail también devuelve `rendimiento` (promedio general del curso).

### 2. "No se ve segundo en la parte de cursos"

- ⚠️ **Posible causa**: En `CourseDetailPage.jsx` el selector de periodos muestra todos los periodos disponibles de la gestión (Trim1, Trim2, Trim3). El usuario quiere ver solo el periodo activo por defecto. Pero **los periodos pasados del mismo año también deberían ser visibles** (el usuario dijo "solo de esa gestión y de ese curso").

### 3. "En la parte de periodos solo debería aparecer el periodo que estamos"

- ⚠️ La vista `PeriodosPage` muestra TODOS los periodos de todas las gestiones. El usuario quiere filtrado por gestión actual y quizás solo activo.
- ⚠️ `GET /periodos/` acepta `gestion` como filtro opcional. El frontend debería usarlo.

### 4. "No puede registrar ningún periodo" (error de seed_data)

- ✅ **YA RESUELTO** — Bug del índice único `un_periodo_activo_por_gestion`. Fix aplicado en `seed_data.py` (desactivar periodos antes de crear).

---

## MATRIZ DE PERMISOS ACTUAL

| Acción | Director | Secretaria | Docente | Regente | Tutor |
|--------|:--------:|:----------:|:-------:|:-------:|:-----:|
| **Crear periodo** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Activar periodo** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Cerrar periodo** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Reabrir (por docente)** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Reabrir (periodo completo)** | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Crear actividades** | ❌ | ❌ | ✅ | ❌ | ❌ |
| **Editar notas (libre)** | ❌ | ❌ | ✅ | ❌ | ❌ |
| **Editar notas (con motivo)** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Ver todas las notas** | ✅ | ✅ | ❌ | ✅ | ❌ |
| **Marcar asistencia (hoy)** | ❌ | ❌ | ✅ | ❌ | ❌ |
| **Marcar asistencia (cualquier fecha, con motivo)** | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Ver asistencias** | ✅ | ✅ | ✅* | ✅ | ❌ |
| **Gestionar usuarios** | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Gestionar inscripciones** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **Gestionar licencias** | ❌ | ✅ | ❌ | ✅** | ❌ |
| **Aprobar licencias ≤3 días** | ✅ | ✅ | ❌ | ✅ | ❌ |
| **Aprobar licencias >3 días** | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Ver auditoría** | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Exportar reportes** | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Marcar enviado al ministerio** | ✅ | ✅ | ❌ | ❌ | ❌ |

\* Docente solo ve asistencias de sus propios estudiantes.\
\** Regente gestiona licencias pero no las aprueba si >3 días.

---

## PREGUNTAS PARA CONFIRMAR

Antes de continuar con la implementación, necesito confirmar estos puntos para alinear el flujo:

1. **Cierre de periodo**: ¿El director debe poder cerrar el periodo directamente, o solo la secretaria? Actualmente solo la secretaria puede.
2. **Periodo "cerrado vs activo"**: Cuando el director activa el Trim2, ¿el Trim1 debe pasar automáticamente a "cerrado" o puede quedar en "activo"? Actualmente pasa a "pendiente".
3. **Notificaciones**: ¿Cómo deben llegar las notificaciones a los docentes? (Email, in-app, SMS, todos?)
4. **Curso inactivo → nuevo curso**: Cuando un curso se vuelve inactivo, ¿se crea otro con el mismo nombre en la misma gestión? ¿O solo cambia la asignación de docentes/estudiantes?
5. **Promedio de estudiantes**: El backend lo calcula. ¿Dónde exactamente no se ve en el frontend? ¿En el dashboard, en el course detail, o en la lista de cursos?
