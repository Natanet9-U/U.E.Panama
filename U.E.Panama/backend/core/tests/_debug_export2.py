import requests, re
s = requests.Session()
headers = {'User-Agent': 'Mozilla/5.0'}
r = s.post('http://localhost:8000/api/auth/login/', 
           json={'email': 'director@uepanama.com', 'password': '123456'},
           headers=headers, timeout=15)
print('login:', r.status_code)
print('cookies:', dict(s.cookies))

# Test all three formats
for fmt in ['json', 'csv', 'xlsx']:
    r2 = s.get(f'http://localhost:8000/api/students/export/?format={fmt}', 
               headers=headers, timeout=30)
    print(f'\n{fmt}: status={r2.status_code}')
    if r2.status_code != 200:
        print(f'  body: {r2.text[:200]}')

# Let's try with XMLHttpRequest-like headers (maybe it's a CSRF issue)
print('\n--- With X-Requested-With ---')
r3 = s.get('http://localhost:8000/api/students/export/?format=csv',
           headers={**headers, 'X-Requested-With': 'XMLHttpRequest', 'Referer': 'http://localhost:8000/'},
           timeout=30)
print(f'CSV w/ X-Requested-With: status={r3.status_code}, body={r3.text[:200]}')
