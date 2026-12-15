from reentrenamiento_ia import pertinencia as p


def test_puntaje_del_ejemplo():
    pesos = {"a": 30, "b": 20, "x": 20, "y": 20}
    pares = [{"h": 1, "c": "a", "grado": 1}, {"h": 2, "c": "b", "grado": 0.5}]
    assert p.puntaje([1, 2, 3, 4], pares, pesos) == {"match": 37.5, "cobertura": 44.4, "pertinencia": 40.7}


def test_puntaje_sin_parejas_o_fuera_del_tema_es_cero():
    cero = {"match": 0.0, "cobertura": 0.0, "pertinencia": 0.0}
    assert p.puntaje([1, 2], [], {"a": 5}) == cero
    assert p.puntaje([1, 2], [{"h": 1, "c": "z", "grado": 1}], {"a": 5}) == cero


def test_dos_parejas_de_una_habilidad_no_suman_mas_de_uno():
    pares = [{"h": 1, "c": "a", "grado": 1}, {"h": 1, "c": "b", "grado": 1}]
    assert p.puntaje([1], pares, {"a": 5, "b": 5})["match"] == 100.0


def test_modelo_de_datos_publicado_cuadra():
    assert p.verificar() == []
