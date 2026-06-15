# Flujo Completo del Docente

> Documento de especificación funcional — Sistema de Gestión Académica U.E. Panama

---

## FASE 1 — Primer Ingreso al Sistema

### 1.1 Acceso inicial

El docente recibe sus credenciales de parte de la secretaria: email y contraseña inicial. Entra al sistema por primera vez desde su celular o laptop. Lo primero que el sistema le muestra es su dashboard personal con únicamente sus asignaciones del año actual.

Lo que ve en su dashboard:
- Sus materias asignadas con el grado y paralelo correspondiente
- El periodo activo actual con su fecha de inicio y fin
- Un indicador de si el periodo está abierto para registrar notas o no
- El conteo de actividades registradas vs estudiantes en cada asignación
- Estado de completitud de notas por asignación

Si el director aún no activó el periodo, el docente ve sus asignaciones pero no puede registrar notas. El sistema le muestra un mensaje indicando que el periodo está pendiente de habilitación.

### 1.2 Verificar sus asignaciones

El docente revisa que sus asignaciones estén correctas. Ve exactamente qué materia dicta en qué grado y paralelo. Si hay un error (le asignaron una materia que no dicta, o falta una asignación), reporta a la secretaria para que lo corrija. El docente no puede modificar sus propias asignaciones.

### 1.3 Verificar la lista de estudiantes

El docente entra a cada una de sus asignaciones y verifica la lista de estudiantes. El sistema le muestra todos los estudiantes inscritos en ese grado por la secretaria. Si falta un estudiante o hay uno que no corresponde a su curso, reporta a la secretaria.

Esta lista es la que usará para todo el año: registrar asistencia, registrar notas por actividad, ver el resumen de cada estudiante.

---

## FASE 2 — Operación Diaria Durante el Trimestre

Esta es la fase más larga y la que ocurre todos los días hábiles del trimestre.

### 2.1 Registrar asistencia al inicio de la clase

Cada vez que el docente entra a su clase, lo primero que hace en el sistema es llamar asistencia. El flujo es:

Entra al sistema desde su celular o laptop. Selecciona la asignación correspondiente (materia y grado). Selecciona Registrar Asistencia. El sistema le muestra la lista completa de estudiantes del curso con tres opciones por cada uno: Presente, Ausente, Con Licencia.

El sistema verifica automáticamente si algún estudiante tiene una licencia aprobada por la regente para ese día. Si la tiene, aparece pre-marcado como Con Licencia. El docente puede confirmarlo o cambiarlo si hay algún error.

El docente marca a cada estudiante y guarda. El registro queda asociado a su asignación específica (materia, grado, fecha), lo que permite calcular el SER de cada estudiante para esa materia en particular.

Si el docente olvida registrar asistencia al inicio de la clase, puede hacerlo después durante el día. El sistema no bloquea el registro retroactivo dentro del mismo día, pero sí registra la hora en que se guardó, lo cual es visible en el historial.

**Caso especial — docente de aula:** El docente que pasa todo el día con el mismo curso registra asistencia una vez al día. Los docentes de especialidad (educación física, técnica) registran asistencia cada vez que tienen su clase con ese curso, lo que puede ser una o dos veces por semana.

### 2.2 Crear una actividad nueva

Cuando el docente realiza una evaluación, tarea, trabajo práctico o cualquier actividad calificable, la registra en el sistema. El flujo es:

Entra a su asignación correspondiente. Selecciona Crear Actividad. El sistema le pide:
- Nombre de la actividad (ej. "Práctica de multiplicación", "Trabajo grupal unidad 3")
- Dimensión a la que pertenece (SER, SABER, HACER o AUTOEVALUACIÓN)
- Puntaje máximo sobre el que calificará esa actividad (puede ser sobre 10, sobre 20, sobre 100, lo que el docente decida)
- Fecha en que se realizó la actividad

El docente puede crear tantas actividades como quiera dentro de cada dimensión. No hay límite. Si crea 50 actividades de SABER durante el trimestre, el sistema las promediará todas para obtener la nota final de SABER escalada a 45 puntos.

El docente no necesita preocuparse por distribuir puntos entre actividades para llegar exactamente a 45. Solo registra cada actividad sobre el puntaje que él considere apropiado y el sistema hace el cálculo.

### 2.3 Registrar calificaciones de una actividad

Una vez creada la actividad, el docente carga las notas de cada estudiante. El flujo es:

Selecciona la actividad creada. El sistema le muestra la lista de todos los estudiantes del curso con un campo de entrada de nota por cada uno. El docente ingresa el valor obtenido por cada estudiante, que debe ser entre 0 y el puntaje máximo definido para esa actividad.

Si un estudiante no fue evaluado ese día (faltó, tiene licencia, entregará después), el docente puede dejar el campo vacío (null) o marcarlo explícitamente como no evaluado. El sistema no lo cuenta en el promedio si está vacío.

El docente guarda. El sistema registra la hora exacta de cada nota ingresada. Esto es lo que la directora puede ver en el historial para verificar que el docente calificó de forma distribuida durante el trimestre.

### 2.4 Modificar una calificación ya registrada

Si el docente cometió un error al ingresar una nota, puede corregirla mientras el periodo esté abierto. El flujo es:

Entra a la actividad correspondiente. Busca al estudiante. Edita el valor. Guarda. El sistema registra en el audit_log el valor anterior, el valor nuevo, la fecha y hora del cambio, y que fue el docente quien lo hizo.

El docente no puede borrar una nota, solo modificarla. Si quiere anularla, la deja en null o la pone en cero con una observación.

Si el periodo ya fue cerrado por la secretaria o el director, el docente ve las notas en modo solo lectura. El botón de editar no aparece. Si necesita corregir algo en un periodo cerrado, debe reportarlo a la secretaria, quien lo escala al director para que reabra el periodo.

### 2.5 Ver el resumen de notas calculadas en tiempo real

En cualquier momento durante el trimestre, el docente puede ver cómo van las notas de sus estudiantes. El flujo es:

Entra a su asignación. Selecciona Ver Resumen de Notas. El sistema le muestra una tabla con todos los estudiantes y sus notas calculadas automáticamente:

- Nota de SER: calculada desde la asistencia (presentes / total clases evaluables × 5)
- Nota de SABER: promedio de todas las actividades de SABER escalado a 45
- Nota de HACER: promedio de todas las actividades de HACER escalado a 40
- Nota de AUTOEVALUACIÓN: promedio de las actividades de esa dimensión escalado a 5
- Nota total: suma de las cuatro dimensiones sobre 100

El docente ve en tiempo real cómo está cada estudiante sin necesidad de hacer ningún cálculo manual. Si un estudiante tiene pocas actividades registradas todavía, la nota refleja solo lo que hay hasta ese momento.

### 2.6 Registrar observaciones por estudiante

Si el docente necesita dejar una nota sobre un estudiante específico (indicador cualitativo PA, SA, A, EA u observación textual), entra al módulo de Observaciones de su asignación, selecciona el estudiante y el periodo, y escribe la observación. Esto es lo único que no es calculable y que el docente registra manualmente como dato de texto.

---

## FASE 3 — Situaciones Especiales Durante el Trimestre

### 3.1 Un estudiante faltó el día de una evaluación

El docente tiene tres opciones que reflejan distintas políticas pedagógicas:

- **Opción 1 — Dejar la nota vacía:** El sistema no cuenta esa actividad para ese estudiante en el promedio. El promedio de SABER del estudiante se calcula solo sobre las actividades que sí fue evaluado.
- **Opción 2 — Registrar cero:** El docente pone 0 como calificación. Cuenta en el promedio y baja la nota.
- **Opción 3 — Recuperación posterior:** El docente deja vacío inicialmente, el estudiante hace la recuperación, y el docente ingresa la nota en ese momento. Como el periodo sigue abierto, puede hacerlo sin problema.

En ninguno de estos casos el docente necesita hacer nada especial en el sistema más allá de lo ya descrito.

### 3.2 Un estudiante tiene licencia aprobada

El docente ve en la lista de asistencia que el estudiante está marcado como Con Licencia (pre-marcado por el sistema basándose en la licencia aprobada por la regente). Ese día no cuenta como falta para el cálculo del SER. El docente no necesita hacer nada adicional respecto a la licencia, el sistema ya la consideró.

### 3.3 Un estudiante nuevo ingresa al curso a mitad del trimestre

La secretaria lo inscribe y lo asigna al grado. Automáticamente aparece en la lista del docente. El docente lo ve desde el próximo ingreso al sistema. Las actividades pasadas no tienen nota para ese estudiante (aparecen vacías). El docente decide si le permite recuperarlas o no, y registra las notas que correspondan.

### 3.4 El docente tiene múltiples asignaciones

Un docente que enseña educación física a seis grados distintos tiene seis asignaciones. El flujo es el mismo para cada una: entra a la asignación específica, registra asistencia, crea actividades, carga notas. El sistema separa completamente cada asignación. Las notas del 3ro A no se mezclan con las del 4to B.

El docente ve todas sus asignaciones en su dashboard y puede navegar entre ellas. Ve de un vistazo cuáles tienen actividad reciente y cuáles no.

### 3.5 Error al cargar notas masivamente

Si el docente ingresó notas incorrectas para toda la clase (por ejemplo, subió los valores de un examen equivocado), puede editar cada nota individualmente. No hay carga masiva de correcciones en este diseño. Cada modificación queda registrada en el audit_log.

---

## FASE 4 — Cierre del Trimestre

### 4.1 Completar todas las notas antes del cierre

Cuando se acerca el fin del trimestre, el docente verifica que todas sus actividades estén calificadas y que no queden estudiantes sin nota. El sistema le muestra en su resumen si hay campos vacíos que podrían ser un problema. El dashboard del docente incluye un indicador de completitud por asignación.

El docente no sabe exactamente cuándo la secretaria va a cerrar su asignación en el sistema, pero sabe la fecha límite comunicada por la dirección. Debe tener todo cargado antes de esa fecha.

### 4.2 Lo que ocurre cuando la secretaria cierra el periodo del grado

El profesor entra al sistema y ve que sus notas cambiaron a modo solo lectura. El sistema muestra un indicador visible en el detalle del curso: **Periodo cerrado — Solo lectura**. El profesor puede seguir viendo todas sus notas y el resumen de sus estudiantes, pero no puede editar nada.

Opcionalmente, si el profesor completó todas sus notas y desea cerrar su propia asignación, el sistema le ofrece un botón **"Cerrar periodo"** que valida que no haya estudiantes sin notas. Si hay campos vacíos, el sistema muestra una advertencia con los estudiantes pendientes.

### 4.3 Exportar sus notas en Excel

Una vez cerrado el periodo, o incluso antes, el docente puede exportar sus notas en Excel. El flujo es:

Entra a su asignación. Selecciona Exportar Notas. Elige el periodo. Descarga el archivo .xlsx. Este archivo tiene el mismo formato que lo que antes el docente hacía manualmente en su cuaderno pedagógico y luego pasaba a una planilla. Ahora simplemente lo descarga, lo imprime y lo entrega a la dirección como respaldo físico que le exigen.

La directora exige el respaldo físico. El sistema no elimina ese requerimiento, pero sí elimina el trabajo doble de calcular todo manualmente y luego pasarlo a computadora.

### 4.4 Verificar las notas finales antes de que suban al ministerio

Antes de que la secretaria suba las notas al sistema ministerial, el docente puede revisar el boletín de su curso una última vez. Si detecta un error, lo reporta inmediatamente a la secretaria para que el director reabra el periodo y se corrija antes de subir al ministerio. Una vez subido al ministerio, cualquier corrección cuesta 800 Bs.

---

## FASE 5 — Inicio del Siguiente Trimestre

### 5.1 Lo que cambia y lo que no

Cuando el director activa el segundo trimestre, el docente lo ve en su dashboard como nuevo periodo activo. Sus asignaciones son las mismas. La lista de estudiantes es la misma (salvo que la secretaria haya agregado o retirado alguno). Las notas del primer trimestre siguen visibles en solo lectura.

El docente empieza desde cero en cuanto a actividades: el segundo trimestre no tiene ninguna actividad todavía. Todo lo que registró en el primer trimestre sigue ahí pero pertenece a ese periodo.

### 5.2 Flujo idéntico para el segundo y tercer trimestre

El docente repite exactamente el mismo flujo de la Fase 2 para cada trimestre. No hay diferencia en cómo opera el sistema entre trimestres. La única diferencia es que el periodo activo cambia y las notas se acumulan históricamente.

---

## Resumen de Permisos

### Lo que el docente SÍ puede hacer

- Ver sus propias asignaciones y lista de estudiantes
- Registrar asistencia para sus clases
- Crear actividades en cualquier dimensión dentro de un periodo activo
- Registrar y modificar calificaciones de sus propias actividades mientras el periodo esté abierto
- Cerrar su propia asignación cuando todas las notas estén completas
- Ver el resumen de notas calculadas de sus estudiantes en tiempo real
- Ver el estado de cierre de sus asignaciones
- Ver el historial de sus propios cambios de notas
- Registrar observaciones e indicadores por estudiante
- Exportar sus propias notas en Excel

### Lo que el docente NO puede hacer

- Ver notas, actividades o asistencias de otros docentes
- Modificar notas de un periodo cerrado
- Crear o modificar sus propias asignaciones
- Inscribir o dar de baja estudiantes
- Aprobar licencias
- Activar o cerrar periodos (excepto auto-cierre de su propia asignación)
- Ver el historial de cambios de otros docentes
- Gestionar usuarios
- Modificar los puntajes de las dimensiones de evaluación

---

## Flujo Resumido del Día a Día del Docente

El docente llega al colegio, entra al sistema desde su celular o laptop. Abre su asignación del día. Registra asistencia marcando presentes, ausentes y con licencia. Si ese día hubo una evaluación o actividad calificable, la crea en el sistema con su dimensión y puntaje máximo. Cuando termina de revisar los trabajos o exámenes, abre la actividad y carga las notas una por una. Guarda. Sale del sistema.

Eso es todo lo que el docente hace en el sistema en un día normal. No más cuaderno pedagógico manual, no más pasar notas a una planilla al final del trimestre. Todo queda registrado en el momento y el historial de fechas y horas demuestra que el trabajo se hizo de forma continua durante el trimestre.
