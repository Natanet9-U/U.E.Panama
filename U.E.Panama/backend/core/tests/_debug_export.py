import requests, re
s = requests.Session()
# Use browser-like headers
headers = {'User-Agent': 'Mozilla/5.0'}
r = s.post('http://localhost:8000/api/auth/login/', 
           json={'email': 'director@uepanama.com', 'password': '123456'},
           headers=headers, timeout=15)
print('login:', r.status_code)

# Test CSV with detailed debugging
r2 = s.get('http://localhost:8000/api/students/export/?format=csv', 
           headers=headers, timeout=30)
print(f'\nCSV status: {r2.status_code}')
print(f'CSV headers: {dict(r2.headers)}')
print(f'CSV body (first 300): {r2.text[:300]}')

# Test XLSX  
r3 = s.get('http://localhost:8000/api/students/export/?format=xlsx',
           headers=headers, timeout=30)
print(f'\nXLSX status: {r3.status_code}')
print(f'XLSX headers: {dict(r3.headers)}')
print(f'XLSX body (first 300): {r3.text[:300]}')
