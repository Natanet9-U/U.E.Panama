#!/usr/bin/env python3
"""PANAMA Academic System - Comprehensive QA Audit Script"""
import requests, json, time, sys, os, io
from datetime import datetime

BASE = 'http://localhost:8000/api'
session = requests.Session()
REQ_TIMEOUT = 60

PERF_WARN_MS = 3000
PERF_CRIT_MS = 10000

EST_ID = 885
ASIG_ID = None  # Will be discovered dynamically
ACTIVIDAD_ID = None  # Will be discovered dynamically

class Audit:
    def __init__(self):
        self.results = []
        self.perf_issues = []
        self.start_time = datetime.now()

    def health_check(self):
        try:
            r = session.get(f'{BASE}/health/', timeout=15)
            d = r.json()
            ok = r.status_code == 200 and d.get('status') == 'ok'
            print(f"  API: {d.get('status','?')}, DB: {d.get('database','?')}, {d.get('response_time_ms','?'):.1f}ms" if ok else f"  HEALTH FAIL: {r.status_code}")
            return ok
        except Exception as e:
            print(f'  Health check failed: {e}')
            return False

    def login(self, email, password, label=None):
        lbl = f'login_{label}' if label else 'login'
        try:
            r = session.post(f'{BASE}/auth/login/', json={"email": email, "password": password}, timeout=15)
            d = r.json()
            ok = r.status_code == 200 and d.get('access')
            self.results.append({'role': 'Auth', 'action': lbl, 'actual': r.status_code, 'expected': 200, 'status': 'PASS' if ok else 'FAIL', 'ms': 0})
            return ok
        except Exception as e:
            self.results.append({'role': 'Auth', 'action': lbl, 'actual': -1, 'expected': 200, 'status': 'FAIL', 'ms': 0})
            return False

    def logout(self, label=None):
        lbl = f'logout_{label}' if label else 'logout'
        session.cookies.clear()
        session.headers.pop('Authorization', None)

    def req(self, method, role, path, action, expected, params=None, data=None, timeout=REQ_TIMEOUT):
        start = time.perf_counter()
        try:
            if method == 'GET':
                r = session.get(f'{BASE}{path}', params=params, timeout=timeout)
            elif method == 'POST':
                r = session.post(f'{BASE}{path}', json=data, timeout=timeout)
            elif method == 'PUT':
                r = session.put(f'{BASE}{path}', json=data, timeout=timeout)
            elif method == 'DELETE':
                r = session.delete(f'{BASE}{path}', timeout=timeout)
            else:
                r = session.get(f'{BASE}{path}', params=params, timeout=timeout)
            actual = r.status_code
            ms = round((time.perf_counter() - start) * 1000)
        except Exception as e:
            actual = -1
            ms = round((time.perf_counter() - start) * 1000)
        passed = actual == expected
        tag = '[XX]' if not passed else '[OK]'
        warn = '  *** PERF [WARNING]' if ms > PERF_WARN_MS else ''
        rpt_warn = '  *** PERF [CRITICAL]' if ms > PERF_CRIT_MS else ''
        perf_tag = warn or rpt_warn or ''
        if ms > PERF_WARN_MS:
            self.perf_issues.append(f'{role}/{action}: {ms}ms')
        line = f'  {tag} [{role:11s}] {action:42s} -> {actual} (exp {expected}) [{ms:4d}ms] {perf_tag}'
        print(line)
        self.results.append({
            'role': role, 'action': action,
            'actual': actual, 'expected': expected,
            'status': 'PASS' if passed else 'FAIL',
            'ms': ms
        })

    def download(self, role, path, action, params=None, timeout=60):
        start = time.perf_counter()
        try:
            r = session.get(f'{BASE}{path}', params=params, timeout=timeout)
            ms = round((time.perf_counter() - start) * 1000)
            content = r.content
            actual = r.status_code
        except Exception as e:
            ms = round((time.perf_counter() - start) * 1000)
            content = b''
            actual = -1
        passed = actual == 200 and len(content) > 0
        tag = '[XX]' if not passed else '[OK]'
        line = f'  {tag} [{role:11s}] {action:42s} -> {actual} (exp 200) [{ms:4d}ms]'
        if actual == 200:
            ct = r.headers.get('Content-Type', '?')
            line += f' [type={ct}, size={len(content)}b]'
        print(line)
        self.results.append({
            'role': role, 'action': action,
            'actual': actual, 'expected': 200,
            'status': 'PASS' if passed else 'FAIL',
            'ms': ms, 'size': len(content) if actual == 200 else 0
        })
        return {'status': actual, 'content': content, 'type': r.headers.get('Content-Type', '?') if actual == 200 else '', 'size': len(content)} if actual == 200 else {'status': actual, 'content': b'', 'type': '', 'size': 0}

    def summary(self):
        total = len(self.results)
        passed = sum(1 for r in self.results if r['status'] == 'PASS')
        failed = total - passed
        elapsed = (datetime.now() - self.start_time).total_seconds()
        print()
        print('='*70)
        print(f'  RESULTS:')
        print(f'    Total tests:  {total}')
        print(f'    Passed:       {passed}')
        print(f'    Failed:       {failed}')
        print(f'    Pass rate:    {passed*100//total if total > 0 else 0}%')
        elapsed_min = elapsed / 60
        print(f'    Elapsed:      {elapsed_min:.1f} min ({elapsed:.0f}s)')
        print()
        if self.perf_issues:
            print('  PERFORMANCE ISSUES ({0} endpoints >{1}ms):'.format(len(self.perf_issues), PERF_WARN_MS))
            for pi in self.perf_issues:
                print(f'    - {pi}')
        else:
            print('  PERFORMANCE: All endpoints within threshold.')
        print()
        if failed:
            failures = [r for r in self.results if r['status'] == 'FAIL']
            print(f'  FAILURES ({len(failures)}):')
            for f in failures:
                print(f'    [{f["role"]}] {f["action"]}: got {f["actual"]}, expected {f["expected"]}')
        else:
            print('  ALL TESTS PASSED.')
        print('='*70)
        return {'total': total, 'passed': passed, 'failed': failed}

def test_anonymous(audit):
    endpoints = [
        ('/dashboard/', 'dashboard'),
        ('/students/', 'students_list'),
        (f'/students/{EST_ID}/detail/', 'student_detail'),
        (f'/students/{EST_ID}/history/', 'student_history'),
        ('/students/export/', 'students_export'),
        ('/tutores/', 'tutores'),
        ('/inscripciones/', 'inscripciones'),
        ('/estudiante-tutores/', 'estudiante_tutores'),
        ('/enrollment/search/', 'enrollment_search'),
        ('/enrollment/catalogs/', 'enrollment_catalogs'),
        ('/courses/', 'courses'),
        ('/courses/detail/', 'course_detail'),
        ('/courses/asignaciones/', 'courses_asignaciones'),
        ('/grades/page/', 'grades_page'),
        ('/grades/', 'grades'),
        ('/actividades/', 'actividades'),
        ('/actividades/notas/', 'actividades_notas'),
        ('/attendance/', 'attendance'),
        ('/attendance/dashboard/', 'attendance_dashboard'),
        ('/attendance/calendar/', 'attendance_calendar'),
        ('/attendance/admin/', 'attendance_admin'),
        ('/licencias/', 'licencias'),
        ('/schedules/', 'schedules'),
        ('/periodos/', 'periodos'),
        ('/dimension-config/', 'dimension_config'),
        ('/cierre/', 'cierre'),
        ('/docentes/', 'docentes'),
        ('/reports/', 'reports'),
        ('/reports/history/', 'reports_history'),
        ('/report-card/', 'report_card'),
        ('/report-card/consolidado/', 'report_card_consolidado'),
        ('/report-card/download/', 'report_card_download'),
        ('/config/', 'config'),
        ('/notificaciones/', 'notificaciones'),
    ]
    for ep, act in endpoints:
        audit.req('GET', 'Anonymous', ep, f'anon_{act}', 401)


def run_role_tests(audit, role_label, email, password,
                   allow_dashboard=True, allow_students=True,
                   allow_students_detail=True, allow_students_history=True,
                   allow_tutores_list=True, allow_inscripciones_list=True,
                   allow_est_tutores=True, allow_courses=True,
                   allow_courses_detail=True, allow_courses_asignaciones=True,
                   allow_grades_page=True, allow_grades=True,
                   allow_actividades=True, allow_actividades_notas=True,
                   allow_attendance=True, allow_attendance_calendar=True,
                   allow_attendance_admin=True, allow_licencias=True,
                   allow_schedules=True, allow_notificaciones=True,
                   allow_reports=True, allow_reports_history=True,
                   allow_report_card=True, allow_report_card_consolidado=True,
                   allow_report_card_download=True,
                   allow_enroll_search=True, allow_enroll_catalogs=True,
                   allow_export=True, allow_config=True, allow_docentes=True,
                   allow_periodos=True, allow_dimension=True, allow_cierre=True,
                   expect_export_403=False, expect_config_403=False,
                   expect_docentes_403=False, expect_tutores_403=False,
                   expect_inscripciones_403=False, expect_periodos_403=False,
                   expect_dimension_403=False, expect_cierre_403=False,
                   expect_enroll_search_403=False, expect_enroll_catalogs_403=False,
                   expect_attendance_admin_403=False,
                   expect_reports_403=False, expect_reports_history_403=False,
                   expect_attendance_403=False, expect_attendance_calendar_403=False,
                   expect_attendance_dashboard_403=False,
                   expect_licencias_403=False, expect_grades_400=False,
                   expect_actividades_400=False, expect_actividades_notas_403=False):
    print()
    print('='*70)
    print(f'  {role_label.upper()} ({email})')
    print('='*70)

    if not audit.login(email, password, role_label):
        print(f'  [!!] LOGIN FAILED')
        return

    # 1. Dashboard
    audit.req('GET', role_label, '/dashboard/', 'dashboard', 200 if allow_dashboard else 403)

    # 2-4. Students
    audit.req('GET', role_label, '/students/', 'students_list', 200 if allow_students else 403)
    audit.req('GET', role_label, f'/students/{EST_ID}/detail/', 'student_detail', 200 if allow_students_detail else 403)
    audit.req('GET', role_label, f'/students/{EST_ID}/history/', 'student_history', 200 if allow_students_history else 403)

    # 5-6. Export
    audit.req('GET', role_label, '/students/export/', 'students_export_csv', 403 if expect_export_403 else 200, {'format': 'csv'})
    audit.req('GET', role_label, '/students/export/', 'students_export_xlsx', 403 if expect_export_403 else 200, {'format': 'xlsx'})

    # 7. Tutores
    audit.req('GET', role_label, '/tutores/', 'tutores_list', 200 if allow_tutores_list else 403)

    # 8. Inscripciones
    audit.req('GET', role_label, '/inscripciones/', 'inscripciones_list', 200 if allow_inscripciones_list else 403)

    # 9. Estudiante-tutores
    audit.req('GET', role_label, '/estudiante-tutores/', 'estudiante_tutores', 200 if allow_est_tutores else 403)

    # 10-11. Enrollment
    audit.req('GET', role_label, '/enrollment/search/', 'enrollment_search', 403 if expect_enroll_search_403 else (200 if allow_enroll_search else 403), {'query': 'test'})
    audit.req('GET', role_label, '/enrollment/catalogs/', 'enrollment_catalogs', 200 if allow_enroll_catalogs else 403)

    # 12-14. Courses
    audit.req('GET', role_label, '/courses/', 'courses', 200 if allow_courses else 403)
    audit.req('GET', role_label, '/courses/detail/', 'course_detail', 200 if allow_courses_detail else 403, {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/courses/asignaciones/', 'courses_asignaciones', 200 if allow_courses_asignaciones else 403)

    # 15-16. Grades
    audit.req('GET', role_label, '/grades/page/', 'grades_page', 200 if allow_grades_page else 403, {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/grades/', 'grades', 400 if expect_grades_400 else (200 if allow_grades else 403), {'asignacion_id': ASIG_ID})

    # 17-18. Actividades
    audit.req('GET', role_label, '/actividades/', 'actividades', 400 if expect_actividades_400 else (200 if allow_actividades else 403), {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/actividades/notas/', 'actividades_notas', 403 if expect_actividades_notas_403 else (200 if allow_actividades_notas else 403), {'actividad_id': ACTIVIDAD_ID or 1})

    # 19-22. Attendance
    audit.req('GET', role_label, '/attendance/', 'attendance', 403 if expect_attendance_403 else (200 if allow_attendance else 403), {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/attendance/dashboard/', 'attendance_dashboard', 403 if expect_attendance_dashboard_403 else (200 if allow_dashboard else 403))
    audit.req('GET', role_label, '/attendance/calendar/', 'attendance_calendar', 403 if expect_attendance_calendar_403 else (200 if allow_attendance_calendar else 403), {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/attendance/admin/', 'attendance_admin', 403 if expect_attendance_admin_403 else (200 if allow_attendance_admin else 403))

    # 23. Licencias
    audit.req('GET', role_label, '/licencias/', 'licencias', 200 if allow_licencias else 403)

    # 24. Schedules
    audit.req('GET', role_label, '/schedules/', 'schedules', 200 if allow_schedules else 403)

    # 25-27. Periodos, Dimension, Cierre
    audit.req('GET', role_label, '/periodos/', 'periodos', 200 if allow_periodos else 403)
    audit.req('GET', role_label, '/dimension-config/', 'dimension_config', 200 if allow_dimension else 403)
    audit.req('GET', role_label, '/cierre/', 'cierre', 200 if allow_cierre else 403)

    # 28. Docentes
    audit.req('GET', role_label, '/docentes/', 'docentes', 200 if allow_docentes else 403)

    # 29-31. Reports
    audit.req('GET', role_label, '/reports/', 'reports', 403 if expect_reports_403 else (200 if allow_reports else 403))
    audit.req('GET', role_label, '/reports/history/', 'reports_history', 403 if expect_reports_history_403 else (200 if allow_reports_history else 403))

    # 32-34. Report-card
    audit.req('GET', role_label, '/report-card/', 'report_card', 200 if allow_report_card else 403, {'estudiante_id': EST_ID})
    audit.req('GET', role_label, '/report-card/consolidado/', 'report_card_consolidado', 200 if allow_report_card_consolidado else 403)
    audit.req('GET', role_label, '/report-card/download/', 'report_card_download', 200 if allow_report_card_download else 403, {'estudiante_id': EST_ID, 'gestion': 2026, 'fmt': 'docx'})

    # 35. Config
    audit.req('GET', role_label, '/config/', 'config', 403 if expect_config_403 else (200 if allow_config else 403))

    # 36. Notificaciones
    audit.req('GET', role_label, '/notificaciones/', 'notificaciones', 200 if allow_notificaciones else 403)

    audit.logout(role_label)


def test_file_downloads(audit):
    print()
    print('='*70)
    print('  FILE DOWNLOAD TESTS')
    print('='*70)

    if not audit.login('director@uepanama.com', '123456', 'Director'):
        return

    r_csv = audit.download('Director', '/students/export/', 'download_csv', {'format': 'csv'})
    if r_csv and r_csv['status'] == 200:
        has_header = b'rude' in r_csv['content'][:500].lower() or b'ci' in r_csv['content'][:500].lower() or b'nombre' in r_csv['content'][:500].lower()
        print(f'    CSV: type={r_csv["type"]}, size={r_csv["size"]}bytes, has_header={has_header}')
        if r_csv['size'] <= 0:
            print('    [!] EMPTY FILE - CSV exported but size=0')

    r_xlsx = audit.download('Director', '/students/export/', 'download_xlsx', {'format': 'xlsx'})
    if r_xlsx and r_xlsx['status'] == 200:
        print(f'    XLSX: type={r_xlsx["type"]}, size={r_xlsx["size"]}bytes')
        if r_xlsx['size'] <= 0:
            print('    [!] EMPTY FILE - XLSX exported but size=0')

    r_docx = audit.download('Director', '/report-card/download/', 'download_docx',
                            {'estudiante_id': EST_ID, 'gestion': 2026, 'fmt': 'docx'})
    if r_docx and r_docx['status'] == 200:
        print(f'    DOCX: type={r_docx["type"]}, size={r_docx["size"]}bytes')
        if r_docx['size'] <= 0:
            print('    [!] EMPTY FILE - DOCX exported but size=0')

    audit.logout('Director')

print()
print('='*70)
print('  PANAMA ACADEMIC SYSTEM - COMPREHENSIVE FUNCTIONAL AUDIT')
print('  Testing 35+ endpoints across 5 roles + anonymous + file downloads')
print('='*70)

audit = Audit()

print()
print('[Warmup] Health check...')
if not audit.health_check():
    sys.exit(1)

# Anonymous (expect 401 on all)
test_anonymous(audit)

# Discover valid IDs from the API
if audit.login('director@uepanama.com', '123456', 'id_discovery'):
    import json as _json
    try:
        r = session.get(f'{BASE}/courses/asignaciones/', timeout=15)
        if r.status_code == 200:
            data = _json.loads(r.text)
            asignaciones = data if isinstance(data, list) else data.get('asignaciones', data.get('results', []))
            if asignaciones and len(asignaciones) > 0:
                ASIG_ID = int(asignaciones[0].get('id', asignaciones[0])) if isinstance(asignaciones[0], dict) else int(asignaciones[0])
                print(f'  [Discovery] ASIG_ID={ASIG_ID}')
    except Exception as e:
        print(f'  [Discovery] Could not discover ASIG_ID: {e}')
    if not ASIG_ID:
        ASIG_ID = 1
        print(f'  [Discovery] Using default ASIG_ID={ASIG_ID}')
    # Discover valid actividad_id
    try:
        r = session.get(f'{BASE}/actividades/?asignacion_id={ASIG_ID}', timeout=15)
        if r.status_code == 200:
            data = _json.loads(r.text)
            actividades = data if isinstance(data, list) else data.get('actividades', data.get('results', []))
            if actividades and len(actividades) > 0:
                ACTIVIDAD_ID = int(actividades[0].get('id', actividades[0])) if isinstance(actividades[0], dict) else int(actividades[0])
                print(f'  [Discovery] ACTIVIDAD_ID={ACTIVIDAD_ID}')
    except Exception as e:
        print(f'  [Discovery] Could not discover ACTIVIDAD_ID: {e}')
    if not ACTIVIDAD_ID:
        ACTIVIDAD_ID = 1
        print(f'  [Discovery] Using default ACTIVIDAD_ID={ACTIVIDAD_ID}')
session.cookies.clear()

# Director - full access
run_role_tests(audit, 'Director', 'director@uepanama.com', '123456',
    allow_dashboard=True, allow_students=True,
    allow_students_detail=True, allow_students_history=True,
    allow_tutores_list=True, allow_inscripciones_list=True,
    allow_est_tutores=True, allow_courses=True,
    allow_courses_detail=True, allow_courses_asignaciones=True,
    allow_grades_page=True, allow_grades=True,
    allow_actividades=True, allow_actividades_notas=True,
    allow_attendance=True, allow_attendance_calendar=True,
    allow_attendance_admin=True, allow_licencias=True,
    allow_schedules=True, allow_notificaciones=True,
    allow_reports=True, allow_reports_history=True,
    allow_report_card=True, allow_report_card_consolidado=True,
    allow_report_card_download=True,
    allow_enroll_search=True, allow_enroll_catalogs=True,
    allow_export=True, allow_config=True, allow_docentes=True,
    allow_periodos=True, allow_dimension=True, allow_cierre=True,
    expect_enroll_search_403=True)

# Secretaria - most things, no periodos/dimension
run_role_tests(audit, 'Secretaria', 'secretaria@uepanama.com', '123456',
    allow_dashboard=True, allow_students=True,
    allow_students_detail=True, allow_students_history=True,
    allow_tutores_list=True, allow_inscripciones_list=True,
    allow_est_tutores=True, allow_courses=True,
    allow_courses_detail=True, allow_courses_asignaciones=True,
    allow_grades_page=True, allow_grades=True,
    allow_actividades=True, allow_actividades_notas=True,
    allow_attendance=True, allow_attendance_calendar=True,
    allow_attendance_admin=True, allow_licencias=True,
    allow_schedules=True, allow_notificaciones=True,
    allow_reports=True, allow_reports_history=True,
    allow_report_card=True, allow_report_card_consolidado=True,
    allow_report_card_download=True,
    allow_enroll_search=True, allow_enroll_catalogs=True,
    allow_export=True, allow_config=True, allow_docentes=True,
    allow_cierre=True)

# Docente - limited access
run_role_tests(audit, 'Docente', 'docente1@uepanama.com', '123456',
    allow_dashboard=True, allow_students=True,
    allow_students_detail=True, allow_students_history=True,
    allow_courses=True, allow_courses_detail=True, allow_courses_asignaciones=True,
    allow_grades_page=True, allow_grades=True,
    allow_actividades=True, allow_attendance=True,
    allow_licencias=True, allow_schedules=True,
    allow_notificaciones=True, allow_report_card=True,
    allow_report_card_download=True,
    expect_export_403=True, expect_config_403=True,
    expect_docentes_403=True, expect_tutores_403=True,
    expect_inscripciones_403=True, expect_periodos_403=True,
    expect_dimension_403=True, expect_cierre_403=True,
    expect_enroll_search_403=True, expect_enroll_catalogs_403=True,
    expect_attendance_admin_403=True, expect_reports_403=True,
    expect_reports_history_403=True,
    allow_tutores_list=False, allow_inscripciones_list=False, allow_est_tutores=False,
    allow_enroll_search=False, allow_enroll_catalogs=False,
    allow_export=False, allow_config=False, allow_docentes=False,
    allow_periodos=False, allow_dimension=False, allow_cierre=False,
    allow_attendance_admin=False, allow_reports=False, allow_reports_history=False,
    allow_actividades_notas=False,
    allow_report_card_consolidado=False,
    allow_attendance_calendar=False)

# Regente - moderate access
run_role_tests(audit, 'Regente', 'regente@uepanama.com', '123456',
    allow_dashboard=True, allow_students=True,
    allow_students_detail=True, allow_students_history=True,
    allow_tutores_list=True, allow_courses=True,
    allow_courses_asignaciones=True,
    allow_grades_page=True, allow_grades=True,
    allow_licencias=True, allow_schedules=True, allow_notificaciones=True,
    allow_reports=True, allow_report_card=True, allow_report_card_consolidado=True,
    allow_docentes=True, allow_report_card_download=True,
    allow_config=True, allow_est_tutores=True,
    allow_enroll_catalogs=True, allow_attendance_calendar=True,
    expect_export_403=True,
    expect_inscripciones_403=True, expect_periodos_403=True,
    expect_dimension_403=True, expect_cierre_403=True,
    expect_enroll_search_403=True,
    expect_reports_history_403=True,
    allow_inscripciones_list=False,
    allow_enroll_search=False,
    allow_export=False,
    allow_periodos=False, allow_dimension=False, allow_cierre=False,
    allow_reports_history=False,
    allow_courses_detail=False, allow_attendance=False, allow_attendance_admin=False,
    expect_actividades_notas_403=True)

# Tutor - very limited
run_role_tests(audit, 'Tutor', 'tutor001@uepanama.com', '123456',
    allow_students=True, allow_courses=True,
    allow_courses_asignaciones=True, allow_grades_page=True,
    allow_notificaciones=True, allow_dashboard=True,
    expect_attendance_dashboard_403=True,
    expect_export_403=True, expect_config_403=True,
    expect_docentes_403=True, expect_tutores_403=True,
    expect_inscripciones_403=True, expect_periodos_403=True,
    expect_dimension_403=True, expect_cierre_403=True,
    expect_enroll_search_403=True, expect_enroll_catalogs_403=True,
    expect_attendance_admin_403=True, expect_reports_403=True,
    expect_reports_history_403=True,
    expect_attendance_403=True, expect_attendance_calendar_403=True,
    expect_licencias_403=True,
    allow_students_detail=False, allow_students_history=False,
    allow_tutores_list=False, allow_inscripciones_list=False, allow_est_tutores=False,
    allow_courses_detail=False,
    allow_grades=False,
    allow_actividades=False, allow_actividades_notas=False,
    allow_attendance=False, allow_attendance_calendar=False,
    allow_attendance_admin=False, allow_licencias=False,
    allow_reports=False, allow_reports_history=False,
    allow_report_card=False, allow_report_card_consolidado=False,
    allow_report_card_download=False,
    allow_enroll_search=False, allow_enroll_catalogs=False,
    allow_export=False, allow_config=False, allow_docentes=False,
    allow_periodos=False, allow_dimension=False, allow_cierre=False,
    allow_schedules=False,
    expect_actividades_notas_403=True)

# File download tests
test_file_downloads(audit)

result = audit.summary()

output_path = '/app/core/tests/qa_audit_comprehensive_results.json'
with open(output_path, 'w') as f:
    json.dump({
        'summary': {'total': result['total'], 'passed': result['passed'], 'failed': result['failed']},
        'perf_issues': audit.perf_issues,
        'tests': audit.results,
        'timestamp': datetime.now().isoformat()
    }, f, indent=2, default=str)
print(f'\nResults saved to {output_path}')
