"""Debug CSV/XLSX 404 by checking container logs and making raw HTTP request."""

import http.client
import json

# Login
conn = http.client.HTTPConnection("localhost", 8000)
body = json.dumps({"email": "director@uepanama.com", "password": "123456"})
conn.request("POST", "/api/auth/login/", body, {"Content-Type": "application/json"})
resp = conn.getresponse()
print("login:", resp.status)
cookies = resp.getheader("Set-Cookie")
print("cookie:", cookies[:50] if cookies else "None")
resp.read()
conn.close()

# Now try CSV export
conn = http.client.HTTPConnection("localhost", 8000)
conn.request("GET", "/api/students/export/?format=csv", 
             headers={"Cookie": cookies, "Accept": "*/*"})
resp = conn.getresponse()
print("\ncsv GET:", resp.status)
print("headers:", dict(resp.getheaders()))
print("body:", resp.read().decode()[:300])
conn.close()

# Try raw HTTPResponse
from django.http import HttpResponse
h = HttpResponse("test", content_type="text/csv")
print("\nHttpResponse test:", h.status_code, h.content)
