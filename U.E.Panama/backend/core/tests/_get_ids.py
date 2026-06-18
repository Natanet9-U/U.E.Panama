import json
from core.models import DocenteAsignacion, Periodos, Estudiantes, Areas, Usuarios

data = {}

data["asignaciones"] = []
for d in DocenteAsignacion.objects.filter(activo=True).order_by("id")[:20]:
    try:
        doc_nombre = d.docente.usuario.nombre
        doc_uid = d.docente.usuario_id
    except:
        doc_nombre = "N/A"
        doc_uid = None
    data["asignaciones"].append({
        "id": d.id, "docente_nombre": doc_nombre,
        "docente_usuario_id": doc_uid,
        "curso_id": d.curso_id, "area_id": d.area_id,
        "gestion": d.gestion
    })

data["periodos"] = [{"id": p.id, "nombre": p.nombre, "gestion": p.gestion} for p in Periodos.objects.all()[:10]]
data["estudiantes"] = [{"id": e.id, "nombres": e.nombres, "rude": e.rude, "ci": e.ci} for e in Estudiantes.objects.filter(estado="activo").order_by("id")[:10]]
data["areas"] = [{"id": a.id, "nombre": a.nombre} for a in Areas.objects.all().order_by("id")[:10]]

docente_user = Usuarios.objects.filter(rol__nombre="docente").first()
data["docente_usuario_id"] = docente_user.id if docente_user else None

print(json.dumps(data, indent=2, default=str))
