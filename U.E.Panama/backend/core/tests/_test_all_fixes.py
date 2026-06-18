import requests, time
s = requests.Session()

# Login
r = s.post('http://localhost:8000/api/auth/login/', 
           json={'email': 'secretaria@uepanama.com', 'password': '123456'}, timeout=30)
print('login:', r.status_code)
time.sleep(0.3)

# Test CSV export (was 404)
r = s.get('http://localhost:8000/api/students/export/?format=csv', timeout=30)
print(f'CSV export: {r.status_code}', end='')
if r.status_code == 200:
    print(f' type={r.headers.get("Content-Type")} size={len(r.content)}')
else:
    print(f' {r.text[:100]}')

# Test XLSX export (was 404)
r = s.get('http://localhost:8000/api/students/export/?format=xlsx', timeout=30)
print(f'XLSX export: {r.status_code}', end='')
if r.status_code == 200:
    print(f' type={r.headers.get("Content-Type")} size={len(r.content)}')
else:
    print(f' {r.text[:100]}')

# Test DOCX download (was IndexError 500)
r = s.get('http://localhost:8000/api/report-card/download/',
          params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'docx'}, timeout=30)
print(f'DOCX download: {r.status_code}', end='')
if r.status_code == 200:
    print(f' type={r.headers.get("Content-Type")} size={len(r.content)}')
else:
    print(f' {r.text[:100]}')

# Test PDF (should be 400 unsupported)
r = s.get('http://localhost:8000/api/report-card/download/',
          params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'pdf'}, timeout=30)
print(f'PDF download: {r.status_code} {r.text[:100]}')

# Test default format (should be docx now)
r = s.get('http://localhost:8000/api/report-card/download/',
          params={'estudiante_id': 885, 'gestion': 2026}, timeout=30)
print(f'Default download: {r.status_code}', end='')
if r.status_code == 200:
    print(f' type={r.headers.get("Content-Type")} size={len(r.content)}')
else:
    print(f' {r.text[:100]}')
