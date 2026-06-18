import sys
import django
from django.test import RequestFactory
from django.http import HttpResponse

# Monkey-patch the view to add logging
import core.views as v
_original = v.students_export_view

def _debug_view(request, *args, **kwargs):
    from rest_framework.request import Request as DRFRequest
    is_drf = isinstance(request, DRFRequest)
    fmt = request.query_params.get('format', 'json') if is_drf else request.GET.get('format', 'json')
    sys.stderr.write(f'DEBUG VIEW: fmt={fmt}, is_drf={is_drf}, user={getattr(request, "usuario", None)}\n')
    try:
        resp = _original._original_view_func(request, *args, **kwargs) if hasattr(_original, '_original_view_func') else _original(request, *args, **kwargs)
        sys.stderr.write(f'DEBUG VIEW RESULT: type={type(resp).__name__}, status={resp.status_code}\n')
        return resp
    except Exception as e:
        sys.stderr.write(f'DEBUG VIEW EXCEPTION: {type(e).__name__}: {e}\n')
        import traceback; traceback.print_exc()
        raise

# Just test the raw svc methods and raw Django HttpResponse
from core.services.students_export_service import StudentsExportService
from core.models import Usuarios

u = Usuarios.objects.get(email='director@uepanama.com')
svc = StudentsExportService()

# Test CSV
csv_content = svc.export_csv(u)
print(f'CSV content length: {len(csv_content)}, type: {type(csv_content).__name__}')

# Test raw HttpResponse
hr = HttpResponse(csv_content, content_type='text/csv; charset=utf-8')
hr['Content-Disposition'] = 'attachment; filename="test.csv"'
print(f'HttpResponse: status={hr.status_code}, type={type(hr).__name__}')

# Test XLSX
xlsx_content = svc.export_xlsx(u)
print(f'XLSX content length: {len(xlsx_content)}, type: {type(xlsx_content).__name__}')
hr2 = HttpResponse(xlsx_content, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
hr2['Content-Disposition'] = 'attachment; filename="test.xlsx"'
print(f'HttpResponse XLSX: status={hr2.status_code}')
