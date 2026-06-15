DROP VIEW IF EXISTS v_notas_por_dimension;
DROP VIEW IF EXISTS v_notas_totales;

CREATE OR REPLACE VIEW v_notas_por_dimension AS
SELECT
    an.estudiante_id,
    a.docente_asignacion_id,
    a.periodo_id,
    a.dimension_id,
    COUNT(an.id) AS total_actividades,
    AVG(an.valor / a.puntaje_maximo * 100) AS promedio_porcentual,
    dcp.puntaje_maximo AS puntaje_dimension,
    ROUND(
        AVG(an.valor / a.puntaje_maximo * 100) * dcp.puntaje_maximo / 100,
        2
    ) AS nota_dimension
FROM actividad_notas an
JOIN actividades a ON a.id = an.actividad_id
JOIN dimension_config_periodo dcp
    ON dcp.periodo_id = a.periodo_id
    AND dcp.dimension_id = a.dimension_id
WHERE an.valor IS NOT NULL
GROUP BY
    an.estudiante_id,
    a.docente_asignacion_id,
    a.periodo_id,
    a.dimension_id,
    dcp.puntaje_maximo;

CREATE OR REPLACE VIEW v_notas_totales AS
SELECT
    estudiante_id,
    docente_asignacion_id,
    periodo_id,
    SUM(nota_dimension) AS nota_total,
    COUNT(dimension_id) AS dimensiones_evaluadas
FROM v_notas_por_dimension
GROUP BY estudiante_id, docente_asignacion_id, periodo_id;
