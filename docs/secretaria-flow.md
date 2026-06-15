# Flujo de Secretaria — Mapeo vs Estado Actual

> Documento centralizado que enumera lo que existe, lo que falta, y el impacto en el flujo de director.

---

## Convención

| Símbolo | Significado |
|---------|-------------|
| ✅ | Existe completo (backend + frontend) |
| ⚠️ | Existe parcialmente (backend OK, frontend incompleto) |
| ❌ | No existe |

---

## FASE 1 — Preparación antes de clases

### 1.1 Configurar estructura del año académico (Grados)

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| CRUD de grados (nombre, número, nivel) | ⚠️ | ✅ Backend: `CatalogService` via `catalogos/grados/`. ⚠️ Frontend: CRUD existe dentro de `CatalogosPage` (pestaña Grados), pero la ruta `/grados` muestra un resumen read-only de rendimiento (mal nombrada — muestra promedios, no la gestión de grados). |
| CRUD de cursos (grado + paralelo + gestión) | ⚠️ | ✅ Backend: `CatalogService` via `catalogos/cursos/`. ⚠️ Frontend: CRUD existe dentro de `CatalogosPage` (pestaña `Cursos` desde la refactorización). |
| CRUD de niveles | ⚠️ | ✅ Backend: `CatalogService` via `catalogos/niveles/`. ⚠️ Frontend: CRUD existe dentro de `CatalogosPage` (pestaña Niveles). |
| CRUD de paralelos | ⚠️ | ✅ Backend: `CatalogService` via `catalogos/paralelos/`. ⚠️ Frontend: CRUD existe dentro de `CatalogosPage` (pestaña Paralelos). |
| Desactivar grados sin estudiantes | ✅ | `activo` field en modelo Grados. CatalogosPage permite editar. |

**Conclusión:** La secretaria **puede** crear la estructura completa desde `/catalogos`. La página `/grados` está mal nombrada (debería ser algo como "Rendimiento por Grado" o eliminarse del menú). Los grados y cursos se configuran desde Catálogos.

### 1.2 Configurar dimensiones de evaluación

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| CRUD de dimensiones (nombre, orden, puntaje, gestión) | ⚠️ | ✅ Backend: `CatalogService` via `catalogos/dimensiones/`. ⚠️ Frontend: CRUD dentro de `CatalogosPage` (pestaña Dimensiones). |
| Validación suma = 100 | ⚠️ | ❌ No hay validación de suma total en el frontend ni en el backend al crear/actualizar dimensiones. Se valida en `DimensionConfigPeriodo` pero no a nivel de `DimensionesEvaluacion`. |
| Configurar puntajes por periodo (DimensionConfigPeriodo) | ⚠️ | ✅ Backend: `DimensionConfigService` con CRUD via `dimension-config/`. ❌ Frontend: **No existe página** para configurar puntajes de dimensiones por periodo. |

**Conclusión:** La secretaria puede crear dimensiones desde Catálogos, pero **no hay validación de suma 100** y **no hay UI para asignar puntajes por periodo** (DimensionConfigPeriodo). El backend soporta ambas, falta frontend.

### 1.3 Registrar o actualizar docentes

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| CRUD de docentes (usuario + perfil) | ✅ | `DocentesPage` con crear, editar, habilitar/deshabilitar, búsqueda, paginación. Crea usuario y perfil docente. |
| Asignar rol a usuario | ❌ | ❌ `Roles` existe como modelo pero no hay endpoint público ni UI para asignar roles. `DocentesPage` asume rol=docente. No hay forma de crear usuarios con rol=secretaria, regente, etc. |
| Desactivar docente | ✅ | Soft-delete con confirmación modal. |

**Conclusión:** La gestión de docentes funciona, pero **no hay gestión general de usuarios** (solo docentes). No se pueden crear cuentas para secretarias, regentes, tutores u otros roles desde la UI.

### 1.4 Crear asignaciones docente-materia-grado

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| CRUD de asignaciones (docente + curso + área) | ⚠️ | ✅ Backend: `CourseService` via `courses/`. ⚠️ Frontend: Formulario de crear dentro de `CursosPage`, pero **no hay página dedicada** con listado completo, editar y eliminar asignaciones. |
| Validación duplicado docente-grado-área | ✅ | Backend: `unique_together` en modelo `DocenteAsignacion`. |
| Resumen de asignaciones por grado | ⚠️ | `CursosPage` lista cursos con su docente y área. No hay vista agrupada por grado específicamente. |

**Conclusión:** La funcionalidad existe pero está dispersa. Falta una página dedicada de "Asignaciones" con CRUD completo.

### 1.5 Inscribir estudiantes

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Buscar estudiante existente (RUDE/CI) | ✅ | `EnrollmentPage` con búsqueda. |
| Crear estudiante nuevo | ✅ | Formulario completo con todos los campos. |
| Asignar a curso + gestión | ✅ | Inscripción crea `Inscripciones` con curso y gestión. |
| Vincular tutor (buscar o crear) | ✅ | Búsqueda de tutor por CI, creación si no existe, vinculación. |
| Reinscripción (año siguiente) | ✅ | `EnrollmentPage` pestaña "Reinscripción". |
| Listado de inscritos por grado | ❌ | ❌ No hay página que muestre "estudiantes por grado" con filtro exportable. `EstudiantesPage` lista todos con filtros pero no agrupado por grado explícitamente. |

**Conclusión:** La inscripción funciona bien. **Falta un listado exportable de estudiantes por grado.**

---

## FASE 2 — Operación durante el trimestre

### 2.1 Monitoreo del avance de notas

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Dashboard de estado de notas por docente | ❌ | `CalificacionesPage` muestra resúmenes agregados (promedios por materia/estudiante/curso). ❌ **No hay vista** de "qué docentes han registrado notas" ni "qué asignaciones están pendientes". |
| Dashboard de secretaria con KPIs | ⚠️ | `DashboardPage` tiene sección para secretaria pero limitada. Backend: `dashboard_service.py` tiene lógica para secretaria (stats, pending closures). |

**Conclusión:** **Falta una página crítica**: "Estado de Notas" que muestre por docente qué asignaciones tienen actividades registradas, cuáles están completas y cuáles no.

### 2.2 Gestión de usuarios durante el año

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Crear cuenta de usuario general | ❌ | ❌ **No existe página de administración de usuarios.** Solo se pueden crear docentes. |
| Asignar roles | ❌ | ❌ No hay UI para asignar roles. |
| Reemplazar docente por suplente | ❌ | ❌ No hay flujo para copiar asignaciones de un docente a otro. |

**Conclusión:** Falta completamente una página de "Usuarios" con CRUD completo y asignación de roles.

### 2.3 Corrección de notas dentro del periodo abierto

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Interfaz de corrección de notas | ⚠️ | `CourseDetailPage` permite editar notas pero está pensada para docente/director. ❌ No hay página específica para que secretaria busque y corrija una nota. |
| Auditoría de cambios (valor anterior → nuevo) | ✅ | `AuditService.record_nota_change()` y endpoint `actividades/notas/<id>/history/`. |
| Historial de correcciones visible | ❌ | ❌ **No hay página de historial de auditoría** de notas. El dashboard tiene link a `/auditoria` que no existe (redirige a dashboard). |

**Conclusión:** El backend soporta auditoría de notas, pero **falta la página para que la secretaria busque y corrija notas**, y **falta la página de historial de auditoría**.

### 2.4 Gestión de inscripciones durante el año

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Inscribir estudiante nuevo en curso | ✅ | `EnrollmentPage`. |
| Retirar estudiante (cambiar estado) | ⚠️ | ❌ `EstudiantesPage` permite eliminar (soft-delete) pero no tiene estado "retirado". Backend: modelo `Inscripciones.estado` soporta `retirado`. ❌ No hay UI para cambiar estado a retirado. |

**Conclusión:** Inscripción funciona. **Falta opción "Retirar estudiante"** que cambie estado en lugar de eliminar.

### 2.5 Reportes de asistencia para la distrital

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Exportar asistencias por rango de fechas | ❌ | ❌ No hay página que permita filtrar asistencias por fechas y exportar a Excel. Backend: `reports/` exporta notas, no asistencias dedicadas. |

**Conclusión:** ❌ Falta reporte exportable de asistencias.

---

## FASE 3 — Cierre del trimestre

### 3.1 Verificar que todos los docentes completaron sus notas

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Estado de notas por docente/asignación | ❌ | ❌ **No existe esta página.** Es la funcionalidad más crítica faltante para el cierre. |

**Conclusión:** ❌ **Funcionalidad #1 faltante.** Sin esta vista, la secretaria no puede saber qué falta antes del cierre.

### 3.2 Asistir a docentes para completar notas

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Ingresar notas como secretaria | ⚠️ | `CourseDetailPage` existe pero requiere que la secretaria tenga el `docente_asignacion_id`. No hay página pensada para que secretaria gestione notas de cualquier docente. |

**Conclusión:** La secretaria **puede** usar `CourseDetailPage` si tiene el ID de asignación, pero no hay un flujo diseñado para ello.

### 3.3 Cerrar el periodo por grado

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Cerrar notas por grado | ❌ | ❌ **Funcionalidad #2 faltante.** Backend: `CierreService.cerrar_docente()` cierra por `docente_asignacion`. Frontend: `PeriodosPage` solo cierre global. ❌ **No hay página "Cierre por Grado".** |
| Ver estado de cierre por grado | ❌ | ❌ No hay UI para ver qué grados están abiertos/cerrados. |

**Conclusión:** ❌ Falta página de "Cierre de Periodo por Grado" que use `CierreService` y permita cerrar gradualmente.

### 3.4 Imprimir boletín centralizado por curso

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Exportar boletín por curso (Excel) | ⚠️ | `ReportesPage` exporta notas por asignación (un docente-área). ❌ **No hay exportación de "boletín consolidado del curso"** con todas las materias. |
| Exportar boletín individual | ✅ | `ReportCardPage` descarga DOCX por estudiante. |

**Conclusión:** ⚠️ `ReportesPage` exporta por asignación. Falta consolidado por curso con todas las materias.

### 3.5 Marcar periodo como enviado al ministerio

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Marcar periodo como enviado | ✅ | `PeriodosPage` botón "Marcar enviado". |

---

## FASE 4 — Operaciones administrativas continuas

### 4.1 Gestión de permisos y licencias

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Ver licencias | ✅ | `LicenciasPage` con filtros. |
| Corregir inconsistencias | ⚠️ | Backend tiene PUT `licencias/<id>/`. Frontend no tiene edición inline. |

### 4.2 Reportes a pedido de la directora

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Exportar notas a Excel | ✅ | `ReportesPage` con descarga XLSX. |
| Exportar historial de cambios | ❌ | ❌ No hay página de auditoría. |

### 4.3 Mantenimiento de datos maestros

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| CRUD de áreas | ✅ | `CatalogosPage` (pestaña Áreas). |
| CRUD de dimensiones | ✅ | `CatalogosPage` (pestaña Dimensiones). |

### 4.4 Soporte a docentes

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Secretaria ingresa notas por docente | ⚠️ | Posible via `CourseDetailPage` pero sin flujo diseñado. |

---

## FASE 5 — Fin de gestión

### 5.1 Cierre definitivo del año

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Reporte final de notas (3 trimestres) | ❌ | ❌ No existe. |
| Reporte de asistencias del año completo | ❌ | ❌ No existe. |

### 5.2 Preparación para el siguiente año

| Sub-tarea | Estado | Detalle |
|-----------|--------|---------|
| Promoción masiva de estudiantes | ⚠️ | ✅ Backend: `enrollment/promote/`. ❌ Frontend: No hay UI para promoción masiva. `EnrollmentPage` tiene reinscripción individual. |

---

## Resumen: Lo que hay que construir (priorizado)

### 🔴 Crítico (bloquea el flujo de cierre)

| # | Funcionalidad | Página | Backend | Impacto |
|---|--------------|--------|---------|---------|
| 1 | **Estado de Notas por docente** (qué asignaciones tienen notas completas) | Nueva | `GradesPageService` existe | Sin esto la secretaria no puede verificar cierre |
| 2 | **Cierre de periodo por grado** (cerrar gradualmente usando `CierreService`) | Nueva | `CierreService` existe | Funcionalidad central del cierre |
| 3 | **Corrección de notas para secretaria** (buscar nota, corregir, auditar) | Nueva | `AuditService` + endpoints existen | Operación diaria de fase 2 |

### 🟡 Alta (operación diaria)

| # | Funcionalidad | Página | Backend | Impacto |
|---|--------------|--------|---------|---------|
| 4 | **Gestión de usuarios** (CRUD completo + roles) | Nueva | `UserService` existe | Sin esto no se crean cuentas de secretaria/regente |
| 5 | **Página de Asignaciones** (CRUD completo con vista por grado) | Nueva | `CourseService` existe | Sin esto no se asignan docentes a materias |
| 6 | **Historial de auditoría** (correcciones, cambios) | Nueva | `AuditLog` modelo existe | Transparencia y control |

### 🟢 Media (mejora de procesos existentes)

| # | Funcionalidad | Página | Backend | Impacto |
|---|--------------|--------|---------|---------|
| 7 | **Configurar DimensionConfigPeriodo** (puntajes por periodo) | Nueva o en Catálogos | `DimensionConfigService` existe | Control fino de evaluación |
| 8 | **Validación suma = 100** en dimensiones | Mejorar CatalogosPage | Falta validación | Evita errores de configuración |
| 9 | **Boletín centralizado por curso** (todas las materias) | ReportesPage (mejora) | `ReportCardService.boletin_consolidado_gestion()` existe | Ahorra trabajo manual |
| 10 | **Exportar listado de estudiantes por grado** | Nueva o en EstudiantesPage | Backend tiene filtros | Control de inscripciones |
| 11 | **Retirar estudiante** (cambiar estado) | EstudiantesPage | `InscripcionesService` soporta | Gestión de bajas |
| 12 | **Promoción masiva** de estudiantes al siguiente grado | Nueva | `enrollment/promote/` existe | Fin de gestión |

### 🔵 Baja (deseable)

| # | Funcionalidad | Página | Backend | Impacto |
|---|--------------|--------|---------|---------|
| 13 | Reporte de asistencias por rango de fechas (Excel) | ReportesPage | `AttendanceService` existe | Requerimiento distrital |
| 14 | Reporte final del año (3 trimestres) | ReportesPage | Parcial | Cierre de gestión |
| 15 | Editar licencias (corregir inconsistencias) | LicenciasPage | Backend existe | Administrativo |

---

## Impacto en el flujo de director

### Cambios que afectan al director

| Cambio | Afecta | Detalle |
|--------|--------|---------|
| **Nueva página: Gestión de Usuarios** | 🔴 Director podrá crear cuentas de otros directores/secretarias. Actualmente solo hay `DocentesPage`. |
| **Nueva página: Asignaciones** | 🔴 Director podrá ver y modificar qué docente dicta qué materia en qué curso. Actualmente el formulario está embebido en `CursosPage`. |
| **Cierre por grado** | 🟡 El director ya no cierra todo el periodo de una vez. La secretaria cierra grado por grado. El director solo cierra el periodo global cuando todos los grados estén cerrados. **Cambia el flujo actual** donde `PeriodosPage` permite cerrar directamente. |
| **Corrección de notas** | 🟡 La secretaria puede corregir notas directamente (auditado). El director ya no necesita autorizar cada corrección manualmente como ocurre ahora en `CourseDetailPage`. |
| **Estado de Notas** | 🟡 El director ve el mismo dashboard de avance que la secretaria. Actualmente `DashboardPage` muestra "Docentes sin cierre" pero no el detalle por asignación. |
| **Validación suma 100 en dimensiones** | 🟢 Afecta al director si también configura dimensiones (hoy día lo hace desde Catálogos igual que secretaria). |

### Lo que NO cambia para el director

| Funcionalidad | Sigue igual |
|---------------|-------------|
| Activar/cerrar periodo global | `PeriodosPage` (el cierre por grado es de secretaria, el cierre global sigue siendo del director) |
| Dashboard ejecutivo | `DashboardPage` |
| Ver notas consolidadas | `CalificacionesPage` |
| Ver estudiantes | `EstudiantesPage` |
| Ver horarios | `HorariosPage` (read-only) |
| Ver licencias | `LicenciasPage` |
| Generar reportes | `ReportesPage` |
| Configuración de escuela | `ConfigService` |
| Login/Logout | Sin cambios |

### Acciones exclusivas del director que deben protegerse

| Acción | Dónde ocurre | Quién más puede hacerla hoy |
|--------|-------------|----------------------------|
| ✅ Activar periodo (`habilitar`) | `PeriodosPage` | ❌ Solo director (por backend `AccessControlService`) |
| ✅ Cerrar periodo global (`cerrar`) | `PeriodosPage` | ❌ Solo director (validación en `PeriodoService`) |
| ✅ Autorizar corrección de notas | `CourseDetailPage` | ❌ Solo director (por backend) — **esto cambiará** si la secretaria puede corregir sin autorización |
| ✅ Marcar como enviado al ministerio | `PeriodosPage` | ❌ Solo director (por backend) |
| — Ver dashboard ejecutivo | `DashboardPage` | `director`, `secretaria`, `regente`, `docente`, `estudiante`, `tutor` (cada uno ve su versión) |

### Riesgos de seguridad a considerar

1. **Corrección de notas por secretaria**: Actualmente `grades_update_view` verifica que el usuario sea director para autorizar correcciones. Si la secretaria va a corregir notas, hay que modificar el permiso permitiendo a secretaria corregir pero **solo** cuando el periodo esté abierto.
2. **Cierre por grado**: `CierreService.cerrar_docente()` no verifica rol actualmente. Hay que agregar verificación para que solo `secretaria` o `director` puedan cerrar por grado.
3. **Asignaciones**: `CourseService` no verifica roles explícitamente. Cualquier autenticado podría crear asignaciones.

---

## Resumen ejecutivo

| Métrica | Valor |
|---------|-------|
| Funcionalidades existentes completas | ~15 |
| Funcionalidades que faltan (críticas) | 3 |
| Funcionalidades que faltan (alta) | 3 |
| Funcionalidades que faltan (media/baja) | 9 |
| Páginas nuevas necesarias | ~6-8 |
| Páginas existentes a modificar | ~4-5 |
| Backend existente sin frontend | ~6 servicios con endpoints listos |

### Las 3 funcionalidades más críticas que bloquean el flujo de secretaria

1. **🔴 Estado de Notas por docente** — Saber qué asignaciones tienen notas antes del cierre
2. **🔴 Cierre de periodo por grado** — Cerrar gradualmente usando `CierreService`
3. **🔴 Corrección de notas para secretaria** — Buscar, corregir y auditar notas

### Backend que ya está listo (solo falta frontend)

- `UserService` → Gestión de usuarios
- `CourseService` → Asignaciones (CRUD completo)
- `CierreService` → Cierre por docente_asignación
- `GradesPageService` → Estado de notas
- `DimensionConfigService` → Configurar puntajes por periodo
- `AuditService.historial_nota()` → Historial de correcciones
- `enrollment/promote/` → Promoción masiva
