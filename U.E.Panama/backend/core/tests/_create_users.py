import json
from core.models import Estudiantes, Tutores, Roles, Usuarios
from django.contrib.auth.hashers import make_password

data = {}

# No 'estudiante' role exists (roles: 228=director, 229=secretaria, 230=docente, 231=regente, 232=tutor)
# Create a user with tutor role (232) linked to an existing tutor record if possible
tut_role = Roles.objects.get(id=232)

# Create tutor user - Tutores model doesn't have a usuario FK, so standalone user
tutor_email = 'tutor001@uepanama.com'
existing = Usuarios.objects.filter(email=tutor_email).first()
if existing:
    data['tutor'] = {
        'user_id': existing.id,
        'email': existing.email,
        'note': 'already exists'
    }
else:
    user_tut = Usuarios.objects.create(
        nombre='Tutor',
        primer_apellido='Sistema',
        segundo_apellido='',
        email=tutor_email,
        password_hash=make_password('123456'),
        rol=tut_role,
        activo=True,
        ci='99999999',
    )
    data['tutor'] = {
        'user_id': user_tut.id,
        'email': user_tut.email,
    }

# Create a reading-only user with docente role restricted by permissions
# (no 'estudiante' role, so we'll use this for access-control testing only)
lectura_email = 'lectura001@uepanama.com'
existing_lec = Usuarios.objects.filter(email=lectura_email).first()
if existing_lec:
    data['lectura'] = {
        'user_id': existing_lec.id,
        'email': existing_lec.email,
        'note': 'already exists'
    }
else:
    user_lec = Usuarios.objects.create(
        nombre='Lectura',
        primer_apellido='Sistema',
        segundo_apellido='',
        email=lectura_email,
        password_hash=make_password('123456'),
        rol=tut_role,
        activo=True,
        ci='99999998',
    )
    data['lectura'] = {
        'user_id': user_lec.id,
        'email': user_lec.email,
    }

print(json.dumps(data, indent=2, default=str))
