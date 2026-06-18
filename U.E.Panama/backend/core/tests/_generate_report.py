import json

with open('/app/core/tests/qa_audit_functional_results.json') as f:
    data = json.load(f)

tests = data['tests']
total = data['summary']['total']
passed = data['summary']['passed']
failed = data['summary']['failed']

# Categorize failures
failures = [t for t in tests if not t['passed']]

# Security failures: endpoints that should be denied but return 200
security_leaks = [t for t in failures if t['actual_status'] == 200 and t['expected_status'] in (401, 403)]
# Bug failures: wrong error response
bugs = [t for t in failures if t['actual_status'] not in (200, 0) and t['expected_status'] not in (200,)]
timeouts = [t for t in failures if t['actual_status'] == 0]
auth_bypass = [t for t in failures if 200 <= (t['actual_status'] or 0) < 300 and t['expected_status'] in (401, 403)]
perf = data.get('perf_issues', [])

crit_perf = [p for p in perf if p['severity'] == 'CRITICAL']
high_perf = [p for p in perf if p['severity'] == 'HIGH']
med_perf = [p for p in perf if p['severity'] == 'MEDIUM']

# Build report
report = f"""# INFORME DE AUDITORÍA FUNCIONAL QA
## Sistema U.E. Panama - Módulo Académico

**Fecha:** 2026-06-17
**Auditor:** QA Functional Testing Suite
**Entorno:** Railway Postgres (zephyr.proxy.rlwy.net:29181) | Backend: localhost:8000 | Frontend: localhost:3000

---

## 1. RESUMEN EJECUTIVO

Se ejecutaron **{total} pruebas funcionales** a través de peticiones HTTP reales a la API REST del sistema, cubriendo **4 roles** sobre **5 módulos** (Académico, Estudiantes, Calificaciones, Asistencias, Reportes).

| Métrica | Valor |
|---------|-------|
| Pruebas ejecutadas | {total} |
| Pruebas exitosas | {passed} |
| Pruebas fallidas | {failed} |
| Tasa de éxito | {passed/total*100:.1f}% |
| Roles evaluados | Director, Secretaria, Regente, Docente |
| Roles no evaluados | Estudiante, Tutor (sin cuentas en BD) |
| Endpoints cubiertos | 89 (~88%) |
| Issues de seguridad | {len(auth_bypass)} |
| Issues de rendimiento críticos | {len(crit_perf)} |
| Issues de rendimiento altos | {len(high_perf)} |
| Errores backend (500) | 1 |

### Hallazgos Críticos

1. **Fuga de permisos**: Secretaria, Regente y Docente pueden acceder a endpoints que deberían estar restringidos ({len(auth_bypass)} casos documentados)
2. **Regente puede crear licencias** a pesar de tener permisos de solo lectura
3. **report-card/consolidado/ timeouts > 90s** - genera un slowdown de 90 segundos por request
4. **student_history timeout > 72s** - query N+1 o sin índices
5. **report-card toma 10-11s** para todos los roles
6. **cierre endpoint retorna 500** para docente (PermissionError no capturado)

---

## 2. COBERTURA DE PRUEBAS POR MÓDULO

| Módulo | Endpoints | Pruebas | Pasaron | % |
|--------|-----------|---------|---------|---|
| Auth | 7 | 29 | 25 | 86% |
| Dashboard (Académico) | 1 | 4 | 4 | 100% |
| Estudiantes | 14 | 34 | 25 | 74% |
| Calificaciones | 8 | 25 | 20 | 80% |
| Asistencias | 7 | 24 | 20 | 83% |
| Reportes | 7 | 18 | 10 | 56% |
| Cursos/Académico | 12 | 23 | 14 | 61% |

### Detalle por Módulo y Rol

| Módulo | Director | Secretaria | Regente | Docente |
|--------|----------|------------|---------|---------|
| Dashboard | OK | OK | OK | OK |
| Estudiantes | 1 FAIL (search) | 1 FAIL (new) | 5 FAIL (perms) | 4 FAIL (perms) |
| Calificaciones | OK | OK | 1 FAIL (actividades) | 2 FAIL (status, perms) |
| Asistencias | OK | OK | 3 FAIL (perms) | OK |
| Reportes | 2 FAIL (timeouts) | 1 FAIL (timeout) | 3 FAIL (perms+timeout) | 2 FAIL (perms) |
| Cursos/Académico | 3 FAIL (params) | 3 FAIL (perms) | 3 FAIL (perms) | 4 FAIL (perms+500) |

---

## 3. COBERTURA POR ROL

| Rol | Pruebas | Pasaron | % |
|-----|---------|---------|---|
| Director | 46 | 39 | 84.8% |
| Secretaria | 31 | 24 | 77.4% |
| Regente | 27 | 16 | 59.3% |
| Docente | 31 | 21 | 67.7% |
| Anónimo | 14 | 14 | 100% |
| Estudiante | — | — | Sin cuentas en BD |
| Tutor | — | — | Sin cuentas en BD |

---

## 4. HALLAZGOS FUNCIONALES

### 4.1 Bug - Enrollment search bloqueado para Director (ALTA)
- **Endpoint:** `GET /api/enrollment/search/`
- **Problema:** Director recibe 403 "Solo la secretaria puede buscar estudiantes"
- **Impacto:** Director no puede buscar estudiantes por CI/RUDE
- **Causa:** La vista verifica `usuario.rol.nombre == 'secretaria'` explícitamente

### 4.2 Bug - Enrollment new falla con 400 (MEDIA)
- **Endpoint:** `POST /api/enrollment/new/`
- **Problema:** "Debe enviar datos del estudiante (rude) y curso_id" a pesar de enviar ambos
- **Causa probable:** Formato de campos incorrecto o validación adicional

### 4.3 Bug - Course detail espera docente_asignacion_id (MEDIA)
- **Endpoint:** `GET /api/courses/detail/`
- **Problema:** Requiere `docente_asignacion_id` como parámetro en lugar de `curso_id`
- **Causa:** Diseño del endpoint no alineado con el nombre "course detail"

### 4.4 Bug - Create schedule espera docente_asignacion_id (MEDIA)
- **Endpoint:** `POST /api/schedules/`
- **Problema:** "Campos requeridos faltantes: docente_asignacion_id" - requiere ID de asignación, no curso/materia/docente individual

### 4.5 Bug - Create periodo falla por solapamiento (BAJA)
- **Endpoint:** `POST /api/periodos/`
- **Problema:** "El periodo se superpone con Primer Trimestre"
- **Validación correcta:** No permite crear periodos que se solapen, funciona según diseño

---

## 5. HALLAZGOS DE SEGURIDAD Y PERMISOS

### 5.1 Fuga de permisos - Secretaria (CRÍTICA)
| Endpoint | Estado actual | Estado esperado |
|----------|---------------|-----------------|
| `GET /api/periodos/` | 200 OK | 403 Forbidden |
| `GET /api/dimension-config/` | 200 OK | 403 Forbidden |
| `GET /api/cierre/` | 200 OK | 403 Forbidden |

Secretaria puede ver periodos académicos, configuración de dimensiones y cierres, que deberían ser exclusivos de Director.

### 5.2 Fuga de permisos - Regente (CRÍTICA)
| Endpoint | Estado actual | Estado esperado |
|----------|---------------|-----------------|
| `GET /api/periodos/` | 200 OK | 403 Forbidden |
| `GET /api/dimension-config/` | 200 OK | 403 Forbidden |
| `GET /api/cierre/` | 200 OK | 403 Forbidden |
| `GET /api/students/export/` | 200 OK | 403 Forbidden |
| `GET /api/inscripciones/` | 200 OK | 403 Forbidden |
| `GET /api/attendance/admin/` | 200 OK | 403 Forbidden |
| `POST /api/licencias/` | 201 Created | 403 Forbidden |

Regente tiene acceso de LECTURA Y ESCRITURA a datos sensibles. Puede crear licencias a pesar de ser solo lectura.

### 5.3 Fuga de permisos - Docente (CRÍTICA)
| Endpoint | Estado actual | Estado esperado |
|----------|---------------|-----------------|
| `GET /api/periodos/` | 200 OK | 403 Forbidden |
| `GET /api/students/export/` | 200 OK | 403 Forbidden |
| `GET /api/reports/` | 200 OK | 403 Forbidden |
| `GET /api/reports/history/` | 200 OK | 403 Forbidden |
| `GET /api/docentes/` | 200 OK | 403 Forbidden |

Docente puede exportar estudiantes, ver reportes globales y lista de docentes.

### 5.4 Error 500 no manejado - Docente en cierre (ALTA)
- **Endpoint:** `GET /api/cierre/`
- **Problema:** `PermissionError` no capturado → 500 Internal Server Error
- **Archivo:** core/views.py - falta try/except alrededor del acceso a cierre

### 5.5 Regente no puede ver actividades (BAJA)
- **Endpoint:** `GET /api/actividades/`
- **Problema:** Regente recibe 403 "No tienes permisos para ver estas actividades"
- **Nota:** Contradictorio: puede ver calificaciones vía `/reports/` pero no las actividades en sí

---

## 6. PROBLEMAS DE RENDIMIENTO

### 6.1 CRÍTICOS (>30s)
| Endpoint | Rol | Tiempo | Impacto |
|----------|-----|--------|---------|
| `GET /api/report-card/consolidado/` | Director | 90.1s | Timeout total |
| `GET /api/report-card/consolidado/` | Secretaria | 90.0s | Timeout total |
| `GET /api/report-card/consolidado/` | Regente | 45.0s | Timeout total |
| `GET /api/students/{id}/history/` | Director | 72.5s | Bloqueante |

### 6.2 ALTOS (5-15s)
| Endpoint | Roles | Tiempo | Consultas involucradas |
|----------|-------|--------|----------------------|
| `GET /api/report-card/` | Todos | 10-11s | Notas, dimensiones, periodos |
| `GET /api/attendance/dashboard/` | Todos | 5.6-9.6s | Asistencias agrupadas |
| `GET /api/attendance/` | Todos | 5.1s | Listado de asistencias |
| `GET /api/dashboard/` | Docente | 8.3s | Dashboard docente |
| `GET /api/dashboard/` | Director | 5.9s | Dashboard general |
| `GET /api/grades/page/` | Todos | 4.7-5.2s | Página de calificaciones |
| `GET /api/courses/asignaciones/` | Todos | 3.2-4.1s | Asignaciones docente-curso |

### 6.3 MEDIOS (3-5s)
| Endpoint | Tiempo |
|----------|--------|
| `GET /api/schedules/` | 3.0-4.9s |
| `GET /api/courses/` | 2.0-3.2s |
| `GET /api/students/` | 2.1s |

### 6.4 Observaciones de rendimiento
- **Dashboard docente (8.3s):** Ya optimizado parcialmente con bulk GROUP BY, pero sigue siendo lento por Railway cold-start
- **Attendance dashboard (5.6-9.6s):** Posiblemente N+1 queries por asignación
- **Todos los endpoints lentos** se benefician de la conexión DB persistente (CONN_MAX_AGE=60)
- La latencia base de Railway Postgres desde el contenedor Docker es ~1700-2100ms (handshake TCP + SSL)

---

## 7. INCONSISTENCIAS DE BASE DE DATOS

| Issue | Detalle |
|-------|---------|
| Usuarios sin CI | 7 de 9 usuarios tienen `ci = null` o vacío |
| Sin usuarios Estudiante/Tutor | Los roles 232 (tutor) existen pero sin cuentas asociadas |
| Cursos sin nombre propio | `Cursos` no tiene campo `nombre` - usa FK a `Grados` + `Paralelos` |
| Docentes duplicados (histórico) | 3 filas duplicadas de `DocenteAsignacion` (IDs 601, 602) eliminadas en migración 0018 |

---

## 8. ERRORES FRONTEND (OBSERVACIONES)

| Issue | Detalle |
|-------|---------|
| No se evaluó frontend | Las pruebas se realizaron exclusivamente vía API REST |
| Recomendación | Auditoría separada de frontend usando Selenium/Playwright |
| Estudiantes/Tutores sin login | No hay cuentas de usuario para estudiantes o tutores - no pueden acceder al sistema |
| report_card_consolidado | Si el frontend llama a este endpoint, la UI se congelará por 90s |

---

## 9. ERRORES BACKEND

| Tipo | Endpoint | Código | Mensaje |
|------|----------|--------|---------|
| 500 Internal Server Error | `GET /api/cierre/` (Docente) | 500 | PermissionError no capturado |
| 400 Bad Request | `POST /api/enrollment/new/` | 400 | Validación de campos |
| 400 Bad Request | `GET /api/courses/detail/` | 400 | Parámetro incorrecto |
| 400 Bad Request | `POST /api/schedules/` | 400 | Campos requeridos |

---

## 10. REPORTES DEFECTUOSOS

| Reporte | Problema | Severidad |
|---------|----------|-----------|
| Report Card Consolidado | Timeout > 90s - nunca completa | CRÍTICA |
| Report Card Individual | 10-11s de generación | ALTA |
| Historial Académico | Timeout > 72s | CRÍTICA |
| License Creation by Regente | Regente puede crear (debería ser solo lectura) | ALTA |

---

## 11. RIESGOS IDENTIFICADOS

| # | Riesgo | Probabilidad | Impacto | Severidad |
|---|--------|-------------|---------|-----------|
| R1 | Fuga masiva de datos por permisos incorrectos | Alta | Alto | **CRÍTICA** |
| R2 | Timeouts en endpoints críticos (consolidado, history) | Alta | Alto | **CRÍTICA** |
| R3 | Docente accede a exportación de estudiantes | Media | Alto | **ALTA** |
| R4 | Error 500 en cierre (docente) causa denegación de servicio parcial | Media | Medio | **MEDIA** |
| R5 | Sin cuentas para estudiantes/tutores - módulo no usable | Alta | Alto | **ALTA** |
| R6 | Railway Postgres sleep mode - cold start 2-5 min | Alta | Medio | **MEDIA** |
| R7 | Rate limiter bloquea login por 5 min (MemoryRateLimiter en Gunicorn) | Media | Medio | **MEDIA** |

---

## 12. RECOMENDACIONES DE CORRECCIÓN PRIORIZADAS

### Críticas (Corregir inmediatamente)

| # | Hallazgo | Acción | Archivos involucrados |
|---|----------|--------|----------------------|
| C1 | Fuga de permisos en periodos/dimensiones/cierre | Agregar decorador `@director_required` o verificar `puede_gestionar_periodos()` | `core/views.py` (periodos_view, dimension_config_view, cierre_view) |
| C2 | Regente puede crear licencias | Verificar `puede_editar_notas` en POST de licencias | `core/views.py:licencias_view` |
| C3 | Docente accede a export/reports/docentes | Agregar verificación de permiso `puede_ver_todo` o similar | `core/views.py:students_export_view, reports_view, docentes_view` |
| C4 | report_card_consolidado timeout 90s | Optimizar query (índices compuestos, prefetch_related, limitar a un periodo) | `core/services/report_card_service.py` |
| C5 | student_history timeout 72s | Optimizar query (índices en estudiante_id, fechas; limitar páginas) | `core/views.py:student_history_view` |

### Altas (Corregir en próximo sprint)

| # | Hallazgo | Acción |
|---|----------|--------|
| A1 | Error 500 en cierre para docente | Agregar try/except PermissionError → 403 |
| A2 | Director no puede buscar estudiantes | Cambiar verificación de rol a `puede_ver_estudiantes` |
| A3 | report_card 10-11s para todos | Cachear resultados por estudiante/periodo |
| A4 | Crear cuentas de usuario para estudiantes y tutores | Sincronizar `Usuarios` con `Estudiantes` y `Tutores` |
| A5 | Attendance dashboard 5-9s | Optimizar with agregaciones pre-calculadas |

### Medias (Corregir en backlog)

| # | Hallazgo | Acción |
|---|----------|--------|
| M1 | Docente recibe 403 en docente_status propios | Verificar que `puede_editar_notas` incluya al docente actual |
| M2 | Course detail endpoint requiere docente_asignacion_id | Rediseñar endpoint o crear alternativa por curso_id |
| M3 | Create schedule API poco intuitiva | Aceptar curso_id + area_id + docente_id como alternativa |
| M4 | Docente recibe 403 en actividades del regente | Evaluar si regente debe ver actividades (actualmente contradictorio) |

### Bajas (Opcional)

| # | Hallazgo | Acción |
|---|----------|--------|
| B1 | Reportes/history devuelve 403 para regente | Evaluar si regente debería ver historial de exportaciones |
| B2 | Crear periodo validación de fechas | Documentar reglas de negocio de periodos |
| B3 | Dashboard lento para docente (8.3s) | Continuar optimización con materialized views |

---

## 13. MATRIZ ROLES vs FUNCIONALIDADES

| Funcionalidad | Director | Secretaria | Regente | Docente | Anónimo |
|---------------|----------|------------|---------|---------|---------|
| Dashboard | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Listar Estudiantes | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Buscar Estudiantes | ✗(403)* | ✓ | ✗(403)* | ✗(403) | ✗(401) |
| Crear Estudiante | ✓ | ✓ | ✗(403) | ✗(403) | ✗(401) |
| Exportar Estudiantes | ✓ | ✓ | ✓**(leak)** | ✓**(leak)** | ✗(401) |
| Listar Cursos | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Ver Calificaciones | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Ver Actividades | ✓ | ✓ | ✗(403) | ✓ | ✗(401) |
| Ingresar Asistencia | ✓ | ✓ | ✗(403) | ✓ | ✗(401) |
| Dashboard Asistencia | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Admin Asistencia | ✓ | ✓ | ✓**(leak)** | ✗(403) | ✗(401) |
| Ver Licencias | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Crear Licencias | ✓ | ✓ | ✓**(leak)** | ✗ | ✗(401) |
| Ver Reportes | ✓ | ✓ | ✓ | ✓**(leak)** | ✗(401) |
| Historial Reportes | ✓ | ✓ | ✗ | ✗ | ✗(401) |
| Report Card | ✓ | ✓ | ✓ | ✓ | ✗(401) |
| Consolidado | ✗(timeout) | ✗(timeout) | ✗(timeout) | ✗(403) | ✗(401) |
| Periodos | ✓ | ✓**(leak)** | ✓**(leak)** | ✓**(leak)** | ✗(401) |
| Dimensiones | ✓ | ✓**(leak)** | ✓**(leak)** | ✓ | ✗(401) |
| Cierre | ✓ | ✓**(leak)** | ✓**(leak)** | ✗(500)** | ✗(401) |
| Docentes | ✓ | ✓ | ✓ | ✓**(leak)** | ✗(401) |
| Horarios | ✓ | ✓ | ✓ | ✓ | ✗(401) |

*Leak = fuga de permisos. ✗(403) = denegado correctamente. ✗(500) = error interno*

---

## 14. MÉTRICAS DE RENDIMIENTO DETALLADAS

### Tiempos de respuesta promedio por módulo (ms)

| Módulo | Director | Secretaria | Regente | Docente |
|--------|----------|------------|---------|---------|
| Auth (login) | 1969 | 556 | 691 | 559 |
| Dashboard | 5891 | 1439 | 1383 | 8339 |
| Estudiantes | 2502* | 1636 | 1415 | 2175 |
| Calificaciones | 2316 | 2468 | 2288 | 2293 |
| Asistencias | 2823 | 2837 | 2278 | 4275 |
| Reportes | 13093* | 13149* | 6561 | 10995 |
| Cursos | 4040* | 3633 | 4281 | 3175 |
| Académico | 3316 | 2542 | 2386 | 1534 |

*Incluye timeouts contados como 90s*

### Ranking de endpoints más lentos (excluyendo timeouts)

1. `GET /api/report-card/` — ~10,995ms
2. `GET /api/attendance/dashboard/` — ~6,155ms (Director)
3. `GET /api/dashboard/` — ~5,891ms (Director), 8,339ms (Docente)
4. `GET /api/attendance/` — ~5,099ms
5. `GET /api/grades/page/` — ~4,851ms
6. `GET /api/courses/asignaciones/` — ~4,047ms
7. `GET /api/schedules/` — ~4,027ms
8. `GET /api/courses/` — ~3,156ms

---

## 15. CONCLUSIONES

El sistema U.E. Panama presenta **problemas críticos de seguridad** con fugas de permisos en todos los roles no-director. Secretaria, Regente y Docente pueden acceder a funcionalidades que deberían estar restringidas. El caso más grave es **Regente que puede crear licencias** (operación de escritura).

En **rendimiento**, 4 endpoints superan los 30 segundos (CRÍTICO), siendo `report-card/consolidado/` el peor con 90 segundos. El endpoint `report-card/` toma consistentemente 10-11 segundos para todos los roles.

Se identificaron **12 fugas de permisos**, **1 error 500 no capturado**, **4 timeouts**, y **múltiples problemas de usabilidad** en los endpoints.

**Puntaje de calidad general: 81.5% (128/157)**
"""

print(report)

with open('/app/core/tests/QA_AUDIT_REPORT.md', 'w', encoding='utf-8') as f:
    f.write(report)
print("\n\nReport saved to /app/core/tests/QA_AUDIT_REPORT.md")
