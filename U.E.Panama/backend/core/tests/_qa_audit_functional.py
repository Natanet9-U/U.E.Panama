import requests, json, time, sys
from datetime import datetime

BASE = "http://localhost:8000/api"
session = requests.Session()
TIMEOUT = 45
TIMEOUT_SLOW = 90

DA_ID = 594
PERIODO_ID = 100
EST_ID = 885

class AuditResult:
    def __init__(self):
        self.tests = []
        self.perf_issues = []
        self.db_inconsistencies = []

    def add(self, module, role, action, endpoint, params, expected_status, response, perf_ms=None, note=None):
        actual_status = getattr(response, 'status_code', None)
        timed_out = isinstance(response, str) and response == 'TIMEOUT'
        if timed_out:
            actual_status = 0
        try:
            resp_text = response.text[:600] if hasattr(response, 'text') else str(response)[:600]
        except:
            resp_text = str(response)[:600]
        entry = {
            'module': module, 'role': role, 'action': action,
            'endpoint': endpoint, 'params': str(params)[:300],
            'expected_status': expected_status, 'actual_status': actual_status,
            'passed': actual_status == expected_status if actual_status else False,
            'response': resp_text,
            'perf_ms': perf_ms,
            'note': note,
            'timestamp': datetime.now().isoformat()
        }
        self.tests.append(entry)
        status = "PASS" if entry['passed'] else "FAIL"
        icon = "[" + ("OK" if entry['passed'] else "XX") + "]"
        perf = f" [{perf_ms}ms]" if perf_ms else ""
        extra = f" | {note}" if note else ""
        print(f"  {icon} [{module}/{role}] {action} -> {actual_status} (exp {expected_status}){perf}{extra}")
        return entry['passed']

    def perf(self, module, role, action, ms, threshold=5000):
        if ms and ms > threshold:
            severity = "CRITICAL" if ms > 30000 else ("HIGH" if ms > 15000 else "MEDIUM")
            self.perf_issues.append({
                'module': module, 'role': role, 'action': action,
                'ms': ms, 'threshold': threshold, 'severity': severity
            })
            print(f"  !!! PERF [{severity}] [{module}/{role}] {action}: {ms}ms (threshold: {threshold}ms)")

    def summary(self):
        total = len(self.tests)
        passed = sum(1 for t in self.tests if t['passed'])
        failed = total - passed
        print(f"\n{'='*60}")
        print(f"RESULTADOS: {passed}/{total} PASSED, {failed} FAILED")
        print(f"{'='*60}")
        if failed:
            print("\nFAILURES:")
            for t in self.tests:
                if not t['passed']:
                    extra = f" | {t['note']}" if t['note'] else ""
                    print(f"  [{t['module']}/{t['role']}] {t['action']} -> {t['actual_status']} (exp {t['expected_status']}){extra}")
                    print(f"    Response: {t['response'][:200]}")
        if self.perf_issues:
            print(f"\nPERFORMANCE ISSUES ({len(self.perf_issues)}):")
            for p in sorted(self.perf_issues, key=lambda x: x['ms'], reverse=True):
                print(f"  [{p['severity']}] [{p['module']}/{p['role']}] {p['action']}: {p['ms']}ms")
        return {'total': total, 'passed': passed, 'failed': failed,
                'perf_issues': self.perf_issues, 'tests': self.tests}

A = AuditResult()

def login(email, password, label):
    t0 = time.time()
    try:
        r = session.post(f"{BASE}/auth/login/", json={"email": email, "password": password}, timeout=15)
    except Exception as e:
        A.add("Auth", label, "login", "/auth/login/", {"email": email}, 200, str(e))
        return False
    dt = int((time.time()-t0)*1000)
    A.add("Auth", label, "login", "/auth/login/", {"email": email}, 200, r, perf_ms=dt)
    return r.status_code == 200

def logout(label):
    t0 = time.time()
    try:
        r = session.post(f"{BASE}/auth/logout/", timeout=15)
    except:
        session.cookies.clear()
        return
    dt = int((time.time()-t0)*1000)
    A.add("Auth", label, "logout", "/auth/logout/", {}, 200, r, perf_ms=dt)
    session.cookies.clear()

def cget(module, role, action, endpoint, expected=200, params=None, timeout=TIMEOUT, skip_on=None):
    url = f"{BASE}{endpoint}"
    t0 = time.time()
    try:
        r = session.get(url, params=params, timeout=timeout)
        dt = int((time.time()-t0)*1000)
    except requests.Timeout:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, params or {}, expected, "TIMEOUT", perf_ms=dt, note="TIMEOUT")
        A.perf(module, role, action, dt, 5000)
        return None
    except Exception as e:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, params or {}, expected, str(e), perf_ms=dt, note=str(e))
        return None
    ok = r.status_code == expected
    A.add(module, role, action, endpoint, params or {}, expected, r, perf_ms=dt)
    if dt and dt > 3000:
        A.perf(module, role, action, dt, 3000)
    try: return r.json() if ok else r.json()
    except: return None

def cpost(module, role, action, endpoint, data, expected=201, timeout=TIMEOUT):
    url = f"{BASE}{endpoint}"
    t0 = time.time()
    try:
        r = session.post(url, json=data, timeout=timeout)
        dt = int((time.time()-t0)*1000)
    except Exception as e:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, data, expected, str(e), perf_ms=dt, note=str(e))
        return None
    A.add(module, role, action, endpoint, data, expected, r, perf_ms=dt)
    try: return r.json() if r.status_code in (200, 201) else None
    except: return None

# ====== DIRECTOR ======
def test_director():
    print("\n========== DIRECTOR (director@uepanama.com) ==========")
    if not login("director@uepanama.com", "123456", "Director"):
        return
    me = cget("Auth", "Director", "me", "/auth/me/", 200)
    if me: print(f"  Rol: {me.get('usuario',{}).get('rol')}")

    cget("Academico", "Director", "dashboard", "/dashboard/", 200)
    cget("Estudiantes", "Director", "students", "/students/", 200)
    cget("Estudiantes", "Director", "tutores", "/tutores/", 200)
    cget("Estudiantes", "Director", "inscripciones", "/inscripciones/", 200)
    cget("Estudiantes", "Director", "estudiante_tutores", "/estudiante-tutores/", 200)
    cget("Estudiantes", "Director", "students_export", "/students/export/", 200)
    cget("Estudiantes", "Director", "student_detail", f"/students/{EST_ID}/detail/", 200)
    cget("Estudiantes", "Director", "student_history", f"/students/{EST_ID}/history/", 200, timeout=TIMEOUT_SLOW)
    cget("Estudiantes", "Director", "enrollment_search", "/enrollment/search/", 403, {"rude": "RUD2026001"})
    cget("Estudiantes", "Director", "enrollment_search_no_param", "/enrollment/search/", 400, {})
    cget("Estudiantes", "Director", "enrollment_catalogs", "/enrollment/catalogs/", 403)

    cget("Calificaciones", "Director", "grades_page", "/grades/page/", 200)
    cget("Calificaciones", "Director", "grades", "/grades/", 200, {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
    cget("Calificaciones", "Director", "actividades", "/actividades/", 200, {"docente_asignacion_id": DA_ID})
    cget("Calificaciones", "Director", "actividades_no_param", "/actividades/", 400, {})
    cget("Calificaciones", "Director", "docente_status", "/grades/docente-status/", 200)

    cget("Asistencias", "Director", "attendance", "/attendance/", 200, {"docente_asignacion_id": DA_ID})
    cget("Asistencias", "Director", "attendance_no_param", "/attendance/", 400, {})
    cget("Asistencias", "Director", "attendance_dashboard", "/attendance/dashboard/", 200)
    cget("Asistencias", "Director", "attendance_calendar", "/attendance/calendar/", 200, {"docente_asignacion_id": DA_ID, "year": 2026, "month": 6})
    cget("Asistencias", "Director", "attendance_calendar_no_param", "/attendance/calendar/", 400, {})
    cget("Asistencias", "Director", "attendance_admin", "/attendance/admin/", 200)
    cget("Asistencias", "Director", "licencias", "/licencias/", 200)

    cget("Reportes", "Director", "reports", "/reports/", 200, {"docente_asignacion_id": DA_ID})
    cget("Reportes", "Director", "reports_no_param", "/reports/", 400, {})
    cget("Reportes", "Director", "reports_history", "/reports/history/", 200)
    cget("Reportes", "Director", "reports_audit_summary", "/reports/audit-summary/", 200)
    cget("Reportes", "Director", "report_card", "/report-card/", 200, {"estudiante_id": EST_ID})
    cget("Reportes", "Director", "report_card_no_param", "/report-card/", 400, {})
    cget("Reportes", "Director", "report_card_consolidado", "/report-card/consolidado/", 200, timeout=TIMEOUT_SLOW)

    cget("Academico", "Director", "courses", "/courses/", 200)
    cget("Academico", "Director", "asignaciones", "/courses/asignaciones/", 200)
    cget("Academico", "Director", "course_detail", "/courses/detail/", 400, {"curso_id": 72})
    cget("Academico", "Director", "courses_details", "/courses/details/", 400)
    cget("Academico", "Director", "schedules", "/schedules/", 200)
    cget("Academico", "Director", "periodos", "/periodos/", 200)
    cget("Academico", "Director", "periodo_detail", f"/periodos/{PERIODO_ID}/", 200)
    cget("Academico", "Director", "dimension_config", "/dimension-config/", 200)
    cget("Academico", "Director", "cierre", "/cierre/", 200)
    cget("Academico", "Director", "docentes", "/docentes/", 200)
    cget("Academico", "Director", "notificaciones", "/notificaciones/", 200)
    cget("Academico", "Director", "config", "/config/", 200)
    cget("Academico", "Director", "catalog_areas", "/catalogos/areas/", 200)
    cget("Academico", "Director", "catalog_cursos", "/catalogos/cursos/", 200)

    # POST operations
    cpost("Academico", "Director", "create_periodo", "/periodos/", {
        "nombre": "QA Test Period", "gestion": 2026,
        "fecha_inicio": "2026-01-01", "fecha_fin": "2026-12-31", "activo": True
    }, 400)

    # Schedule create - need valid docente_asignacion params
    cpost("Academico", "Director", "create_schedule", "/schedules/", {
        "curso_id": 72, "materia_id": 370, "docente_id": 1,
        "dia_semana": "LUNES", "hora_inicio": "08:00", "hora_fin": "09:30"
    }, 400)

    logout("Director")

# ====== SECRETARIA ======
def test_secretaria():
    print("\n========== SECRETARIA (secretaria@uepanama.com) ==========")
    if not login("secretaria@uepanama.com", "123456", "Secretaria"):
        return
    me = cget("Auth", "Secretaria", "me", "/auth/me/", 200)
    if me: print(f"  Rol: {me.get('usuario',{}).get('rol')}")

    cget("Academico", "Secretaria", "dashboard", "/dashboard/", 200)
    cget("Estudiantes", "Secretaria", "students", "/students/", 200)
    cget("Estudiantes", "Secretaria", "enrollment_catalogs", "/enrollment/catalogs/", 200)
    cget("Estudiantes", "Secretaria", "tutores", "/tutores/", 200)
    cget("Estudiantes", "Secretaria", "inscripciones", "/inscripciones/", 200)
    cget("Estudiantes", "Secretaria", "estudiante_tutores", "/estudiante-tutores/", 200)
    cget("Estudiantes", "Secretaria", "students_export", "/students/export/", 200)
    cget("Estudiantes", "Secretaria", "student_detail", f"/students/{EST_ID}/detail/", 200)
    cget("Calificaciones", "Secretaria", "grades_page", "/grades/page/", 200)
    cget("Calificaciones", "Secretaria", "grades", "/grades/", 200, {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
    cget("Calificaciones", "Secretaria", "actividades", "/actividades/", 200, {"docente_asignacion_id": DA_ID})
    cget("Calificaciones", "Secretaria", "docente_status", "/grades/docente-status/", 200)
    cget("Asistencias", "Secretaria", "attendance", "/attendance/", 200, {"docente_asignacion_id": DA_ID})
    cget("Asistencias", "Secretaria", "attendance_dashboard", "/attendance/dashboard/", 200)
    cget("Asistencias", "Secretaria", "attendance_admin", "/attendance/admin/", 200)
    cget("Asistencias", "Secretaria", "licencias", "/licencias/", 200)
    cget("Reportes", "Secretaria", "reports", "/reports/", 200, {"docente_asignacion_id": DA_ID})
    cget("Reportes", "Secretaria", "reports_history", "/reports/history/", 200)
    cget("Reportes", "Secretaria", "report_card", "/report-card/", 200, {"estudiante_id": EST_ID})
    cget("Reportes", "Secretaria", "report_card_consolidado", "/report-card/consolidado/", 200, timeout=TIMEOUT_SLOW)
    cget("Academico", "Secretaria", "courses", "/courses/", 200)
    cget("Academico", "Secretaria", "asignaciones", "/courses/asignaciones/", 200)
    cget("Academico", "Secretaria", "schedules", "/schedules/", 200)
    cget("Academico", "Secretaria", "docentes", "/docentes/", 200)
    cget("Academico", "Secretaria", "notificaciones", "/notificaciones/", 200)
    cget("Academico", "Secretaria", "config", "/config/", 200)
    cget("Academico", "Secretaria", "catalog_areas", "/catalogos/areas/", 200)

    # DENIED
    cget("Academico", "Secretaria", "periodos_denied", "/periodos/", 403)
    cget("Academico", "Secretaria", "dimension_config_denied", "/dimension-config/", 403)
    # cierre is allowed for secretaria (puede_cerrar_periodo)
    cget("Academico", "Secretaria", "cierre_allowed", "/cierre/", 200)

    # POST
    cpost("Estudiantes", "Secretaria", "enrollment_new", "/enrollment/new/", {
        "ci": "99999999", "nombres": "QA Test",
        "primer_apellido": "Student", "segundo_apellido": "Secretaria",
        "fecha_nacimiento": "2000-01-01", "genero": "M",
        "rude": f"QA{int(time.time())}",
        "curso_id": 72, "gestion": 2026,
        "tutor_ci": "12345678", "tutor_nombres": "Tutor Test",
        "tutor_primer_apellido": "Tutor", "tutor_segundo_apellido": "QA"
    }, 400)

    logout("Secretaria")

# ====== REGENTE ======
def test_regente():
    print("\n========== REGENTE (regente@uepanama.com) ==========")
    if not login("regente@uepanama.com", "123456", "Regente"):
        return
    me = cget("Auth", "Regente", "me", "/auth/me/", 200)
    if me: print(f"  Rol: {me.get('usuario',{}).get('rol')}")

    cget("Academico", "Regente", "dashboard", "/dashboard/", 200)
    cget("Estudiantes", "Regente", "students", "/students/", 200)
    cget("Estudiantes", "Regente", "enrollment_search", "/enrollment/search/", 403, {"ci": "10000001"})
    cget("Calificaciones", "Regente", "grades_page", "/grades/page/", 200)
    cget("Calificaciones", "Regente", "grades", "/grades/", 200, {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
    cget("Calificaciones", "Regente", "actividades", "/actividades/", 403, {"docente_asignacion_id": DA_ID})
    cget("Asistencias", "Regente", "attendance_dashboard", "/attendance/dashboard/", 200)
    cget("Asistencias", "Regente", "licencias", "/licencias/", 200)
    cget("Reportes", "Regente", "reports", "/reports/", 200, {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
    cget("Reportes", "Regente", "reports_history", "/reports/history/", 403)
    cget("Reportes", "Regente", "report_card", "/report-card/", 200, {"estudiante_id": EST_ID})
    cget("Academico", "Regente", "courses", "/courses/", 200)
    cget("Academico", "Regente", "asignaciones", "/courses/asignaciones/", 200)
    cget("Academico", "Regente", "schedules", "/schedules/", 200)
    cget("Academico", "Regente", "docentes", "/docentes/", 200)
    cget("Estudiantes", "Regente", "tutores", "/tutores/", 200)
    cget("Academico", "Regente", "notificaciones", "/notificaciones/", 200)

    # DENIED
    cget("Asistencias", "Regente", "attendance_denied", "/attendance/", 403, {"docente_asignacion_id": DA_ID})
    cget("Asistencias", "Regente", "attendance_admin_denied", "/attendance/admin/", 403)
    cget("Academico", "Regente", "periodos_denied", "/periodos/", 403)
    cget("Academico", "Regente", "dimension_config_denied", "/dimension-config/", 403)
    cget("Academico", "Regente", "cierre_denied", "/cierre/", 403)
    cget("Estudiantes", "Regente", "students_export_denied", "/students/export/", 403)
    cget("Estudiantes", "Regente", "inscripciones_denied", "/inscripciones/", 403)
    cget("Estudiantes", "Regente", "enrollment_catalogs_denied", "/enrollment/catalogs/", 403)
    cget("Reportes", "Regente", "report_card_consolidado", "/report-card/consolidado/", 200, timeout=TIMEOUT_SLOW)

    cpost("Asistencias", "Regente", "create_licencia", "/licencias/", {
        "estudiante_id": EST_ID, "motivo": "Enfermedad",
        "fecha_inicio": "2026-06-01", "fecha_fin": "2026-06-03"
    }, 201)

    cpost("Estudiantes", "Regente", "enrollment_new_denied", "/enrollment/new/", {
        "ci": "88888888", "nombres": "QA Regente", "primer_apellido": "Test",
        "rude": f"QAR{int(time.time())}", "curso_id": 72, "gestion": 2026
    }, 403)

    logout("Regente")

# ====== DOCENTE ======
def test_docente():
    print("\n========== DOCENTE (docente1@uepanama.com) ==========")
    if not login("docente1@uepanama.com", "123456", "Docente"):
        return
    me = cget("Auth", "Docente", "me", "/auth/me/", 200)
    if me: print(f"  Rol: {me.get('usuario',{}).get('rol')}")

    cget("Academico", "Docente", "dashboard", "/dashboard/", 200)
    cget("Estudiantes", "Docente", "students", "/students/", 200)
    cget("Calificaciones", "Docente", "grades_page", "/grades/page/", 200)
    cget("Calificaciones", "Docente", "grades", "/grades/", 200, {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
    cget("Calificaciones", "Docente", "actividades", "/actividades/", 200, {"docente_asignacion_id": DA_ID})
    cget("Calificaciones", "Docente", "docente_status", "/grades/docente-status/", 403)
    cget("Asistencias", "Docente", "attendance", "/attendance/", 200, {"docente_asignacion_id": DA_ID})
    cget("Asistencias", "Docente", "attendance_dashboard", "/attendance/dashboard/", 200)
    cget("Asistencias", "Docente", "licencias", "/licencias/", 200)
    cget("Reportes", "Docente", "report_card", "/report-card/", 200, {"estudiante_id": EST_ID})
    cget("Academico", "Docente", "courses", "/courses/", 200)
    cget("Academico", "Docente", "asignaciones", "/courses/asignaciones/", 200)
    cget("Academico", "Docente", "schedules", "/schedules/", 200)
    cget("Academico", "Docente", "notificaciones", "/notificaciones/", 200)

    # DENIED
    cget("Academico", "Docente", "periodos_denied", "/periodos/", 403)
    cget("Academico", "Docente", "dimension_config_denied", "/dimension-config/", 403)
    cget("Academico", "Docente", "cierre_denied", "/cierre/", 403)
    cget("Estudiantes", "Docente", "enrollment_search_denied", "/enrollment/search/", 403, {"rude": "RUD2026001"})
    cget("Estudiantes", "Docente", "enrollment_catalogs_denied", "/enrollment/catalogs/", 403)
    cget("Estudiantes", "Docente", "students_export_denied", "/students/export/", 403)
    cget("Asistencias", "Docente", "attendance_admin_denied", "/attendance/admin/", 403)
    cget("Reportes", "Docente", "reports_denied", "/reports/", 403, {"docente_asignacion_id": DA_ID})
    cget("Reportes", "Docente", "reports_history_denied", "/reports/history/", 403)
    cget("Academico", "Docente", "config_denied", "/config/", 403)
    cget("Academico", "Docente", "docentes_denied", "/docentes/", 403)
    cget("Estudiantes", "Docente", "tutores_denied", "/tutores/", 403)
    cget("Estudiantes", "Docente", "inscripciones_denied", "/inscripciones/", 403)

    logout("Docente")

# ====== TUTOR ======
def test_tutor():
    print("\n========== TUTOR (tutor001@uepanama.com) ==========")
    if not login("tutor001@uepanama.com", "123456", "Tutor"):
        return
    me = cget("Auth", "Tutor", "me", "/auth/me/", 200)
    if me: print(f"  Rol: {me.get('usuario',{}).get('rol')}")

    cget("Academico", "Tutor", "dashboard", "/dashboard/", 200)

    cget("Academico", "Tutor", "periodos_denied", "/periodos/", 403)
    cget("Academico", "Tutor", "dimension_config_denied", "/dimension-config/", 403)
    cget("Academico", "Tutor", "cierre_denied", "/cierre/", 403)
    cget("Academico", "Tutor", "config_denied", "/config/", 403)
    cget("Academico", "Tutor", "docentes_denied", "/docentes/", 403)
    cget("Estudiantes", "Tutor", "tutores_denied", "/tutores/", 403)
    cget("Estudiantes", "Tutor", "inscripciones_denied", "/inscripciones/", 403)
    cget("Estudiantes", "Tutor", "students_export_denied", "/students/export/", 403)
    cget("Calificaciones", "Tutor", "grades_denied", "/grades/", 400)
    cget("Calificaciones", "Tutor", "actividades_denied", "/actividades/", 400)
    cget("Asistencias", "Tutor", "attendance_admin_denied", "/attendance/admin/", 403)
    cget("Asistencias", "Tutor", "licencias_denied", "/licencias/", 403)
    cget("Estudiantes", "Tutor", "enrollment_search_denied", "/enrollment/search/", 403, {"rude": "RUD2026001"})
    cget("Estudiantes", "Tutor", "enrollment_catalogs_denied", "/enrollment/catalogs/", 403)
    cget("Reportes", "Tutor", "reports_denied", "/reports/", 400)
    cget("Reportes", "Tutor", "reports_history_denied", "/reports/history/", 403)

    logout("Tutor")

# ====== ANONYMOUS ======
def test_anonymous():
    print("\n========== ANONYMOUS ==========")
    session.cookies.clear()
    cget("Auth", "Anon", "health", "/health/", 200)
    cget("Auth", "Anon", "dashboard_denied", "/dashboard/", 401)
    cget("Auth", "Anon", "students_denied", "/students/", 401)
    cget("Auth", "Anon", "courses_denied", "/courses/", 401)
    cget("Auth", "Anon", "grades_denied", "/grades/", 401)
    cget("Auth", "Anon", "attendance_denied", "/attendance/", 401)
    cget("Auth", "Anon", "reports_denied", "/reports/", 401)
    cget("Auth", "Anon", "docentes_denied", "/docentes/", 401)
    cget("Auth", "Anon", "periodos_denied", "/periodos/", 401)
    cget("Auth", "Anon", "schedules_denied", "/schedules/", 401)
    cget("Auth", "Anon", "licencias_denied", "/licencias/", 401)
    cget("Auth", "Anon", "notificaciones_denied", "/notificaciones/", 401)
    cget("Auth", "Anon", "config_denied", "/config/", 401)

if __name__ == "__main__":
    print("="*60)
    print("PANAMA QA AUDIT - Functional Testing Suite")
    print(f"Started: {datetime.now().isoformat()}")
    print(f"Base URL: {BASE}")
    print("="*60)

    print("\n[Warmup] Health check...")
    try:
        r = requests.get(f"{BASE}/health/", timeout=30)
        h = r.json()
        print(f"  Status: {h.get('status')}, DB: {h.get('database')}, {h.get('duration_ms')}ms")
    except Exception as e:
        print(f"  FAILED: {e}")
        sys.exit(1)

    test_director()
    test_secretaria()
    test_regente()
    test_docente()
    test_tutor()
    test_anonymous()

    result = A.summary()

    output = {
        "summary": {"total": result["total"], "passed": result["passed"], "failed": result["failed"]},
        "perf_issues": result["perf_issues"],
        "tests": result["tests"],
        "timestamp": datetime.now().isoformat()
    }
    path = "/app/core/tests/qa_audit_functional_results.json"
    with open(path, "w") as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\nResults saved to {path}")


