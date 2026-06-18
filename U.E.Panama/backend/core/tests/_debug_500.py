import requests, re
s = requests.Session()
r = s.post('http://localhost:8000/api/auth/login/', json={'email': 'director@uepanama.com', 'password': '123456'}, timeout=15)
print('login:', r.status_code)

# Test DOCX
r2 = s.get('http://localhost:8000/api/report-card/download/', params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'docx'}, timeout=15)
print(f'docx status: {r2.status_code} type: {r2.headers.get("Content-Type")}')
if r2.status_code == 500:
    print(r2.text[:2000])

# Test PDF
r3 = s.get('http://localhost:8000/api/report-card/download/', params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'pdf'}, timeout=15)
print(f'pdf status: {r3.status_code} type: {r3.headers.get("Content-Type")}')
if r3.status_code == 500:
    print(r3.text[:2000])

# Test students/export
r4 = s.get('http://localhost:8000/api/students/export/', params={'format': 'csv'}, timeout=15)
print(f'students/export csv status: {r4.status_code} type: {r4.headers.get("Content-Type")} body: {r4.text[:200]}')
