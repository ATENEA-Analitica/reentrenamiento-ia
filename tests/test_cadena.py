"""Pruebas sobre vacantes sinteticas: depuracion, clasificacion y alineacion."""
import pandas as pd

from reentrenamiento_ia import clasificar, cursos, potencial, resumen, vacantes


def _crudo():
    base = dict.fromkeys(vacantes.COLUMNAS, "0")
    filas = [
        dict(CODIGO_VACANTE="1", TITULO_VACANTE="Auxiliar Administrativo", CARGO="Auxiliar administrativo",
             DESCRIPCION_VACANTE="Manejo de Excel avanzado, excelente actitud y Word.", CANTIDAD_VACANTES="3",
             NIVEL_ESTUDIOS="Técnico", DEPARTAMENTO="BOGOTÁ, D.C."),
        dict(CODIGO_VACANTE="1", TITULO_VACANTE="Auxiliar Administrativo", CARGO="Auxiliar administrativo",
             DESCRIPCION_VACANTE="Manejo de Excel avanzado, excelente actitud y Word.", CANTIDAD_VACANTES="3",
             NIVEL_ESTUDIOS="Técnico", DEPARTAMENTO="BOGOTÁ, D.C."),
        dict(CODIGO_VACANTE="2", TITULO_VACANTE="Asesor Call Center", CARGO="Asesor",
             DESCRIPCION_VACANTE="Atención con apoyo de inteligencia artificial y back office.", CANTIDAD_VACANTES="10",
             NIVEL_ESTUDIOS="Media", DEPARTAMENTO="CUNDINAMARCA"),
        dict(CODIGO_VACANTE="3", TITULO_VACANTE="Desarrollador Backend", CARGO="Desarrollador",
             DESCRIPCION_VACANTE="Python, SQL, uso de Copilot.", CANTIDAD_VACANTES="1",
             NIVEL_ESTUDIOS="Tecnólogico", DEPARTAMENTO="BOGOTÁ, D.C."),
        dict(CODIGO_VACANTE="4", TITULO_VACANTE="Excelente oportunidad operario", CARGO="Operario",
             DESCRIPCION_VACANTE="Garantía de estabilidad.", CANTIDAD_VACANTES="5",
             NIVEL_ESTUDIOS="Primaria", DEPARTAMENTO="CUNDINAMARCA"),
    ]
    return pd.DataFrame([{**base, **f} for f in filas])


def _clasificadas():
    return clasificar.clasificar(vacantes.depurar(_crudo()))


def test_ventana_ia_arranca_en_la_primera_mencion_y_cuenta_avisos_por_fecha():
    datos = pd.DataFrame({
        "fecha_publicacion": pd.to_datetime(["2026-09-01", "2026-09-04", "2026-09-06", "2026-09-07"]),
        "territorio": ["Bogotá", "Bogotá", "Cundinamarca", "Bogotá"],
        "clave": ["a", "b", "a", "b"],
    })
    contexto = pd.DataFrame({"orden": [3, 3], "nombra_ia": [False, True]}, index=["a", "b"])
    assert potencial._por_semana(datos, contexto) == [
        {"inicio": "2026-09-04", "fin": "2026-09-06", "menciones": 1, "alto": 2,
         "bogota": [1, 0, 0], "cundinamarca": [0, 0, 1]},
        {"inicio": "2026-09-07", "fin": "2026-09-07", "menciones": 1, "alto": 1,
         "bogota": [1], "cundinamarca": [0]},
    ]
    assert potencial._por_semana(datos, contexto.assign(nombra_ia=False)) == []


def test_depurar_deja_una_fila_por_codigo():
    d = vacantes.depurar(_crudo())
    assert len(d) == 4
    assert d["puestos"].sum() == 19
    assert set(d["territorio"]) == {"Bogotá", "Cundinamarca"}
    assert "Tecnológico" in set(d["nivel_estudios"])


def test_herramientas_sin_falsos_positivos():
    d = _clasificadas().set_index("codigo_vacante")
    assert d.loc["1", "h__Excel"] and d.loc["1", "h__Word"]
    assert not d.loc["4", "h__Excel"]                      # "Excelente" no es Excel
    assert not d.loc["2", "h__Office / Microsoft 365"]     # "back office" no es Office
    assert not d.loc["4", "menciona_ia"]                   # "Garantía" no es IA
    assert d.loc["2", "menciona_ia"] and d.loc["3", "menciona_ia"]


def test_tematicas_por_oficio():
    d = _clasificadas().set_index("codigo_vacante")
    assert d.loc["1", "t__3"] and d.loc["2", "t__2"] and d.loc["3", "t__7"]
    assert not d.loc[["4"], [c for c in d.columns if c.startswith("t__")]].any(axis=None)


def test_resumen_y_alineacion():
    d = _clasificadas()
    dem_t, dem_h = resumen.tematicas(d), resumen.herramientas(d)
    assert dem_t.set_index("id").loc[2, "puestos"] == 10
    assert dem_t.set_index("id").loc[1, "ofertas"] == 2
    catalogo = pd.DataFrame(
        {
            "titulo": ["Excel para la oficina", "Historia del arte", "Servicio al cliente con chatbots"],
            "temas": ["hojas de cálculo y productividad", "pintura", "atención al usuario"],
        }
    )
    r = cursos.alinear(catalogo, dem_t, dem_h)
    assert r.iloc[-1]["titulo"] == "Historia del arte"
    assert r.iloc[-1]["puntaje"] == 0
    assert (r["puntaje"].iloc[:2] > 0).all()
