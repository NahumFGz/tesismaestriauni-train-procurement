import re


def _sql_literal(v):
    """Convierte un valor Python a su representación literal SQL para PostgreSQL"""
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    # Escape de comillas simples y caracteres especiales para PostgreSQL
    s = str(v).replace("'", "''").replace("\\", "\\\\")
    return f"'{s}'"


def _escape_like_pattern(pattern):
    """Escapa caracteres especiales en patrones LIKE/ILIKE para PostgreSQL"""
    # Escapa %, _, \ que tienen significado especial en LIKE
    return pattern.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def render_sql_with_params(sql: str, params):
    if not params:
        return sql.strip().rstrip(";") + ";"
    parts = sql.split("%s")
    out = []
    for i, p in enumerate(parts[:-1]):
        out.append(p)
        out.append(_sql_literal(params[i]))
    out.append(parts[-1])
    return "".join(out).strip().rstrip(";") + ";"


def generar_query_baseline(pregunta: str) -> str:
    q = pregunta.strip()
    ql = q.lower()

    # Extraer patrones comunes
    # 1) RUC explícito (múltiples formatos)
    m_ruc = re.search(r"(?:ruc[_\s]*(?:proveedor)?[_\s]*[=:]?\s*)?([0-9]{8,14})", ql)
    ruc_number = m_ruc.group(1) if m_ruc else None

    # 2) Proveedor entre comillas o después de palabras clave
    m_name = re.search(r"[\"'" "''](.*?)[\"'" "'']", q)
    if not m_name:
        # Buscar después de palabras clave como "proveedor", "empresa", "compañía"
        m_name = re.search(
            r"(?:proveedor|empresa|compañ[ií]a|contratista)\s+([A-Z][A-Za-z\s&\.,-]+?)(?:\s+(?:en|del|de|durante|para)|$)",
            q,
        )
    quoted = m_name.group(1).strip() if m_name else None

    # 3) Años (múltiples formatos)
    years = re.findall(r"(20[0-4][0-9])", ql)
    year = years[0] if years else None

    # 4) Rangos de años
    year_range = re.search(r"(?:entre|desde)\s+(20[0-4][0-9])\s+(?:y|hasta|a)\s+(20[0-4][0-9])", ql)
    year_start = year_range.group(1) if year_range else None
    year_end = year_range.group(2) if year_range else None

    # 5) Monedas
    monedas = re.findall(r"(soles?|nuevos soles|pen|d[oó]lares?|usd|euros?|eur)", ql)
    moneda = monedas[0] if monedas else None

    # 6) Entidades contratantes
    m_entity = re.search(
        r"(?:entidad|instituci[oó]n|ministerio|gobierno)\s+([A-Z][A-Za-z\s&\.,-]+?)(?:\s+(?:en|del|de|durante|para)|$)",
        q,
    )
    entity = m_entity.group(1).strip() if m_entity else None

    # ========== CONSULTAS POR RUC ==========
    if ruc_number:
        # Información básica del proveedor por RUC
        if any(word in ql for word in ["nombre", "razón social", "razon social"]):
            sql = (
                "SELECT nombre_proveedor FROM transparencia_sunat WHERE ruc_proveedor = %s LIMIT 1"
            )
            return render_sql_with_params(sql, (ruc_number,))

        if any(word in ql for word in ["monto girado", "monto_girado", "total girado"]):
            sql = "SELECT monto_girado FROM transparencia_sunat WHERE ruc_proveedor = %s LIMIT 1"
            return render_sql_with_params(sql, (ruc_number,))

        if any(word in ql for word in ["tipo empresa", "tipo_empresa", "clasificación"]):
            sql = "SELECT tipo_empresa_persona_juridica_natural FROM transparencia_sunat WHERE ruc_proveedor = %s LIMIT 1"
            return render_sql_with_params(sql, (ruc_number,))

        if any(word in ql for word in ["tipo contribuyente", "tipo_contribuyente", "categoría"]):
            sql = "SELECT tipo_contribuyente FROM transparencia_sunat WHERE ruc_proveedor = %s LIMIT 1"
            return render_sql_with_params(sql, (ruc_number,))

        if any(
            word in ql
            for word in [
                "fecha inicio",
                "fecha_inicio",
                "fecha de inicio de actividades",
                "inicio actividades",
                "fecha_de_inicio_de_actividades",
            ]
        ):
            sql = "SELECT fecha_de_inicio_de_actividades FROM transparencia_sunat WHERE ruc_proveedor = %s LIMIT 1"
            return render_sql_with_params(sql, (ruc_number,))

        # Contratos por RUC
        if any(word in ql for word in ["contratos", "adjudicaciones", "licitaciones"]):
            if year:
                sql = """SELECT entidad_contratante, objeto_contrato, monto, moneda, fecha_inicio
                         FROM contratos_orden_servicio
                         WHERE ruc_proveedor = %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         ORDER BY fecha_inicio DESC
                         LIMIT 20"""
                return render_sql_with_params(sql, (ruc_number, year))
            else:
                sql = """SELECT entidad_contratante, objeto_contrato, monto, moneda, fecha_inicio
                         FROM contratos_orden_servicio
                         WHERE ruc_proveedor = %s
                         ORDER BY fecha_inicio DESC
                         LIMIT 20"""
                return render_sql_with_params(sql, (ruc_number,))

    # ========== CONSULTAS DE TRANSPARENCIA SUNAT ==========
    if quoted:
        # Información básica del proveedor
        if any(word in ql for word in ["monto girado", "monto_girado", "total girado"]):
            sql = "SELECT monto_girado FROM transparencia_sunat WHERE nombre_proveedor ILIKE %s LIMIT 1"
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        if any(
            word in ql
            for word in ["tipo contribuyente", "tipo_contribuyente", "categoría contribuyente"]
        ):
            sql = "SELECT tipo_contribuyente FROM transparencia_sunat WHERE nombre_proveedor ILIKE %s LIMIT 1"
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        if any(word in ql for word in ["tipo empresa", "tipo_empresa", "clasificación empresa"]):
            sql = "SELECT tipo_empresa_persona_juridica_natural FROM transparencia_sunat WHERE nombre_proveedor ILIKE %s LIMIT 1"
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        if any(word in ql for word in ["ruc", "ruc_proveedor", "número ruc"]):
            sql = "SELECT ruc_proveedor FROM transparencia_sunat WHERE nombre_proveedor ILIKE %s LIMIT 1"
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        if any(
            word in ql
            for word in [
                "fecha inicio",
                "fecha_inicio",
                "fecha de inicio de actividades",
                "inicio actividades",
                "fecha_inicio_actividades",
                "fecha_de_inicio_de_actividades",
            ]
        ):
            sql = "SELECT fecha_de_inicio_de_actividades FROM transparencia_sunat WHERE nombre_proveedor ILIKE %s LIMIT 1"
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

    # ========== CONSULTAS DE CONTRATOS ==========
    if quoted:
        # Montos y adjudicaciones
        if any(
            word in ql
            for word in [
                "cuánto adjudicó",
                "cuanto adjudico",
                "monto adjudicado",
                "total adjudicado",
            ]
        ):
            if year_start and year_end:
                sql = """SELECT COALESCE(SUM(monto),0) AS monto_total
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) BETWEEN CAST(%s AS INTEGER) AND CAST(%s AS INTEGER)"""
                return render_sql_with_params(
                    sql, (f"%{_escape_like_pattern(quoted)}%", year_start, year_end)
                )
            elif year:
                sql = """SELECT COALESCE(SUM(monto),0) AS monto_total
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))
            else:
                sql = """SELECT COALESCE(SUM(monto),0) AS monto_total
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        # Listas de contratos
        if any(word in ql for word in ["lista", "listado", "contratos", "adjudicaciones"]):
            limit_match = re.search(r"(\d+)", ql)
            limit = int(limit_match.group(1)) if limit_match else 10
            limit = min(limit, 100)  # Máximo 100 registros

            if year:
                sql = """SELECT entidad_contratante, objeto_contrato, monto, moneda, fecha_inicio, fecha_fin
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         ORDER BY fecha_inicio DESC
                         LIMIT %s"""
                return render_sql_with_params(
                    sql, (f"%{_escape_like_pattern(quoted)}%", year, limit)
                )
            else:
                sql = """SELECT entidad_contratante, objeto_contrato, monto, moneda, fecha_inicio, fecha_fin
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                         ORDER BY fecha_inicio DESC
                         LIMIT %s"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", limit))

        # Estadísticas de monedas
        if any(word in ql for word in ["moneda más frecuente", "moneda frecuente", "moneda común"]):
            if year:
                sql = """SELECT moneda, COUNT(*) as frecuencia
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                           AND moneda IS NOT NULL
                         GROUP BY moneda
                         ORDER BY frecuencia DESC
                         LIMIT 1"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))
            else:
                sql = """SELECT moneda, COUNT(*) as frecuencia
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND moneda IS NOT NULL
                         GROUP BY moneda
                         ORDER BY frecuencia DESC
                         LIMIT 1"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        # Entidades contratantes
        if any(
            word in ql
            for word in ["entidades", "entidad contratante", "instituciones", "organismos"]
        ):
            if year:
                sql = """SELECT entidad_contratante, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY entidad_contratante
                         ORDER BY num_contratos DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))
            else:
                sql = """SELECT entidad_contratante, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                         GROUP BY entidad_contratante
                         ORDER BY num_contratos DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        # Tipos de contrato
        if any(word in ql for word in ["tipo contrato", "tipos de contrato", "tipo_contrato"]):
            if year:
                sql = """SELECT tipo_contrato, COUNT(*) as cantidad
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                           AND tipo_contrato IS NOT NULL
                         GROUP BY tipo_contrato
                         ORDER BY cantidad DESC"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))
            else:
                sql = """SELECT tipo_contrato, COUNT(*) as cantidad
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND tipo_contrato IS NOT NULL
                         GROUP BY tipo_contrato
                         ORDER BY cantidad DESC"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

    # ========== CONSULTAS POR ENTIDAD CONTRATANTE ==========
    if entity:
        if any(word in ql for word in ["proveedores", "contratistas", "empresas"]):
            if year:
                sql = """SELECT nombre_proveedor, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE entidad_contratante ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY nombre_proveedor
                         ORDER BY monto_total DESC
                         LIMIT 20"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(entity)}%", year))
            else:
                sql = """SELECT nombre_proveedor, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE entidad_contratante ILIKE %s
                         GROUP BY nombre_proveedor
                         ORDER BY monto_total DESC
                         LIMIT 20"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(entity)}%",))

    # ========== CONSULTAS ESTADÍSTICAS GENERALES ==========
    if any(word in ql for word in ["top", "ranking", "mayores"]):
        if any(word in ql for word in ["proveedores", "contratistas"]):
            if year:
                sql = """SELECT nombre_proveedor, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY nombre_proveedor
                         ORDER BY monto_total DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, (year,))
            else:
                sql = """SELECT nombre_proveedor, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         GROUP BY nombre_proveedor
                         ORDER BY monto_total DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, ())

        if any(word in ql for word in ["entidades", "instituciones"]):
            if year:
                sql = """SELECT entidad_contratante, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY entidad_contratante
                         ORDER BY monto_total DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, (year,))
            else:
                sql = """SELECT entidad_contratante, COUNT(*) as num_contratos, SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         GROUP BY entidad_contratante
                         ORDER BY monto_total DESC
                         LIMIT 10"""
                return render_sql_with_params(sql, ())

    # ========== CONSULTAS POR MONEDA ==========
    if moneda:
        moneda_map = {
            "soles": "PEN",
            "nuevos soles": "PEN",
            "pen": "PEN",
            "dólares": "USD",
            "dolares": "USD",
            "usd": "USD",
            "euros": "EUR",
            "eur": "EUR",
        }
        moneda_code = moneda_map.get(moneda.lower(), moneda.upper())

        if quoted and year:
            sql = """SELECT entidad_contratante, objeto_contrato, monto, fecha_inicio
                     FROM contratos_orden_servicio
                     WHERE nombre_proveedor ILIKE %s
                       AND moneda = %s
                       AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     ORDER BY fecha_inicio DESC
                     LIMIT 20"""
            return render_sql_with_params(
                sql, (f"%{_escape_like_pattern(quoted)}%", moneda_code, year)
            )

    # ========== CONSULTAS CON JOINS ==========
    if quoted:
        # Información completa del proveedor (SUNAT + contratos)
        if any(
            word in ql
            for word in ["información completa", "perfil completo", "datos completos", "resumen"]
        ):
            if year:
                sql = """SELECT 
                            s.ruc_proveedor,
                            s.nombre_proveedor,
                            s.tipo_empresa_persona_juridica_natural,
                            s.tipo_contribuyente,
                            s.monto_girado,
                            s.fecha_de_inicio_de_actividades,
                            COUNT(c.ruc_proveedor) as total_contratos,
                            COALESCE(SUM(c.monto), 0) as monto_total_contratos,
                            COUNT(DISTINCT c.entidad_contratante) as entidades_distintas
                         FROM transparencia_sunat s
                         LEFT JOIN contratos_orden_servicio c ON s.ruc_proveedor = c.ruc_proveedor
                            AND EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                         WHERE s.nombre_proveedor ILIKE %s
                         GROUP BY s.ruc_proveedor, s.nombre_proveedor, s.tipo_empresa_persona_juridica_natural, 
                                  s.tipo_contribuyente, s.monto_girado, s.fecha_de_inicio_de_actividades
                         LIMIT 5"""
                return render_sql_with_params(sql, (year, f"%{_escape_like_pattern(quoted)}%"))
            else:
                sql = """SELECT 
                            s.ruc_proveedor,
                            s.nombre_proveedor,
                            s.tipo_empresa_persona_juridica_natural,
                            s.tipo_contribuyente,
                            s.monto_girado,
                            s.fecha_de_inicio_de_actividades,
                            COUNT(c.ruc_proveedor) as total_contratos,
                            COALESCE(SUM(c.monto), 0) as monto_total_contratos,
                            COUNT(DISTINCT c.entidad_contratante) as entidades_distintas
                         FROM transparencia_sunat s
                         LEFT JOIN contratos_orden_servicio c ON s.ruc_proveedor = c.ruc_proveedor
                         WHERE s.nombre_proveedor ILIKE %s
                         GROUP BY s.ruc_proveedor, s.nombre_proveedor, s.tipo_empresa_persona_juridica_natural, 
                                  s.tipo_contribuyente, s.monto_girado, s.fecha_de_inicio_de_actividades
                         LIMIT 5"""
                return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%",))

        # Proveedores con más contratos que el promedio
        if any(
            word in ql
            for word in ["más activos", "más contratos", "sobre promedio", "encima promedio"]
        ):
            if year:
                sql = """SELECT 
                            s.nombre_proveedor,
                            s.tipo_empresa_persona_juridica_natural,
                            COUNT(c.ruc_proveedor) as num_contratos,
                            SUM(c.monto) as monto_total
                         FROM transparencia_sunat s
                         INNER JOIN contratos_orden_servicio c ON s.ruc_proveedor = c.ruc_proveedor
                         WHERE EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY s.ruc_proveedor, s.nombre_proveedor, s.tipo_empresa_persona_juridica_natural
                         HAVING COUNT(c.ruc_proveedor) > (
                             SELECT AVG(conteo)::INTEGER
                             FROM (
                                 SELECT COUNT(*) as conteo
                                 FROM contratos_orden_servicio
                                 WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                                 GROUP BY ruc_proveedor
                             ) subq
                         )
                         ORDER BY num_contratos DESC
                         LIMIT 20"""
                return render_sql_with_params(sql, (year, year))

        # Comparación de rendimiento entre tipos de empresa
        if any(
            word in ql
            for word in ["comparar tipos", "comparación empresas", "tipos empresa rendimiento"]
        ):
            if year:
                sql = """SELECT 
                            s.tipo_empresa_persona_juridica_natural,
                            COUNT(DISTINCT s.ruc_proveedor) as num_proveedores,
                            COUNT(c.ruc_proveedor) as total_contratos,
                            AVG(c.monto) as monto_promedio,
                            SUM(c.monto) as monto_total,
                            MAX(c.monto) as monto_maximo
                         FROM transparencia_sunat s
                         INNER JOIN contratos_orden_servicio c ON s.ruc_proveedor = c.ruc_proveedor
                         WHERE EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                           AND s.tipo_empresa_persona_juridica_natural IS NOT NULL
                         GROUP BY s.tipo_empresa_persona_juridica_natural
                         ORDER BY monto_total DESC"""
                return render_sql_with_params(sql, (year,))

    # ========== SUBQUERIES AVANZADAS ==========

    # Top proveedores por diversificación (más entidades diferentes)
    if any(word in ql for word in ["más diversificados", "diversificación", "múltiples entidades"]):
        if year:
            sql = """SELECT 
                        nombre_proveedor,
                        COUNT(DISTINCT entidad_contratante) as entidades_diferentes,
                        COUNT(*) as total_contratos,
                        SUM(monto) as monto_total
                     FROM contratos_orden_servicio
                     WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY ruc_proveedor, nombre_proveedor
                     HAVING COUNT(DISTINCT entidad_contratante) > 1
                     ORDER BY entidades_diferentes DESC, monto_total DESC
                     LIMIT 15"""
            return render_sql_with_params(sql, (year,))
        else:
            sql = """SELECT 
                        nombre_proveedor,
                        COUNT(DISTINCT entidad_contratante) as entidades_diferentes,
                        COUNT(*) as total_contratos,
                        SUM(monto) as monto_total
                     FROM contratos_orden_servicio
                     GROUP BY ruc_proveedor, nombre_proveedor
                     HAVING COUNT(DISTINCT entidad_contratante) > 1
                     ORDER BY entidades_diferentes DESC, monto_total DESC
                     LIMIT 15"""
            return render_sql_with_params(sql, ())

    # Proveedores que solo trabajan con una entidad específica
    if entity and any(word in ql for word in ["exclusivos", "solo trabaja", "únicamente"]):
        if year:
            sql = """SELECT 
                        c.nombre_proveedor,
                        COUNT(*) as num_contratos,
                        SUM(c.monto) as monto_total
                     FROM contratos_orden_servicio c
                     WHERE c.ruc_proveedor IN (
                         SELECT ruc_proveedor
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY ruc_proveedor
                         HAVING COUNT(DISTINCT entidad_contratante) = 1
                           AND MAX(entidad_contratante) ILIKE %s
                     )
                     AND EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY c.ruc_proveedor, c.nombre_proveedor
                     ORDER BY monto_total DESC
                     LIMIT 10"""
            return render_sql_with_params(sql, (year, f"%{_escape_like_pattern(entity)}%", year))

    # Análisis temporal: proveedores con crecimiento
    if (
        any(word in ql for word in ["crecimiento", "evolución", "tendencia", "progreso"])
        and year_start
        and year_end
    ):
        sql = """WITH yearly_stats AS (
                     SELECT 
                         ruc_proveedor,
                         nombre_proveedor,
                         EXTRACT(YEAR FROM fecha_inicio) as año,
                         COUNT(*) as contratos_año,
                         SUM(monto) as monto_año
                     FROM contratos_orden_servicio
                     WHERE EXTRACT(YEAR FROM fecha_inicio) BETWEEN CAST(%s AS INTEGER) AND CAST(%s AS INTEGER)
                     GROUP BY ruc_proveedor, nombre_proveedor, EXTRACT(YEAR FROM fecha_inicio)
                 ),
                 growth_analysis AS (
                     SELECT 
                         ruc_proveedor,
                         nombre_proveedor,
                         COUNT(DISTINCT año) as años_activos,
                         AVG(contratos_año) as promedio_contratos,
                         AVG(monto_año) as promedio_monto,
                         MAX(monto_año) - MIN(monto_año) as diferencia_monto
                     FROM yearly_stats
                     GROUP BY ruc_proveedor, nombre_proveedor
                     HAVING COUNT(DISTINCT año) >= 2
                 )
                 SELECT 
                     nombre_proveedor,
                     años_activos,
                     ROUND(promedio_contratos, 2) as promedio_contratos,
                     ROUND(promedio_monto, 2) as promedio_monto,
                     ROUND(diferencia_monto, 2) as crecimiento_monto
                 FROM growth_analysis
                 ORDER BY diferencia_monto DESC
                 LIMIT 15"""
        return render_sql_with_params(sql, (year_start, year_end))

    # Entidades con mayor concentración de proveedores
    if any(word in ql for word in ["concentración", "monopolio", "pocos proveedores"]):
        if year:
            sql = """WITH entity_stats AS (
                         SELECT 
                             entidad_contratante,
                             COUNT(DISTINCT ruc_proveedor) as num_proveedores,
                             COUNT(*) as total_contratos,
                             SUM(monto) as monto_total
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY entidad_contratante
                     ),
                     top_providers AS (
                         SELECT 
                             entidad_contratante,
                             ruc_proveedor,
                             nombre_proveedor,
                             SUM(monto) as monto_proveedor,
                             ROW_NUMBER() OVER (PARTITION BY entidad_contratante ORDER BY SUM(monto) DESC) as rank
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                         GROUP BY entidad_contratante, ruc_proveedor, nombre_proveedor
                     )
                     SELECT 
                         e.entidad_contratante,
                         e.num_proveedores,
                         e.total_contratos,
                         e.monto_total,
                         t.nombre_proveedor as principal_proveedor,
                         ROUND((t.monto_proveedor / e.monto_total * 100), 2) as porcentaje_concentracion
                     FROM entity_stats e
                     JOIN top_providers t ON e.entidad_contratante = t.entidad_contratante AND t.rank = 1
                     WHERE e.num_proveedores >= 3
                     ORDER BY porcentaje_concentracion DESC
                     LIMIT 15"""
            return render_sql_with_params(sql, (year, year))

    # Proveedores nuevos vs establecidos
    if any(word in ql for word in ["nuevos proveedores", "proveedores nuevos", "recién llegados"]):
        if year:
            sql = """WITH first_contracts AS (
                         SELECT 
                             ruc_proveedor,
                             nombre_proveedor,
                             MIN(fecha_inicio) as primer_contrato
                         FROM contratos_orden_servicio
                         GROUP BY ruc_proveedor, nombre_proveedor
                     )
                     SELECT 
                         c.nombre_proveedor,
                         fc.primer_contrato,
                         COUNT(*) as contratos_año,
                         SUM(c.monto) as monto_total,
                         CASE 
                             WHEN EXTRACT(YEAR FROM fc.primer_contrato) = CAST(%s AS INTEGER) THEN 'Nuevo'
                             ELSE 'Establecido'
                         END as categoria
                     FROM contratos_orden_servicio c
                     JOIN first_contracts fc ON c.ruc_proveedor = fc.ruc_proveedor
                     WHERE EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY c.ruc_proveedor, c.nombre_proveedor, fc.primer_contrato
                     ORDER BY 
                         CASE WHEN EXTRACT(YEAR FROM fc.primer_contrato) = CAST(%s AS INTEGER) THEN 0 ELSE 1 END,
                         monto_total DESC
                     LIMIT 20"""
            return render_sql_with_params(sql, (year, year, year))

    # Análisis de estacionalidad por trimestre
    if any(word in ql for word in ["trimestre", "estacional", "por trimestre", "trimestral"]):
        if quoted and year:
            sql = """SELECT 
                         CASE 
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (1,2,3) THEN 'Q1'
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (4,5,6) THEN 'Q2'
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (7,8,9) THEN 'Q3'
                             ELSE 'Q4'
                         END as trimestre,
                         COUNT(*) as num_contratos,
                         SUM(monto) as monto_total,
                         AVG(monto) as monto_promedio
                     FROM contratos_orden_servicio
                     WHERE nombre_proveedor ILIKE %s
                       AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY 
                         CASE 
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (1,2,3) THEN 'Q1'
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (4,5,6) THEN 'Q2'
                             WHEN EXTRACT(MONTH FROM fecha_inicio) IN (7,8,9) THEN 'Q3'
                             ELSE 'Q4'
                         END
                     ORDER BY trimestre"""
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))

    # ========== CONSULTAS CON WINDOW FUNCTIONS ==========

    # Ranking de proveedores con percentiles
    if any(word in ql for word in ["percentil", "ranking detallado", "posición relativa"]):
        if year:
            sql = """SELECT 
                        nombre_proveedor,
                        SUM(monto) as monto_total,
                        COUNT(*) as num_contratos,
                        RANK() OVER (ORDER BY SUM(monto) DESC) as ranking,
                        PERCENT_RANK() OVER (ORDER BY SUM(monto) DESC) as percentil,
                        NTILE(10) OVER (ORDER BY SUM(monto) DESC) as decil
                     FROM contratos_orden_servicio
                     WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY ruc_proveedor, nombre_proveedor
                     ORDER BY monto_total DESC
                     LIMIT 50"""
            return render_sql_with_params(sql, (year,))

    # Análisis de contratos consecutivos
    if any(word in ql for word in ["consecutivos", "seguidos", "continuidad"]) and quoted:
        if year:
            sql = """WITH contract_sequence AS (
                         SELECT 
                             nombre_proveedor,
                             entidad_contratante,
                             fecha_inicio,
                             monto,
                             LAG(fecha_inicio) OVER (PARTITION BY ruc_proveedor, entidad_contratante ORDER BY fecha_inicio) as fecha_anterior,
                             LEAD(fecha_inicio) OVER (PARTITION BY ruc_proveedor, entidad_contratante ORDER BY fecha_inicio) as fecha_siguiente
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     )
                     SELECT 
                         nombre_proveedor,
                         entidad_contratante,
                         fecha_inicio,
                         monto,
                         CASE 
                             WHEN fecha_anterior IS NOT NULL AND fecha_inicio - fecha_anterior <= INTERVAL '90 days' THEN 'Consecutivo'
                             ELSE 'Aislado'
                         END as tipo_contrato
                     FROM contract_sequence
                     ORDER BY fecha_inicio DESC
                     LIMIT 30"""
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))

    # Análisis de duración promedio de contratos
    if any(word in ql for word in ["duración", "tiempo contrato", "duración promedio"]):
        if quoted and year:
            sql = """SELECT 
                        nombre_proveedor,
                        entidad_contratante,
                        COUNT(*) as num_contratos,
                        AVG(fecha_fin - fecha_inicio) as duracion_promedio,
                        MIN(fecha_fin - fecha_inicio) as duracion_minima,
                        MAX(fecha_fin - fecha_inicio) as duracion_maxima,
                        SUM(monto) as monto_total
                     FROM contratos_orden_servicio
                     WHERE nombre_proveedor ILIKE %s
                       AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                       AND fecha_fin IS NOT NULL
                       AND fecha_fin > fecha_inicio
                     GROUP BY ruc_proveedor, nombre_proveedor, entidad_contratante
                     ORDER BY duracion_promedio DESC
                     LIMIT 20"""
            return render_sql_with_params(sql, (f"%{_escape_like_pattern(quoted)}%", year))

    # ========== ANÁLISIS DE CORRELACIONES ==========

    # Proveedores que trabajan juntos (mismas entidades, mismos períodos)
    if any(word in ql for word in ["trabajan juntos", "colaboran", "mismas entidades"]) and quoted:
        if year:
            sql = """WITH provider_entities AS (
                         SELECT DISTINCT 
                             ruc_proveedor,
                             nombre_proveedor,
                             entidad_contratante
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     ),
                     target_entities AS (
                         SELECT DISTINCT entidad_contratante
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     )
                     SELECT 
                         pe.nombre_proveedor,
                         COUNT(DISTINCT pe.entidad_contratante) as entidades_comunes,
                         STRING_AGG(DISTINCT pe.entidad_contratante, ', ' ORDER BY pe.entidad_contratante) as entidades
                     FROM provider_entities pe
                     INNER JOIN target_entities te ON pe.entidad_contratante = te.entidad_contratante
                     WHERE pe.nombre_proveedor NOT ILIKE %s
                     GROUP BY pe.ruc_proveedor, pe.nombre_proveedor
                     HAVING COUNT(DISTINCT pe.entidad_contratante) >= 2
                     ORDER BY entidades_comunes DESC
                     LIMIT 15"""
            return render_sql_with_params(
                sql,
                (
                    year,
                    f"%{_escape_like_pattern(quoted)}%",
                    year,
                    f"%{_escape_like_pattern(quoted)}%",
                ),
            )

    # Análisis de competencia directa
    if any(word in ql for word in ["competencia", "competidores", "rivales"]) and quoted:
        if year:
            sql = """WITH target_contracts AS (
                         SELECT DISTINCT 
                             entidad_contratante,
                             objeto_contrato,
                             tipo_contrato
                         FROM contratos_orden_servicio
                         WHERE nombre_proveedor ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                     )
                     SELECT 
                         c.nombre_proveedor,
                         COUNT(*) as contratos_similares,
                         SUM(c.monto) as monto_total,
                         COUNT(DISTINCT c.entidad_contratante) as entidades_comunes,
                         STRING_AGG(DISTINCT c.tipo_contrato, ', ') as tipos_contrato
                     FROM contratos_orden_servicio c
                     INNER JOIN target_contracts tc ON (
                         c.entidad_contratante = tc.entidad_contratante 
                         OR c.objeto_contrato ILIKE CONCAT('%%', SPLIT_PART(tc.objeto_contrato, ' ', 1), '%%')
                         OR c.tipo_contrato = tc.tipo_contrato
                     )
                     WHERE c.nombre_proveedor NOT ILIKE %s
                       AND EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                     GROUP BY c.ruc_proveedor, c.nombre_proveedor
                     ORDER BY contratos_similares DESC, monto_total DESC
                     LIMIT 15"""
            return render_sql_with_params(
                sql,
                (
                    f"%{_escape_like_pattern(quoted)}%",
                    year,
                    f"%{_escape_like_pattern(quoted)}%",
                    year,
                ),
            )

    # ========== ANÁLISIS DE ANOMALÍAS ==========

    # Contratos con montos atípicos
    if any(word in ql for word in ["atípicos", "anomalías", "fuera de lo normal", "inusuales"]):
        if year:
            sql = """WITH contract_stats AS (
                         SELECT 
                             AVG(monto) as monto_promedio,
                             STDDEV(monto) as desviacion_estandar
                         FROM contratos_orden_servicio
                         WHERE EXTRACT(YEAR FROM fecha_inicio) = CAST(%s AS INTEGER)
                           AND monto > 0
                     )
                     SELECT 
                         c.nombre_proveedor,
                         c.entidad_contratante,
                         c.objeto_contrato,
                         c.monto,
                         c.fecha_inicio,
                         ROUND((c.monto - cs.monto_promedio) / cs.desviacion_estandar, 2) as z_score,
                         CASE 
                             WHEN ABS((c.monto - cs.monto_promedio) / cs.desviacion_estandar) > 3 THEN 'Muy Atípico'
                             WHEN ABS((c.monto - cs.monto_promedio) / cs.desviacion_estandar) > 2 THEN 'Atípico'
                             ELSE 'Normal'
                         END as categoria
                     FROM contratos_orden_servicio c
                     CROSS JOIN contract_stats cs
                     WHERE EXTRACT(YEAR FROM c.fecha_inicio) = CAST(%s AS INTEGER)
                       AND c.monto > 0
                       AND ABS((c.monto - cs.monto_promedio) / cs.desviacion_estandar) > 2
                     ORDER BY ABS((c.monto - cs.monto_promedio) / cs.desviacion_estandar) DESC
                     LIMIT 20"""
            return render_sql_with_params(sql, (year, year))

    # ========== ANÁLISIS PREDICTIVO BÁSICO ==========

    # Tendencia de crecimiento por entidad
    if any(word in ql for word in ["tendencia crecimiento", "proyección", "tendencia"]) and entity:
        if year_start and year_end:
            sql = """WITH yearly_growth AS (
                         SELECT 
                             EXTRACT(YEAR FROM fecha_inicio) as año,
                             COUNT(*) as num_contratos,
                             SUM(monto) as monto_total,
                             AVG(monto) as monto_promedio
                         FROM contratos_orden_servicio
                         WHERE entidad_contratante ILIKE %s
                           AND EXTRACT(YEAR FROM fecha_inicio) BETWEEN CAST(%s AS INTEGER) AND CAST(%s AS INTEGER)
                         GROUP BY EXTRACT(YEAR FROM fecha_inicio)
                         ORDER BY año
                     ),
                     growth_calc AS (
                         SELECT 
                             año,
                             num_contratos,
                             monto_total,
                             monto_promedio,
                             LAG(monto_total) OVER (ORDER BY año) as monto_anterior,
                             CASE 
                                 WHEN LAG(monto_total) OVER (ORDER BY año) > 0 
                                 THEN ROUND(((monto_total - LAG(monto_total) OVER (ORDER BY año)) / LAG(monto_total) OVER (ORDER BY año) * 100), 2)
                                 ELSE NULL
                             END as crecimiento_porcentual
                         FROM yearly_growth
                     )
                     SELECT 
                         año,
                         num_contratos,
                         ROUND(monto_total, 2) as monto_total,
                         ROUND(monto_promedio, 2) as monto_promedio,
                         crecimiento_porcentual
                     FROM growth_calc
                     ORDER BY año"""
            return render_sql_with_params(
                sql, (f"%{_escape_like_pattern(entity)}%", year_start, year_end)
            )

    # ========== FALLBACK GENERAL ==========
    if quoted:
        like = f"%{_escape_like_pattern(quoted)}%"
        sql = """SELECT entidad_contratante, nombre_proveedor, objeto_contrato, descripcion, 
                        moneda, monto, fecha_inicio
                 FROM contratos_orden_servicio
                 WHERE entidad_contratante ILIKE %s
                    OR nombre_proveedor ILIKE %s
                    OR objeto_contrato ILIKE %s
                    OR descripcion ILIKE %s
                 ORDER BY fecha_inicio DESC NULLS LAST
                 LIMIT 50"""
        return render_sql_with_params(sql, (like, like, like, like))

    return "-- No baseline rule matched --"


def generar_query_baseline_cleaned(pregunta: str) -> str:
    query = generar_query_baseline(pregunta)
    query = re.sub(r"[\n\t]", "", query)  # Elimina saltos de línea y tabulaciones
    query = re.sub(r"\s{2,}", " ", query)  # Reemplaza múltiples espacios por uno solo
    query = query.strip()
    return query
