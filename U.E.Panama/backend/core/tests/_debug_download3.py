import requests
s = requests.Session()
r = s.post('http://localhost:8000/api/auth/login/', json={'email': 'director@uepanama.com', 'password': '123456'}, timeout=15)
print('login:', r.status_code)

# Test Phase 1's exact call (no format param)
r1 = s.get('http://localhost:8000/api/students/export/', timeout=15)
print('no format:', r1.status_code, r1.text[:100])

# Test with format=json
r2 = s.get('http://localhost:8000/api/students/export/?format=json', timeout=15)
print('format=json:', r2.status_code, r2.text[:100])

# Test with format=csv  
r3 = s.get('http://localhost:8000/api/students/export/?format=csv', timeout=15)
print('format=csv:', r3.status_code, r3.text[:200])

# Test with format=xlsx
r4 = s.get('http://localhost:8000/api/students/export/?format=xlsx', timeout=15)
print('format=xlsx:', r4.status_code, r4.text[:200])

# Test DOCX error details
r5 = s.get('http://localhost:8000/api/report-card/download/?estudiante_id=885&gestion=2026&fmt=docx', timeout=30)
print('docx:', r5.status_code)
if r5.status_code == 500:
    import re
    m = re.search(r'<table class="traceback">(.*?)</table>', r5.text, re.DOTALL)
    if m:
        tb = m.group(0)
        # Find the error line
        for line in tb.split('\n'):
            if 'exception_value' in line:
                print('ERR:', line[:300])
            if 'error' in line.lower() or 'Error' in line:
                pass  # skip html noise
        # Just print the first frame
        frames = re.findall(r'<code class="fname">([^<]+)</code>.*?<pre>([^<]+)</pre>', tb, re.DOTALL)
        for fname, code in frames[:5]:
            print(f'  {fname}: {code[:200]}')
