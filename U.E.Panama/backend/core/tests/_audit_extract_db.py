import django, os, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django; django.setup()
from core.models import *

data = {}

data['usuarios'] = []
for u in Usuarios.objects.all().select_related('rol').order_by('id'):
    data['usuarios'].append({
        'id': u.id, 'nombre': u.nombre, 'email': u.email,
        'rol': u.rol.nombre, 'activo': u.activo, 'ci': u.ci
    })

data['roles'] = [{'id': r.id, 'nombre': r.nombre} for r in Roles.objects.all()]

data['estudiantes'] = []
for e in Estudiantes.objects.all().order_by('id')[:10]:
    data['estudiantes'].append({
        'id': e.id, 'nombres': e.nombres, 'ci': e.ci,
        'rude': e.rude, 'estado': e.estado
    })

data['cursos'] = [{'id': c.id, 'nombre': c.nombre, 'nivel': c.nivel, 'gestion': c.gestion} for c in Cursos.objects.all().order_by('id')[:20]]

data['areas'] = [{'id': a.id, 'nombre': a.nombre, 'sigla': a.sigla} for a in Areas.objects.all().order_by('id')[:20]]

data['asignaciones'] = []
for d in DocenteAsignacion.objects.all().select_related('docente__usuario', 'curso', 'area').order_by('id')[:30]:
    data['asignaciones'].append({
        'id': d.id, 'docente_nombre': d.docente.usuario.nombre if d.docente.usuario_id else 'N/A',
        'docente_id': d.docente_id, 'usuario_id': d.docente.usuario_id,
        'curso': d.curso.nombre, 'curso_id': d.curso_id,
        'area': d.area.nombre, 'area_id': d.area_id, 'gestion': d.gestion
    })

data['gestiones'] = [g['gestion'] for g in Cursos.objects.values('gestion').distinct().order_by('-gestion')]

data['periodos'] = [{'id': p.id, 'nombre': p.nombre, 'gestion': p.gestion, 'activo': p.activo, 'enviado': p.enviado} for p in Periodos.objects.all()]

data['inscripciones_count'] = Inscripciones.objects.count()
data['actividades_count'] = Actividades.objects.count()
data['asistencias_count'] = Asistencias.objects.count()
data['licencias_count'] = Licencias.objects.count()

data['docentes'] = []
for d in Docentes.objects.all().select_related('usuario').order_by('id')[:10]:
    data['docentes'].append({
        'id': d.id, 'usuario_id': d.usuario_id, 'usuario_nombre': d.usuario.nombre,
        'ci': d.ci, 'escalafon': d.escalafon, 'es_regente': d.es_regente
    })

data['tutores'] = []
for t in Tutores.objects.all().order_by('id')[:10]:
    data['tutores'].append({
        'id': t.id, 'nombres': t.nombres, 'ci': t.ci, 'email': t.email
    })

# Inscripciones samples
data['inscripciones'] = []
for ins in Inscripciones.objects.all().select_related('estudiante', 'curso').order_by('id')[:10]:
    data['inscripciones'].append({
        'id': ins.id, 'estudiante_id': ins.estudiante_id,
        'estudiante_nombre': ins.estudiante.nombres,
        'curso_id': ins.curso_id, 'curso_nombre': ins.curso.nombre,
        'gestion': ins.gestion, 'estado': ins.estado
    })

# Count total records
data['totals'] = {
    'usuarios': Usuarios.objects.count(),
    'estudiantes': Estudiantes.objects.count(),
    'tutores': Tutores.objects.count(),
    'docentes': Docentes.objects.count(),
    'cursos': Cursos.objects.count(),
    'areas': Areas.objects.count(),
    'asignaciones': DocenteAsignacion.objects.count(),
    'inscripciones': Inscripciones.objects.count(),
    'periodos': Periodos.objects.count(),
    'actividades': Actividades.objects.count(),
    'asistencias': Asistencias.objects.count(),
    'licencias': Licencias.objects.count(),
}

print(json.dumps(data, indent=2, default=str))
