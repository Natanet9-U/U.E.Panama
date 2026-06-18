import django, os, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django; django.setup()
from core.models import Usuarios, Docentes
data = {'usuarios': []}
for u in Usuarios.objects.all().select_related('rol').order_by('id'):
    data['usuarios'].append({
        'id': u.id, 'nombre': u.nombre, 'email': u.email,
        'rol': u.rol.nombre, 'activo': u.activo, 'ci': u.ci
    })
print(json.dumps(data, indent=2, default=str))
