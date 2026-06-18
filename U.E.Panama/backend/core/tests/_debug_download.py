import requests
s = requests.Session()
r = s.post('http://localhost:8000/api/auth/login/', json={'email': 'director@uepanama.com', 'password': '123456'}, timeout=15)
print('login:', r.status_code)
# Test DOCX
r2 = s.get('http://localhost:8000/api/report-card/download/', params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'docx'}, timeout=30)
print('docx:', r2.status_code, 'type:', r2.headers.get('Content-Type'), 'size:', len(r2.content))
# Test PDF (should still fail without reportlab)
r3 = s.get('http://localhost:8000/api/report-card/download/', params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'pdf'}, timeout=30)
print('pdf:', r3.status_code)
# Test CSV export
r4 = s.get('http://localhost:8000/api/students/export/', params={'format': 'csv'}, timeout=15)
print('csv export:', r4.status_code)
# Test XLSX export  
r5 = s.get('http://localhost:8000/api/students/export/', params={'format': 'xlsx'}, timeout=15)
print('xlsx export:', r5.status_code, 'type:', r5.headers.get('Content-Type'))
