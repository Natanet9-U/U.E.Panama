import requests
s = requests.Session()
r = s.post('http://localhost:8000/api/auth/login/', 
           json={'email': 'secretaria@uepanama.com', 'password': '123456'}, timeout=15)
print('login:', r.status_code)

# Test CSV export
r2 = s.get('http://localhost:8000/api/students/export/?format=csv', timeout=30)
print(f'CSV: status={r2.status_code}')
if r2.status_code == 200:
    print(f'  type={r2.headers.get("Content-Type")}')
    print(f'  disposition={r2.headers.get("Content-Disposition")}')
    print(f'  body[:100]={r2.text[:100]}')
else:
    print(f'  body={r2.text[:200]}')

# Test XLSX export
r3 = s.get('http://localhost:8000/api/students/export/?format=xlsx', timeout=30)
print(f'XLSX: status={r3.status_code}')
if r3.status_code == 200:
    print(f'  type={r3.headers.get("Content-Type")}')
    print(f'  disposition={r3.headers.get("Content-Disposition")}')
    print(f'  size={len(r3.content)}')
else:
    print(f'  body={r3.text[:200]}')

# Test report-card download DOCX
r4 = s.get('http://localhost:8000/api/report-card/download/',
           params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'docx'}, timeout=30)
print(f'DOCX: status={r4.status_code}')
if r4.status_code == 200:
    print(f'  type={r4.headers.get("Content-Type")}')
    print(f'  disposition={r4.headers.get("Content-Disposition")}')
    print(f'  size={len(r4.content)}')
elif r4.status_code == 400:
    print(f'  body={r4.text[:200]}')
else:
    print(f'  body={r4.text[:200]}')

# Test report-card download PDF (should be 400 unsupported)
r5 = s.get('http://localhost:8000/api/report-card/download/',
           params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'pdf'}, timeout=30)
print(f'PDF: status={r5.status_code}')
print(f'  body={r5.text[:200]}')

# Test report-card download without fmt (default should be docx)
r6 = s.get('http://localhost:8000/api/report-card/download/',
           params={'estudiante_id': 885, 'gestion': 2026}, timeout=30)
print(f'Default: status={r6.status_code}')
if r6.status_code == 200:
    print(f'  type={r6.headers.get("Content-Type")}')
else:
    print(f'  body={r6.text[:200]}')

# Test rate limiter - trigger many failures
print('\n--- Rate limiter test ---')
for i in range(12):
    r7 = requests.post('http://localhost:8000/api/auth/login/',
                       json={'email': 'bad@email.com', 'password': 'wrong'}, timeout=15)
    print(f'  attempt {i+1}: {r7.status_code}', end='')
    if r7.status_code == 429:
        print(f' {r7.text[:100]}', end='')
    print()
    if r7.status_code == 429:
        break
