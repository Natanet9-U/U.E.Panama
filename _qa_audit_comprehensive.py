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
ASIG_ID = 1

class Audit:
    def __init__(self):
        self.results = []
        self.perf_issues = []
        self.start_time = datetime.now()

    def req(self, method, role, endpoint, action, expected, params=None, data=None, label=None, check_redirect=False):
        url = f'{BASE}{endpoint}'
        t0 = time.time()
        label = label or action
        try:
            if method.upper() == 'GET':
                r = session.get(url, params=params, timeout=REQ_TIMEOUT, allow_redirects=not check_redirect)
            elif method.upper() == 'POST':
                r = session.post(url, json=data, params=params, timeout=REQ_TIMEOUT)
            else:
                r = session.get(url, params=params, timeout=REQ_TIMEOUT)
            elapsed_ms = int((time.time() - t0) * 1000)
        except requests.Timeout:
            elapsed_ms = int((time.time() - t0) * 1000)
            self._record(role, endpoint, label, expected, 0, 'TIMEOUT', elapsed_ms, params)
            self._perf(role, endpoint, label, elapsed_ms, PERF_CRIT_MS, 'CRITICAL')
            return None
        except Exception as e:
            elapsed_ms = int((time.time() - t0) * 1000)
            self._record(role, endpoint, label, expected, 0, f'EXCEPTION: {e}', elapsed_ms, params)
            return None

        actual = r.status_code
        body = r.text[:500]
        self._record(role, endpoint, label, expected, actual, body, elapsed_ms, params)

        if elapsed_ms > PERF_CRIT_MS:
            self._perf(role, endpoint, label, elapsed_ms, PERF_CRIT_MS, 'CRITICAL')
        elif elapsed_ms > PERF_WARN_MS:
            self._perf(role, endpoint, label, elapsed_ms, PERF_WARN_MS, 'WARNING')

        return r

    def _record(self, role, endpoint, action, expected, actual, body, ms, params):
        passed = actual == expected
        self.results.append({
            'role': role, 'endpoint': endpoint, 'action': action,
            'expected': expected, 'actual': actual,
            'passed': passed, 'response_ms': ms,
            'body_truncated': body,
            'params': str(params)[:200]
        })
        icon = 'OK' if passed else 'XX'
        print(f'  [{icon}] [{role:12s}] {action:45s} -> {actual} (exp {expected}) [{ms:5d}ms]')

    def _perf(self, role, endpoint, action, ms, threshold, severity):
        self.perf_issues.append({
            'role': role, 'endpoint': endpoint, 'action': action,
            'ms': ms, 'threshold': threshold, 'severity': severity
        })
        print(f'  *** PERF [{severity}] [{role}] {action}: {ms}ms')

    def download(self, role, endpoint, action, params=None):
        url = f'{BASE}{endpoint}'
        t0 = time.time()
        try:
            r = session.get(url, params=params, timeout=REQ_TIMEOUT*2, stream=True)
            elapsed_ms = int((time.time() - t0) * 1000)
        except Exception as e:
            elapsed_ms = int((time.time() - t0) * 1000)
            self._record(role, endpoint, action, 200, 0, f'EXCEPTION: {e}', elapsed_ms, params)
            return None

        content = r.content
        ct = r.headers.get('Content-Type', '')
        size = len(content)
        body = f'[FILE] type={ct} size={size}bytes'
        self._record(role, endpoint, action, 200, r.status_code, body, elapsed_ms, params)

        if elapsed_ms > PERF_CRIT_MS:
            self._perf(role, endpoint, action, elapsed_ms, PERF_CRIT_MS, 'CRITICAL')
        elif elapsed_ms > PERF_WARN_MS:
            self._perf(role, endpoint, action, elapsed_ms, PERF_WARN_MS, 'WARNING')

        return {'content': content, 'type': ct, 'size': size, 'status': r.status_code}

    def login(self, email, password, role_label):
        t0 = time.time()
        try:
            r = session.post(f'{BASE}/auth/login/',
                json={'email': email, 'password': password}, timeout=15)
            ms = int((time.time() - t0) * 1000)
        except Exception as e:
            ms = int((time.time() - t0) * 1000)
            self._record('Auth', '/auth/login/', f'login_{role_label}', 200, 0, str(e), ms, {})
            return False
        ok = r.status_code == 200
        self._record('Auth', '/auth/login/', f'login_{role_label}', 200, r.status_code, r.text[:200], ms, {})
        return ok

    def logout(self, role_label):
        try:
            session.post(f'{BASE}/auth/logout/', timeout=15)
        except:
            pass
        session.cookies.clear()

    def health_check(self):
        try:
            h = requests.get(f'{BASE}/health/', timeout=30).json()
            print(f'  API: {h.get("status")}, DB: {h.get("database")}, {h.get("duration_ms")}ms')
            return True
        except Exception as e:
            print(f'  ERROR: API not reachable - {e}')
            return False

    def summary(self):
        total = len(self.results)
        passed = sum(1 for t in self.results if t['passed'])
        failed = total - passed

        print()
        print('='*70)
        print('  COMPREHENSIVE QA AUDIT REPORT')
        print(f'  Started: {self.start_time.isoformat()}')
        print(f'  Finished: {datetime.now().isoformat()}')
        print(f'  Duration: {(datetime.now() - self.start_time).total_seconds():.0f}s')
        print('='*70)
        print()
        print('  OVERALL SUMMARY')
        print('  ---------------')
        print(f'  Total Tests:  {total}')
        print(f'  Passed:       {passed}')
        print(f'  Failed:       {failed}')
        if total:
            print(f'  Pass Rate:    {passed/total*100:.1f}%')
        print()

        roles = sorted(set(r['role'] for r in self.results))
        print('  PER-ROLE BREAKDOWN')
        print('  ------------------')
        for role in roles:
            rt = [r for r in self.results if r['role'] == role]
            rp = sum(1 for r in rt if r['passed'])
            rf = len(rt) - rp
            print(f'  {role:15s}: {rp:3d}/{len(rt):3d} passed ({rf} failed)')
        print()

        if self.perf_issues:
            warns = [p for p in self.perf_issues if p['severity'] == 'WARNING']
            crits = [p for p in self.perf_issues if p['severity'] == 'CRITICAL']
            print('  PERFORMANCE ISSUES')
            print('  ------------------')
            print(f'  WARNING  (>3000ms):  {len(warns)}')
            print(f'  CRITICAL (>10000ms): {len(crits)}')
            if crits:
                print('  Critical endpoints:')
                for p in sorted(crits, key=lambda x: x['ms'], reverse=True)[:10]:
                    print(f'    [{p["ms"]:5d}ms] [{p["role"]}] {p["action"]}')
            if warns:
                print('  Warning endpoints (top 10):')
                for p in sorted(warns, key=lambda x: x['ms'], reverse=True)[:10]:
                    print(f'    [{p["ms"]:5d}ms] [{p["role"]}] {p["action"]}')
            print()

        if failed:
            print(f'  ALL FAILURES ({failed})')
            print('  ---------------')
            for t in self.results:
                if not t['passed']:
                    print(f'  [{t["role"]}] {t["action"]}')
                    print(f'    Endpoint: {t["endpoint"]}')
                    print(f'    Expected: {t["expected"]}, Actual: {t["actual"]}')
                    print(f'    Response: {t["body_truncated"][:200]}')
                    print()
            print()

        print('  RECOMMENDATIONS')
        print('  ---------------')
        recs = []
        if failed:
            recs.append(f'- Fix {failed} failing test(s)')
        if crits:
            recs.append(f'- Optimize {len(crits)} critically slow endpoint(s) (>10s)')
        if warns:
            recs.append(f'- Review {len(warns)} slow endpoint(s) (>3s)')
        recs.append('- Verify all 35 endpoints return correct status codes per role')
        recs.append('- Confirm file downloads produce valid, non-empty files')
        recs.append('- Check auth restrictions for anonymous/unauthenticated access')
        for r in recs:
            print(f'  {r}')
        print()
        print('='*70)

        return {'total': total, 'passed': passed, 'failed': failed}


def test_anonymous(audit):
    print()
    print('='*70)
    print('  ANONYMOUS (unauthenticated)')
    print('='*70)
    session.cookies.clear()
    endpoints = [
        ('/dashboard/', 'dashboard'),
        ('/students/', 'students_list'),
        ('/students/9999/detail/', 'student_detail'),
        ('/students/9999/history/', 'student_history'),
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
    audit.req('GET', role_label, '/enrollment/search/', 'enrollment_search', 403 if expect_enroll_search_403 else 200, {'query': 'test'})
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
    audit.req('GET', role_label, '/actividades/notas/', 'actividades_notas', 403 if expect_actividades_notas_403 else (200 if allow_actividades_notas else 403), {'actividad_id': 1})

    # 19-22. Attendance
    audit.req('GET', role_label, '/attendance/', 'attendance', 403 if expect_attendance_403 else (200 if allow_attendance else 403), {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/attendance/dashboard/', 'attendance_dashboard', 200 if allow_dashboard else 403)
    audit.req('GET', role_label, '/attendance/calendar/', 'attendance_calendar', 403 if expect_attendance_calendar_403 else (200 if allow_attendance_calendar else 403), {'asignacion_id': ASIG_ID})
    audit.req('GET', role_label, '/attendance/admin/', 'attendance_admin', 403 if expect_attendance_admin_403 else (200 if allow_attendance_admin else 403))

    # 23. Licencias
    audit.req('GET', role_label, '/licencias/', 'licencias', 403 if expect_licencias_403 else (200 if allow_licencias else 403))

    # 24. Schedules
    audit.req('GET', role_label, '/schedules/', 'schedules', 200 if allow_schedules else 403, {'grado_id': 1})

    # 25. Periodos
    audit.req('GET', role_label, '/periodos/', 'periodos', 403 if expect_periodos_403 else (200 if allow_periodos else 403))

    # 26. Dimension config
    audit.req('GET', role_label, '/dimension-config/', 'dimension_config', 403 if expect_dimension_403 else (200 if allow_dimension else 403))

    # 27. Cierre
    audit.req('GET', role_label, '/cierre/', 'cierre', 403 if expect_cierre_403 else (200 if allow_cierre else 403))

    # 28. Docentes
    audit.req('GET', role_label, '/docentes/', 'docentes', 403 if expect_docentes_403 else (200 if allow_docentes else 403))

    # 29-30. Reports
    audit.req('GET', role_label, '/reports/', 'reports', 403 if expect_reports_403 else (200 if allow_reports else 403))
    audit.req('GET', role_label, '/reports/history/', 'reports_history', 403 if expect_reports_history_403 else (200 if allow_reports_history else 403))

    # 31-33. Report card
    audit.req('GET', role_label, '/report-card/', 'report_card', 200 if allow_report_card else 403, {'estudiante_id': EST_ID})
    audit.req('GET', role_label, '/report-card/consolidado/', 'report_card_consolidado', 200 if allow_report_card_consolidado else 403)
    audit.req('GET', role_label, '/report-card/download/', 'report_card_download', 200 if allow_report_card_download else 403, {'estudiante_id': EST_ID, 'gestion': 2026, 'fmt': 'docx'})

    # 34. Config
    audit.req('GET', role_label, '/config/', 'config', 403 if expect_config_403 else (200 if allow_config else 403))

    # 35. Notificaciones
    audit.req('GET', role_label, '/notificaciones/', 'notificaciones', 200 if allow_notificaciones else 403)

    audit.logout(role_label)


def test_file_downloads(audit):
    print()
    print('='*70)
    print('  FILE DOWNLOAD VERIFICATION')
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


if __name__ == '__main__':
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
        allow_periodos=True, allow_dimension=True, allow_cierre=True)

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
        expect_periodos_403=True, expect_dimension_403=True,
        allow_cierre=True, expect_enroll_search_403=True)

    # Docente - limited access
    run_role_tests(audit, 'Docente', 'docente1@uepanama.com', '123456',
        allow_dashboard=True, allow_students=True,
        allow_students_detail=True, allow_students_history=True,
        allow_courses=True, allow_courses_detail=True, allow_courses_asignaciones=True,
        allow_grades_page=True, allow_grades=True,
        allow_actividades=True, allow_actividades_notas=True,
        allow_attendance=True, allow_attendance_calendar=True,
        allow_licencias=True, allow_schedules=True, allow_notificaciones=True,
        allow_report_card=True, allow_report_card_consolidado=False,
        allow_report_card_download=False,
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
        allow_attendance_admin=False, allow_reports=False, allow_reports_history=False)

    # Regente - moderate access
    run_role_tests(audit, 'Regente', 'regente@uepanama.com', '123456',
        allow_dashboard=True, allow_students=True,
        allow_students_detail=True, allow_students_history=True,
        allow_tutores_list=True, allow_courses=True,
        allow_courses_detail=True, allow_courses_asignaciones=True,
        allow_grades_page=True, allow_grades=True,
        allow_licencias=True, allow_schedules=True, allow_notificaciones=True,
        allow_reports=True, allow_report_card=True, allow_report_card_consolidado=True,
        allow_docentes=True,
        allow_report_card_download=False,
        expect_export_403=True, expect_config_403=True,
        expect_inscripciones_403=True, expect_periodos_403=True,
        expect_dimension_403=True, expect_cierre_403=True,
        expect_enroll_search_403=True, expect_enroll_catalogs_403=True,
        expect_attendance_admin_403=True, expect_reports_history_403=True,
        expect_attendance_403=True, expect_attendance_calendar_403=True,
        expect_actividades_400=True,
        allow_inscripciones_list=False, allow_est_tutores=False,
        allow_enroll_search=False, allow_enroll_catalogs=False,
        allow_export=False, allow_config=False,
        allow_periodos=False, allow_dimension=False, allow_cierre=False,
        allow_attendance=False, allow_attendance_calendar=False,
        allow_attendance_admin=False, allow_reports_history=False,
        expect_actividades_notas_403=True)

    # Tutor - very limited
    run_role_tests(audit, 'Tutor', 'tutor001@uepanama.com', '123456',
        allow_dashboard=True, allow_schedules=True, allow_notificaciones=True,
        expect_export_403=True, expect_config_403=True,
        expect_docentes_403=True, expect_tutores_403=True,
        expect_inscripciones_403=True, expect_periodos_403=True,
        expect_dimension_403=True, expect_cierre_403=True,
        expect_enroll_search_403=True, expect_enroll_catalogs_403=True,
        expect_attendance_admin_403=True, expect_reports_403=True,
        expect_reports_history_403=True,
        expect_grades_400=True, expect_actividades_400=True,
        expect_attendance_403=True, expect_attendance_calendar_403=True,
        expect_licencias_403=True,
        allow_students=False, allow_students_detail=False, allow_students_history=False,
        allow_tutores_list=False, allow_inscripciones_list=False, allow_est_tutores=False,
        allow_courses=False, allow_courses_detail=False, allow_courses_asignaciones=False,
        allow_grades_page=False, allow_grades=False,
        allow_actividades=False, allow_actividades_notas=False,
        allow_attendance=False, allow_attendance_calendar=False,
        allow_attendance_admin=False, allow_licencias=False,
        allow_reports=False, allow_reports_history=False,
        allow_report_card=False, allow_report_card_consolidado=False,
        allow_report_card_download=False,
        allow_enroll_search=False, allow_enroll_catalogs=False,
        allow_export=False, allow_config=False, allow_docentes=False,
        allow_periodos=False, allow_dimension=False, allow_cierre=False,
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
