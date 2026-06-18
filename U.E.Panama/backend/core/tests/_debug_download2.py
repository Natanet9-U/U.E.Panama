import requests, re
s = requests.Session()
r = s.post('http://localhost:8000/api/auth/login/', json={'email': 'director@uepanama.com', 'password': '123456'}, timeout=15)
print('login:', r.status_code)

# DOCX
r2 = s.get('http://localhost:8000/api/report-card/download/', params={'estudiante_id': 885, 'gestion': 2026, 'fmt': 'docx'}, timeout=30)
print('docx status:', r2.status_code)
if r2.status_code == 500:
    html = r2.text
    # Extract error message
    m = re.search(r'ModuleNotFoundError|PackageNotFoundError|ValueError|KeyError|AttributeError|TypeError', html)
    if m:
        print('Error type:', m.group(0))
    # Find traceback lines with the real error
    for line in html.split('\n'):
        if 'Exception' in line or 'Error' in line:
            if 'exception_value' in line:
                print('Exception:', line[:500])
        if 'File "' in line and 'report_card' in line.lower():
            print('Stack:', line[:200])

# CSV
r3 = s.get('http://localhost:8000/api/students/export/', params={'format': 'csv'}, timeout=15)
print('\ncsv status:', r3.status_code, 'body:', r3.text[:200])

# Check if it's a routing issue - try /students/export (no trailing slash)
r4 = s.get('http://localhost:8000/api/students/export', params={'format': 'csv'}, timeout=15, allow_redirects=False)
print('csv (no slash) status:', r4.status_code, 'location:', r4.headers.get('Location',''))
