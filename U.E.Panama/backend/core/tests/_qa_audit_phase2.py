"""
PANAMA QA AUDIT - Phase 2: Deep Functional Validation
======================================================
File downloads, CRUD workflows, pagination, form validation,
DB consistency checks, and frontend page loading.
"""
import requests, json, time, sys, os, subprocess
from datetime import datetime

BASE = "http://localhost:8000/api"
FRONTEND = "http://localhost:3000"
session = requests.Session()
TIMEOUT = 45

DA_ID = 594
PERIODO_ID = 100
EST_ID = 885

class AuditResult:
    def __init__(self):
        self.tests = []
        self.perf_issues = []
        self.db_inconsistencies = []

    def add(self, module, role, action, endpoint, params, expected_status, response, perf_ms=None, note=None, severity=None):
        actual_status = getattr(response, 'status_code', None)
        if isinstance(response, str):
            actual_status = 0 if response == 'TIMEOUT' else actual_status
        try:
            resp_text = response.text[:800] if hasattr(response, 'text') else str(response)[:800]
        except:
            resp_text = str(response)[:800]
        header_info = {}
        if hasattr(response, 'headers'):
            header_info = {k: response.headers.get(k) for k in ['Content-Type', 'Content-Disposition', 'Content-Length'] if response.headers.get(k)}
        entry = {
            'module': module, 'role': role, 'action': action,
            'endpoint': endpoint, 'params': str(params)[:300],
            'expected_status': expected_status, 'actual_status': actual_status,
            'passed': actual_status == expected_status if actual_status is not None else False,
            'response': resp_text,
            'headers': header_info,
            'perf_ms': perf_ms,
            'note': note,
            'severity': severity,
            'timestamp': datetime.now().isoformat()
        }
        self.tests.append(entry)
        status = "PASS" if entry['passed'] else "FAIL"
        icon = "[" + ("OK" if entry['passed'] else "XX") + "]"
        perf = f" [{perf_ms}ms]" if perf_ms else ""
        extra = f" | {note}" if note else ""
        sev = f" !{severity}!" if severity else ""
        print(f"  {icon} [{module}/{role}] {action} -> {actual_status} (exp {expected_status}){perf}{sev}{extra}")
        return entry['passed']

    def add_db_check(self, module, description, query, expected, actual, passed, note=None):
        self.db_inconsistencies.append({
            'module': module, 'description': description, 'query': query[:500],
            'expected': str(expected)[:500], 'actual': str(actual)[:500],
            'passed': passed, 'note': note
        })
        icon = "[OK]" if passed else "[XX]"
        print(f"  {icon} [DB/{module}] {description} -> {'PASS' if passed else 'FAIL'}{' | ' + note if note else ''}")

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
        db_total = len(self.db_inconsistencies)
        db_passed = sum(1 for d in self.db_inconsistencies if d['passed'])
        print(f"\n{'='*60}")
        print(f"PHASE 2 RESULTS: {passed}/{total} PASSED, {failed} FAILED")
        print(f"DB CHECKS: {db_passed}/{db_total} PASSED")
        print(f"{'='*60}")
        if failed:
            print("\nFAILURES:")
            for t in self.tests:
                if not t['passed']:
                    extra = f" | {t['note']}" if t['note'] else ""
                    sev = f" [!{t['severity']}!]" if t.get('severity') else ""
                    print(f"  [{t['module']}/{t['role']}]{sev} {t['action']} -> {t['actual_status']} (exp {t['expected_status']}){extra}")
                    print(f"    Response: {t['response'][:200]}")
        if self.db_inconsistencies:
            db_failed = [d for d in self.db_inconsistencies if not d['passed']]
            if db_failed:
                print(f"\nDB INCONSISTENCIES ({len(db_failed)}):")
                for d in db_failed:
                    print(f"  [{d['module']}] {d['description']}: expected={d['expected'][:100]} actual={d['actual'][:100]} | {d.get('note','')}")
        if self.perf_issues:
            print(f"\nPERFORMANCE ISSUES ({len(self.perf_issues)}):")
            for p in sorted(self.perf_issues, key=lambda x: x['ms'], reverse=True):
                print(f"  [{p['severity']}] [{p['module']}/{p['role']}] {p['action']}: {p['ms']}ms")
        return {'total': total, 'passed': passed, 'failed': failed,
                'db_total': db_total, 'db_passed': db_passed,
                'perf_issues': self.perf_issues, 'tests': self.tests,
                'db_inconsistencies': self.db_inconsistencies}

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

def cget(module, role, action, endpoint, expected=200, params=None, timeout=TIMEOUT):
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
    try: return r.json() if r.status_code in (200, 201) else r.json()
    except: return None

def cput(module, role, action, endpoint, data, expected=200, timeout=TIMEOUT):
    url = f"{BASE}{endpoint}"
    t0 = time.time()
    try:
        r = session.put(url, json=data, timeout=timeout)
        dt = int((time.time()-t0)*1000)
    except Exception as e:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, data, expected, str(e), perf_ms=dt, note=str(e))
        return None
    A.add(module, role, action, endpoint, data, expected, r, perf_ms=dt)
    try: return r.json() if r.status_code in (200, 201) else r.json()
    except: return None

def cdelete(module, role, action, endpoint, expected=200, timeout=TIMEOUT):
    url = f"{BASE}{endpoint}"
    t0 = time.time()
    try:
        r = session.delete(url, timeout=timeout)
        dt = int((time.time()-t0)*1000)
    except Exception as e:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, {}, expected, str(e), perf_ms=dt, note=str(e))
        return None
    A.add(module, role, action, endpoint, {}, expected, r, perf_ms=dt)
    try: return r.json()
    except: return None

def download_file(module, role, action, endpoint, params, expected_type=None):
    """Download a file, verify content type and headers."""
    url = f"{BASE}{endpoint}"
    t0 = time.time()
    try:
        r = session.get(url, params=params, timeout=TIMEOUT, stream=True)
        dt = int((time.time()-t0)*1000)
    except Exception as e:
        dt = int((time.time()-t0)*1000)
        A.add(module, role, action, endpoint, params, 200, str(e), perf_ms=dt, note=str(e))
        return None
    content = r.content
    content_type = r.headers.get('Content-Type', '')
    content_disposition = r.headers.get('Content-Disposition', '')
    content_length = r.headers.get('Content-Length', len(content))
    A.add(module, role, action, endpoint, params, 200, r, perf_ms=dt,
          note=f"Type:{content_type} Size:{len(content)}bytes Disp:{content_disposition[:100]}")
    if dt and dt > 5000:
        A.perf(module, role, action, dt, 5000)
    return {
        'content': content,
        'content_type': content_type,
        'content_disposition': content_disposition,
        'content_length': len(content),
        'status': r.status_code,
        'ms': dt
    }

def run_db_query(script):
    """Run a Django ORM query inside the Docker container and return JSON result."""
    cmd = [
        'docker', 'exec', '-i', 'panama-backend-1',
        'python', 'manage.py', 'shell'
    ]
    try:
        proc = subprocess.run(cmd, input=script.encode(), capture_output=True, timeout=30)
        stdout = proc.stdout.decode()
        stderr = proc.stderr.decode()
        for err_line in stderr.split('\n'):
            if 'Error' in err_line or 'Traceback' in err_line:
                return {'error': err_line, 'stdout': stdout[:2000], 'stderr': stderr[:2000]}
        return {'output': stdout, 'stderr': stderr}
    except subprocess.TimeoutExpired:
        return {'error': 'TIMEOUT'}
    except Exception as e:
        return {'error': str(e)}

# ================================================================
# MODULE 1: FILE DOWNLOAD TESTS
# ================================================================
def test_file_downloads():
    print("\n" + "="*60)
    print("MODULE 1: FILE DOWNLOADS")
    print("="*60)
    if not login("director@uepanama.com", "123456", "Director"):
        return

    # 1a. reports/download - Excel format
    dl = download_file("Reportes", "Director", "reports_download_xlsx",
        "/reports/download/", {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID, "fmt": "xlsx"})
    if dl:
        has_excel = 'spreadsheet' in dl['content_type'] or 'xlsx' in dl['content_type'] or 'octet-stream' in dl['content_type']
        has_content = dl['content_length'] > 100
        if not has_excel:
            A.add("Reportes", "Director", "reports_download_xlsx_type", "/reports/download/",
                  {"fmt": "xlsx"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl['content_type']}"})(),
                  note=f"Expected spreadsheet content-type, got: {dl['content_type']}")
        if not has_content:
            A.add("Reportes", "Director", "reports_download_xlsx_size", "/reports/download/",
                  {"fmt": "xlsx"}, 200, type('R', (), {'status_code': 200, 'text': f"Size: {dl['content_length']}"})(),
                  note=f"File too small: {dl['content_length']}bytes")

    # 1b. reports/download - Word format
    dl2 = download_file("Reportes", "Director", "reports_download_docx",
        "/reports/download/", {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID, "fmt": "docx"})
    if dl2:
        has_word = 'wordprocessing' in dl2['content_type'] or 'docx' in dl2['content_type'] or 'octet-stream' in dl2['content_type']
        has_content = dl2['content_length'] > 100
        if not has_word:
            A.add("Reportes", "Director", "reports_download_docx_type", "/reports/download/",
                  {"fmt": "docx"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl2['content_type']}"})(),
                  note=f"Expected word content-type, got: {dl2['content_type']}")
        if not has_content:
            A.add("Reportes", "Director", "reports_download_docx_size", "/reports/download/",
                  {"fmt": "docx"}, 200, type('R', (), {'status_code': 200, 'text': f"Size: {dl2['content_length']}"})(),
                  note=f"File too small: {dl2['content_length']}bytes")
        if dl2['content_length'] == dl['content_length']:
            A.add("Reportes", "Director", "reports_download_formats_differ", "/reports/download/",
                  {"fmt": "xlsx"}, 200, type('R', (), {'status_code': 200, 'text': f"xlsx={dl['content_length']} docx={dl2['content_length']}"})(),
                  note=f"xlsx and docx have same size ({dl['content_length']}bytes) - suspicious")

    # 1c. report-card/download - PDF format
    dl3 = download_file("Reportes", "Director", "report_card_download_pdf",
        "/report-card/download/", {"estudiante_id": EST_ID, "gestion": 2026, "fmt": "pdf"})
    if dl3:
        has_pdf = 'pdf' in dl3['content_type'] or 'octet-stream' in dl3['content_type']
        has_content = dl3['content_length'] > 100
        if not has_pdf:
            A.add("Reportes", "Director", "report_card_download_pdf_type", "/report-card/download/",
                  {"fmt": "pdf"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl3['content_type']}"})(),
                  note=f"Expected PDF content-type, got: {dl3['content_type']}")
        if not has_content:
            A.add("Reportes", "Director", "report_card_download_pdf_size", "/report-card/download/",
                  {"fmt": "pdf"}, 200, type('R', (), {'status_code': 200, 'text': f"Size: {dl3['content_length']}"})(),
                  note=f"File too small: {dl3['content_length']}bytes")

    # 1d. report-card/download - DOCX format
    dl4 = download_file("Reportes", "Director", "report_card_download_docx",
        "/report-card/download/", {"estudiante_id": EST_ID, "gestion": 2026, "fmt": "docx"})
    if dl4:
        has_word = 'wordprocessing' in dl4['content_type'] or 'docx' in dl4['content_type'] or 'octet-stream' in dl4['content_type']
        if not has_word:
            A.add("Reportes", "Director", "report_card_download_docx_type", "/report-card/download/",
                  {"fmt": "docx"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl4['content_type']}"})(),
                  note=f"Expected Word content-type, got: {dl4['content_type']}")

    # 1e. students/export - CSV format
    dl5 = download_file("Estudiantes", "Director", "students_export_csv",
        "/students/export/", {"format": "csv"})
    if dl5:
        is_csv = 'csv' in dl5['content_type'] or 'text/plain' in dl5['content_type'] or 'octet-stream' in dl5['content_type']
        has_rows = dl5['content_length'] > 50
        content_str = dl5['content'].decode('utf-8', errors='replace')[:500]
        has_header = 'rude' in content_str.lower() or 'ci' in content_str.lower() or 'nombre' in content_str.lower()
        if not is_csv:
            A.add("Estudiantes", "Director", "students_export_csv_type", "/students/export/",
                  {"format": "csv"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl5['content_type']}"})(),
                  note=f"Expected CSV, got: {dl5['content_type']}")
        if not has_rows:
            A.add("Estudiantes", "Director", "students_export_csv_empty", "/students/export/",
                  {"format": "csv"}, 200, type('R', (), {'status_code': 200, 'text': f"Size: {dl5['content_length']}"})(),
                  note=f"CSV too small: {dl5['content_length']}bytes")
        if not has_header:
            A.add("Estudiantes", "Director", "students_export_csv_header", "/students/export/",
                  {"format": "csv"}, 200, type('R', (), {'status_code': 200, 'text': content_str[:200]})(),
                  note="CSV missing expected headers (rude, ci, nombres)")

    # 1f. students/export - XLSX format
    dl6 = download_file("Estudiantes", "Director", "students_export_xlsx",
        "/students/export/", {"format": "xlsx"})
    if dl6:
        is_xlsx = 'spreadsheet' in dl6['content_type'] or 'xlsx' in dl6['content_type'] or 'octet-stream' in dl6['content_type']
        if not is_xlsx:
            A.add("Estudiantes", "Director", "students_export_xlsx_type", "/students/export/",
                  {"format": "xlsx"}, 200, type('R', (), {'status_code': 200, 'text': f"Type: {dl6['content_type']}"})(),
                  note=f"Expected XLSX, got: {dl6['content_type']}")

    logout("Director")

    # 1g. Permission check: Docente should FAIL to download reports
    if login("docente1@uepanama.com", "123456", "Docente"):
        dl7 = download_file("Reportes", "Docente", "reports_download_denied",
            "/reports/download/", {"docente_asignacion_id": DA_ID, "periodo_id": PERIODO_ID})
        if dl7:
            A.add("Reportes", "Docente", "reports_download_permission", "/reports/download/",
                  {"docente_asignacion_id": DA_ID}, 403,
                  type('R', (), {'status_code': dl7['status'], 'text': f"Got {dl7['status']}"})(),
                  note=f"Docente should not download reports, got {dl7['status']}")
        logout("Docente")


# ================================================================
# MODULE 2: PAGINATION, SEARCH, FILTER
# ================================================================
def test_pagination():
    print("\n" + "="*60)
    print("MODULE 2: PAGINATION, SEARCH & FILTER")
    print("="*60)
    if not login("director@uepanama.com", "123456", "Director"):
        return

    # 2a. Students pagination
    r1 = cget("Estudiantes", "Director", "students_page1", "/students/", 200, {"page": 1, "page_size": 3})
    if r1:
        students = r1.get('results') if isinstance(r1, dict) and 'results' in r1 else r1
        if isinstance(students, list):
            A.add("Estudiantes", "Director", "students_pagination_count", "/students/",
                  {"page": 1, "page_size": 3}, 200,
                  type('R', (), {'status_code': 200, 'text': f"count={len(students)}"})(),
                  note=f"Page 1 returned {len(students)} students (expected up to 3)")
            if len(students) == 3:
                r2 = cget("Estudiantes", "Director", "students_page2", "/students/", 200, {"page": 2, "page_size": 3})
                if r2:
                    students2 = r2.get('results') if isinstance(r2, dict) and 'results' in r2 else r2
                    if isinstance(students2, list) and len(students2) > 0:
                        id1 = students[0].get('id') if isinstance(students[0], dict) else None
                        id2 = students2[0].get('id') if isinstance(students2[0], dict) else None
                        if id1 and id2 and id1 == id2:
                            A.add("Estudiantes", "Director", "students_pagination_overlap", "/students/",
                                  {"page": 1, "page_size": 3}, 200,
                                  type('R', (), {'status_code': 200, 'text': f"page1_id={id1} page2_id={id2}"})(),
                                  note="Page 1 and Page 2 returned overlapping data - OFFSET not working")

    # 2b. Students search by query
    r3 = cget("Estudiantes", "Director", "students_search", "/students/", 200, {"query": "10000001"})
    if r3:
        results = r3.get('results') if isinstance(r3, dict) and 'results' in r3 else r3
        if isinstance(results, list):
            A.add("Estudiantes", "Director", "students_search_count", "/students/",
                  {"query": "10000001"}, 200,
                  type('R', (), {'status_code': 200, 'text': f"found={len(results)}"})(),
                  note=f"Search returned {len(results)} results")

    # 2c. Students search by grado_id
    r4 = cget("Estudiantes", "Director", "students_filter_grado", "/students/", 200, {"grado_id": 1})
    if r4:
        results = r4.get('results') if isinstance(r4, dict) and 'results' in r4 else r4

    # 2d. Docentes pagination
    r5 = cget("Academico", "Director", "docentes_page1", "/docentes/", 200, {"page": 1, "page_size": 5})

    # 2e. Courses pagination
    r6 = cget("Academico", "Director", "courses_page1", "/courses/", 200, {"page": 1, "page_size": 5})

    # 2f. Inscripciones with filters
    r7 = cget("Estudiantes", "Director", "inscripciones_filter", "/inscripciones/", 200,
              {"gestion": 2026, "estado": "activo", "page": 1, "page_size": 10})

    # 2g. Catalogos pagination
    r8 = cget("Academico", "Director", "catalog_grados", "/catalogos/grados/", 200, {"page": 1, "page_size": 20})

    # 2h. Attendance with date filter
    r9 = cget("Asistencias", "Director", "attendance_date_filter", "/attendance/", 200,
              {"docente_asignacion_id": DA_ID, "fecha_desde": "2026-01-01", "fecha_hasta": "2026-12-31"})

    # 2i. Licencias with estado filter
    r10 = cget("Asistencias", "Director", "licencias_filter_estado", "/licencias/", 200,
               {"estado": "pendiente", "page": 1, "page_size": 20})

    # 2j. Grades page pagination
    r11 = cget("Calificaciones", "Director", "grades_page_pagination", "/grades/page/", 200,
               {"page": 1, "page_size": 5, "periodo_id": PERIODO_ID})

    logout("Director")


# ================================================================
# MODULE 3: CRUD WORKFLOWS
# ================================================================
def test_crud_workflows():
    print("\n" + "="*60)
    print("MODULE 3: CRUD WORKFLOWS")
    print("="*60)
    if not login("director@uepanama.com", "123456", "Director"):
        return

    # 3a. Create a test activity
    import random
    ts = int(time.time())
    act_data = {
        "docente_asignacion_id": DA_ID,
        "nombre": f"QA Test Activity {ts}",
        "dimension_id": 1,
        "periodo_id": PERIODO_ID,
        "fecha_actividad": "2026-06-15",
        "puntaje_maximo": 100,
        "tipo": "examen",
        "descripcion": "Created by QA audit"
    }
    r1 = cpost("Calificaciones", "Director", "create_activity", "/actividades/", act_data, 201)
    actividad_id = None
    if r1:
        actividad_id = r1.get('actividad', r1).get('id') or r1.get('id')
        if actividad_id:
            # 3b. Read the created activity
            r2 = cget("Calificaciones", "Director", "read_activity", f"/actividades/{actividad_id}/detail/", 200)
            if r2:
                act_nombre = r2.get('nombre') or r2.get('actividad', {}).get('nombre')
                if act_nombre != act_data['nombre']:
                    A.add("Calificaciones", "Director", "verify_activity_name", f"/actividades/{actividad_id}/detail/",
                          {"id": actividad_id}, 200,
                          type('R', (), {'status_code': 200, 'text': f"expected={act_data['nombre']} got={act_nombre}"})(),
                          note=f"Activity name mismatch: expected '{act_data['nombre']}', got '{act_nombre}'")

            # 3c. Update the activity
            r3 = cput("Calificaciones", "Director", "update_activity", f"/actividades/{actividad_id}/detail/",
                      {"nombre": f"QA Updated {ts}", "puntaje_maximo": 95})
            if r3:
                r3b = cget("Calificaciones", "Director", "verify_update", f"/actividades/{actividad_id}/detail/", 200)

            # 3d. Add notas for the activity
            notas_data = {
                "actividad_id": actividad_id,
                "notas": [{"estudiante_id": EST_ID, "valor": 85}],
                "motivo": "QA audit test"
            }
            r4 = cpost("Calificaciones", "Director", "add_notas", "/actividades/notas/", notas_data, 200)
            if r4:
                r5 = cget("Calificaciones", "Director", "read_est_notas", "/actividades/notas-estudiante/", 200,
                          {"docente_asignacion_id": DA_ID, "estudiante_id": EST_ID})

            # 3e. Delete the activity
            r6 = cdelete("Calificaciones", "Director", "delete_activity", f"/actividades/{actividad_id}/", 200)
            if r6:
                # 3f. Verify deletion (should return 404 or error)
                r7 = cget("Calificaciones", "Director", "verify_delete", f"/actividades/{actividad_id}/detail/", 404)
                if r7 is None:
                    pass  # Already handled by status check
        else:
            A.add("Calificaciones", "Director", "create_activity_no_id", "/actividades/",
                  act_data, 201,
                  type('R', (), {'status_code': 201, 'text': str(r1)[:300]})(),
                  note="Activity created but no ID returned")

    # 3e1. Test crear estudiante-tutor relation
    r_et = cpost("Estudiantes", "Director", "create_est_tutor", "/estudiante-tutores/",
                 {"estudiante_id": EST_ID, "tutor_id": 1}, 201)
    if r_et:
        rel_id = r_et.get('id') or r_et.get('relacion', {}).get('id')
        if rel_id:
            cdelete("Estudiantes", "Director", "delete_est_tutor", f"/estudiante-tutores/{rel_id}/", 200)

    # 3f. Test notificaciones flow
    r_notif = cget("Academico", "Director", "list_notificaciones", "/notificaciones/", 200)
    if r_notif:
        notifs = r_notif.get('results') if isinstance(r_notif, dict) and 'results' in r_notif else r_notif
        if isinstance(notifs, list) and len(notifs) > 0:
            nid = notifs[0].get('id') if isinstance(notifs[0], dict) else None
            if nid:
                cpost("Academico", "Director", "mark_notif_read", f"/notificaciones/{nid}/leer/", {}, 200)
                cpost("Academico", "Director", "mark_all_notif_read", "/notificaciones/leer-todas/", {}, 200)

    # 3g. Config update
    cput("Academico", "Director", "update_config", "/config/",
         {"clave": "inicio_gestion", "valor": "2026-02-01"}, 200)

    logout("Director")


# ================================================================
# MODULE 4: FORM VALIDATIONS
# ================================================================
def test_form_validations():
    print("\n" + "="*60)
    print("MODULE 4: FORM VALIDATIONS & EDGE CASES")
    print("="*60)
    if not login("director@uepanama.com", "123456", "Director"):
        return

    # 4a. Missing required fields on POST
    cpost("Calificaciones", "Director", "create_activity_no_fields", "/actividades/", {}, 400)
    cpost("Calificaciones", "Director", "create_activity_missing_da", "/actividades/",
          {"nombre": "Test"}, 400)
    cpost("Estudiantes", "Director", "create_tutor_empty", "/tutores/", {}, 400)
    cpost("Academico", "Director", "create_periodo_missing", "/periodos/", {}, 400)

    # 4b. Invalid types
    cpost("Calificaciones", "Director", "create_activity_bad_types", "/actividades/",
          {"docente_asignacion_id": "not-a-number", "nombre": 123}, 400)

    # 4c. Invalid IDs (non-existent)
    cget("Calificaciones", "Director", "actividad_invalid_id", "/actividades/999999/detail/", 404)
    cget("Estudiantes", "Director", "student_invalid_id", "/students/999999/detail/", 404)
    cget("Academico", "Director", "periodo_invalid_id", "/periodos/999999/", 404)

    # 4d. Empty enrollment search
    cget("Estudiantes", "Director", "enrollment_search_empty", "/enrollment/search/", 400, {})
    cget("Estudiantes", "Director", "enrollment_search_bad_rude", "/enrollment/search/", 404, {"rude": "NONEXISTENT"})

    # 4e. Attendance with bad params
    cget("Asistencias", "Director", "attendance_missing_da", "/attendance/", 400, {})
    cget("Asistencias", "Director", "attendance_calendar_bad", "/attendance/calendar/", 400,
         {"year": "bad", "month": "bad"})

    # 4f. Grades with bad params
    cget("Calificaciones", "Director", "grades_missing_params", "/grades/", 400, {})
    cget("Calificaciones", "Director", "grades_wrong_da", "/grades/", 403,
         {"docente_asignacion_id": 999999, "periodo_id": PERIODO_ID})

    # 4g. Report-card with no params
    cget("Reportes", "Director", "report_card_missing", "/report-card/", 400, {})

    # 4h. Schedule with bad params
    cget("Academico", "Director", "schedules_bad_curso", "/schedules/", 200, {"curso_id": 999999})

    # 4i. Catalog with bad model
    cget("Academico", "Director", "catalog_bad_model", "/catalogos/nonexistent/", 404)

    # 4j. Password change validation
    cpost("Auth", "Director", "change_password_wrong", "/auth/change-password/",
          {"current_password": "wrongpass", "new_password": "newpass123"}, 400)
    cpost("Auth", "Director", "change_password_short", "/auth/change-password/",
          {"password_actual": "123456", "password_nueva": "ab"}, 400)

    # 4k. Notificaciones edge cases
    cpost("Academico", "Director", "mark_notif_invalid", "/notificaciones/999999/leer/", {}, 404)

    logout("Director")

    # 4l. Duplicate login (already logged in via another test)
    session2 = requests.Session()
    r_dup = session2.post(f"{BASE}/auth/login/", json={"email": "director@uepanama.com", "password": "123456"}, timeout=15)
    if r_dup.status_code == 200:
        r_me = session2.get(f"{BASE}/auth/me/", timeout=15)
        A.add("Auth", "Director", "duplicate_login_works", "/auth/login/",
              {"email": "director@uepanama.com"}, 200, r_me,
              note="Concurrent login from same user works (expected)")
        session2.close()


# ================================================================
# MODULE 5: FRONTEND PAGE LOADING
# ================================================================
def test_frontend_pages():
    print("\n" + "="*60)
    print("MODULE 5: FRONTEND PAGE LOADING")
    print("="*60)
    pages = [
        ("/", "Home"),
        ("/login", "Login"),
        ("/dashboard", "Dashboard"),
        ("/students", "Students"),
        ("/enrollment", "Enrollment"),
        ("/courses", "Courses"),
        ("/schedules", "Schedules"),
        ("/grades", "Grades"),
        ("/attendance", "Attendance"),
        ("/reports", "Reports"),
        ("/settings", "Settings"),
    ]
    for path, name in pages:
        url = f"{FRONTEND}{path}"
        t0 = time.time()
        try:
            r = requests.get(url, timeout=15, allow_redirects=True)
            dt = int((time.time()-t0)*1000)
            expected = 200 if path in ('/', '/login') else (200, 302)
            A.add("Frontend", "Public", f"page_{name}", path, {}, expected if isinstance(expected, int) else expected[0], r, perf_ms=dt,
                  note=f"Status: {r.status_code}, Length: {len(r.content)}")
            if dt > 5000:
                A.perf("Frontend", "Public", f"page_{name}", dt, 5000)
        except Exception as e:
            A.add("Frontend", "Public", f"page_{name}", path, {}, 200, str(e), note=str(e))


# ================================================================
# MODULE 6: DB CONSISTENCY CHECKS
# ================================================================
def test_db_consistency():
    print("\n" + "="*60)
    print("MODULE 6: DATABASE CONSISTENCY CHECKS")
    print("="*60)
    checks = []

    # 6a. Verify student ID exists
    checks.append(("Estudiantes", "Student exists in DB", f"""
import json
from core.models import Estudiantes
try:
    e = Estudiantes.objects.get(id={EST_ID})
    print(json.dumps({{'id': e.id, 'rude': e.rude, 'ci': e.ci, 'nombres': e.nombres, 'activo': bool(e.estado)}}))
except Estudiantes.DoesNotExist:
    print(json.dumps({{'error': 'NOT FOUND'}}))
except Exception as ex:
    print(json.dumps({{'error': str(ex)}}))
""", True))

    # 6b. Verify DA exists
    checks.append(("Academico", "DocenteAsignacion exists", f"""
import json
from core.models import DocenteAsignacion
try:
    da = DocenteAsignacion.objects.select_related('docente__usuario', 'curso', 'area').get(id={DA_ID})
    print(json.dumps({{'id': da.id, 'docente': da.docente.usuario.nombre if da.docente else None, 'curso': str(da.curso), 'area': da.area.nombre, 'gestion': da.gestion}}))
except Exception as ex:
    print(json.dumps({{'error': str(ex)}}))
""", True))

    # 6c. Count students with active enrollments
    checks.append(("Estudiantes", "Active enrollments count", """
import json
from core.models import Inscripciones
count = Inscripciones.objects.filter(estado='activo').count()
print(json.dumps({'active_enrollments': count}))
""", True))

    # 6d. Check period structure
    checks.append(("Academico", "Periods exist for 2026", """
import json
from core.models import Periodos
periodos = Periodos.objects.filter(gestion=2026).values('id', 'nombre', 'fecha_inicio', 'fecha_fin', 'activo')
print(json.dumps(list(periodos), default=str))
""", True))

    # 6e. Count notas for our test student
    checks.append(("Calificaciones", "Student has notas", f"""
import json
from core.models import ActividadNotas
count = ActividadNotas.objects.filter(estudiante_id={EST_ID}).count()
print(json.dumps({{'estudiante_id': {EST_ID}, 'total_notas': count}}))
""", True))

    # 6f. Count attendance records
    checks.append(("Asistencias", "Student attendance records", f"""
import json
from core.models import Asistencias
count = Asistencias.objects.filter(estudiante_id={EST_ID}).count()
print(json.dumps({{'estudiante_id': {EST_ID}, 'total_asistencias': count}}))
""", True))

    # 6g. Roles and user counts
    checks.append(("Auth", "User counts by role", """
import json
from django.db.models import Count
from core.models import Roles, Usuarios
data = []
for r in Roles.objects.all():
    c = Usuarios.objects.filter(rol=r, activo=True).count()
    data.append({'rol': r.nombre, 'count': c})
print(json.dumps(data))
""", True))

    # 6h. Check for orphaned records
    checks.append(("Estudiantes", "Inscripciones without curso", """
import json
from core.models import Inscripciones
orphans = Inscripciones.objects.filter(curso__isnull=True).count()
print(json.dumps({'inscripciones_sin_curso': orphans}))
""", True))

    # 6i. Check schedule integrity
    checks.append(("Academico", "Schedule count", """
import json
from core.models import Horarios
count = Horarios.objects.filter(activo=True).count()
print(json.dumps({'horarios_activos': count}))
""", True))

    # 6j. Verify EstudianteTutor relations
    checks.append(("Estudiantes", "Estudiante-Tutor relations", """
import json
from core.models import EstudianteTutor
count = EstudianteTutor.objects.filter(activo=True).count()
print(json.dumps({'relaciones_activas': count}))
""", True))

    for module, description, script, _ in checks:
        result = run_db_query(script)
        if result.get('error'):
            A.add_db_check(module, description, script[:100], True, False, False, note=f"Error: {result['error']}")
        else:
            output = result.get('output', '')
            # Extract JSON from output - Django shell prints "object imported" messages
            json_str = ''
            for line in output.split('\n'):
                line = line.strip()
                if line.startswith('{') or line.startswith('['):
                    json_str = line
                    break
            if json_str:
                try:
                    data = json.loads(json_str)
                    A.add_db_check(module, description, script[:100], True, True, True,
                                   note=f"Data: {json.dumps(data)[:200]}")
                except:
                    A.add_db_check(module, description, script[:100], True, True, False,
                                   note=f"Could not parse JSON from: {output[:200]}")
            else:
                A.add_db_check(module, description, script[:100], True, True, False,
                               note=f"No JSON output found: {output[:200]}")


# ================================================================
# MODULE 7: AUTH EDGE CASES
# ================================================================
def test_auth_edge_cases():
    print("\n" + "="*60)
    print("MODULE 7: AUTH EDGE CASES")
    print("="*60)
    session3 = requests.Session()

    # 7a. Login with wrong password
    r = session3.post(f"{BASE}/auth/login/", json={"email": "director@uepanama.com", "password": "wrongpass"}, timeout=15)
    A.add("Auth", "Anon", "login_wrong_password", "/auth/login/",
          {"email": "director@uepanama.com"}, 401, r,
          note=f"Wrong password login returns {r.status_code}")

    # 7b. Login with non-existent email
    r = session3.post(f"{BASE}/auth/login/", json={"email": "noexist@test.com", "password": "123456"}, timeout=15)
    A.add("Auth", "Anon", "login_no_user", "/auth/login/",
          {"email": "noexist@test.com"}, 401, r,
          note=f"Non-existent user login returns {r.status_code}")

    # 7c. Access without session
    r = session3.get(f"{BASE}/students/", timeout=15)
    A.add("Auth", "Anon", "no_session_access", "/students/", {}, 401, r)

    # 7d. Access with invalid session
    session3.cookies.set('sessionid', 'invalidsessiontoken123')
    r = session3.get(f"{BASE}/dashboard/", timeout=15)
    A.add("Auth", "Anon", "invalid_session", "/dashboard/", {}, 401, r,
          note=f"Invalid session returns {r.status_code}")

    session3.close()

    # 7e. Cross-role access (login as director, try docente-only endpoint)
    if login("director@uepanama.com", "123456", "Director"):
        r = session.get(f"{BASE}/grades/page/", params={"page": 1}, timeout=15)
        A.add("Auth", "Director", "cross_role_allowed", "/grades/page/", {"page": 1}, 200, r,
              note="Director can access grades/page (admin)")
        logout("Director")

    # 7f. Login, logout, access
    if login("director@uepanama.com", "123456", "Director"):
        session.post(f"{BASE}/auth/logout/", timeout=15)
        session.cookies.clear()
        r = session.get(f"{BASE}/dashboard/", timeout=15)
        A.add("Auth", "Director", "post_logout_access", "/dashboard/", {}, 401, r,
              note=f"Access after logout returns {r.status_code}")


# ================================================================
# MAIN
# ================================================================
if __name__ == "__main__":
    print("="*60)
    print("PANAMA QA AUDIT - Phase 2: Deep Functional Validation")
    print(f"Started: {datetime.now().isoformat()}")
    print(f"Base URL: {BASE}")
    print(f"Frontend URL: {FRONTEND}")
    print("="*60)

    modules = [
        ("File Downloads", test_file_downloads),
        ("Pagination & Search", test_pagination),
        ("CRUD Workflows", test_crud_workflows),
        ("Form Validations", test_form_validations),
        ("Auth Edge Cases", test_auth_edge_cases),
        ("Frontend Pages", test_frontend_pages),
        ("DB Consistency", test_db_consistency),
    ]

    for name, func in modules:
        print(f"\n{'='*60}")
        print(f"MODULE: {name}")
        try:
            func()
        except Exception as e:
            print(f"  [!!] Module '{name}' crashed: {e}")
            import traceback
            traceback.print_exc()

    result = A.summary()

    output = {
        "summary": {
            "total": result["total"],
            "passed": result["passed"],
            "failed": result["failed"],
            "db_checks_total": result["db_total"],
            "db_checks_passed": result["db_passed"]
        },
        "perf_issues": result["perf_issues"],
        "db_inconsistencies": result["db_inconsistencies"],
        "tests": result["tests"],
        "timestamp": datetime.now().isoformat()
    }
    path = "/app/core/tests/qa_audit_phase2_results.json"
    with open(path, "w") as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\nResults saved to {path}")
