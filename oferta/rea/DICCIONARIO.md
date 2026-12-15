# Cursos gratuitos en español para integrar la IA en el trabajo

Inventario de cursos y recursos educativos gratuitos en español, reunido para orientar la oferta de Academia Atenea frente a lo que piden las vacantes de Bogotá y Cundinamarca.

Registros: 1339. Enseñan IA: 653. Habilidades de base sin IA: 686. Fecha de corte: 2026-12-14.

Unidad de observación: Un curso o recurso, identificado por la dirección de su página propia.

Método: Dos pasadas hechas por agentes de IA con la guía de búsqueda de Academia Atenea. La primera abre cada recurso. La segunda recorre catálogos completos, curso por curso. Después se vuelve a pedir cada dirección para comprobar que responde (campos validacion).

## Archivos

| Archivo | Contenido |
|---|---|
| `cursos.csv` | Todos los registros, con todos los campos. UTF-8 con marca de orden, separado por comas; las listas van separadas por punto y coma. |
| `cursos.json` | Lo mismo, con las listas como listas. |
| `rea_inteligencia_artificial.csv` | Solo los que enseñan IA, con las once columnas de la guía. |
| `rea_habilidades_de_base.csv` | Solo los que no enseñan IA, con las once columnas de la guía. |
| `cursos_metadatos.json` | Esta ficha y el diccionario de campos. |
| `DICCIONARIO.md` | El diccionario, para leer. |

## De dónde sale cada campo

| Fuente | Qué quiere decir |
|---|---|
| guía | Columna que pide la guía de búsqueda de Academia Atenea. |
| fuente | Dato que publica el proveedor del curso. |
| catálogo | Dato del listado del proveedor. |
| clasificación | Lectura de quien revisó el curso. No ha tenido revisión del equipo pedagógico. |
| redactado | Texto escrito por quien revisó, no copiado de la fuente. |
| calculado | Se deriva de otros campos con una regla fija. |
| proceso | Cómo y cuándo llegó el registro. |
| validación | Comprobación automática de la dirección. |

## Campos

| Campo | Tipo | Fuente | Descripción | Valores | Con dato |
|---|---|---|---|---|---|
| `id` | texto | calculado | Identificador estable del curso: huella de su dirección y su título. No cambia entre corridas. | texto libre | 100.0 % |
| `url` | texto | guía | Dirección de la página propia del curso, no de la portada del proveedor. Unos pocos cursos comparten dirección porque el proveedor los publica en una sola página. | texto libre | 100.0 % |
| `titulo` | texto | guía | Título del curso tal como lo publica la fuente. | texto libre | 100.0 % |
| `institucion` | texto | guía | Entidad que ofrece o firma el curso. | texto libre | 100.0 % |
| `pais` | texto | guía | País de la institución. | texto libre | 95.1 % |
| `region` | categoría | calculado | Agrupación del país. | Colombia (293); Resto de América Latina (198); España (254); Internacional (594) | 100.0 % |
| `plataforma` | texto | catálogo | Sitio donde se toma el curso, cuando es distinto de la institución. | texto libre | 94.8 % |
| `tipo_recurso` | categoría | calculado | Tipo de recurso, normalizado a partir del texto de la guía. | Simulador (5); Video (16); Ruta o módulo interactivo (184); Curso en línea (923); Tutorial o ejercicios con código (6); Libro web (34); Guía o material descargable (8); Otro (163) | 100.0 % |
| `idioma` | categoría | calculado | Cómo está en español. El texto original de la fuente va en idioma_detalle. | original en español (866); traducción (374); traducción automática (99); sin dato (0) | 100.0 % |
| `idioma_detalle` | texto | guía | Idioma tal como lo anotó quien revisó el curso. | texto libre | 100.0 % |
| `fecha_publicacion` | texto | guía | Fecha de publicación o de última actualización que declara la fuente. N/D si no la publica. | texto libre | 55.3 % |
| `ensena_ia` | sí o no | clasificación | Sí cuando el curso enseña a usar o a construir IA. No cuando es una habilidad de base (hojas de cálculo, contabilidad, ventas, programación) sin IA. | sí (653); no (686) | 100.0 % |
| `area_tematica` | categoría | calculado | Área del curso, normalizada. El texto original va en area_detalle. | Habilidades de base sin IA (131); Alfabetización en IA (130); IA aplicada al trabajo (306); Ciberseguridad, privacidad y ética (204); Aprendizaje automático (116); Programación y automatización (185); Datos (265); sin clasificar (2) | 100.0 % |
| `area_detalle` | texto | clasificación | Área tal como la anotó quien revisó el curso. | texto libre | 100.0 % |
| `temas_demanda` | lista | clasificación | Temas de la demanda (vacantes) a los que responde. Separados por punto y coma. | texto libre | 100.0 % |
| `competencia_unesco` | categoría | clasificación | Competencia del marco de Unesco que más trabaja. | Planificación y diseño digital (225); Gobernanza y uso de los datos (432); Gestión y ejecución digital (682); sin dato (0) | 100.0 % |
| `nivel` | categoría | clasificación | Nivel de entrada. | inicial (1037); intermedio (247); avanzado (36); sin dato (19) | 98.6 % |
| `horas` | número | fuente | Horas que declara la fuente. Vacío si no las publica. | texto libre | 70.3 % |
| `modalidad` | categoría | fuente | Cómo se cursa. | a ritmo propio (1148); con tutor (112); sincrónico (11); sin dato (68) | 94.9 % |
| `acceso` | categoría | fuente | Qué hay que hacer para entrar. Convocatoria quiere decir que solo abre por temporadas. | libre (311); registro gratuito (619); oyente (189); convocatoria (152); sin dato (68) | 94.9 % |
| `gratuidad` | categoría | calculado | confirmada cuando la fuente deja entrar sin pagar (libre, registro gratuito o convocatoria pública). sin confirmar cuando depende de una opción de oyente que la ficha no garantiza, o cuando no hay dato de acceso. | confirmada (1150); sin confirmar (189) | 100.0 % |
| `certificado` | categoría | fuente | Si entrega certificado y si cuesta. | gratuito (396); de pago (269); no (321); sin dato (353) | 73.6 % |
| `pago_para_practicar` | sí o no | clasificación | Sí cuando leer es gratis pero practicar exige una herramienta o licencia de pago. | sí (135); no (1204) | 100.0 % |
| `licencia` | texto | fuente | Licencia de uso que declara la fuente. La mayoría son gratuitos pero no abiertos. | texto libre | 5.4 % |
| `publico` | texto | fuente | A quién se dirige. | texto libre | 77.1 % |
| `requisitos` | texto | fuente | Conocimientos o condiciones previas, incluido el país de residencia si lo exige. | texto libre | 62.5 % |
| `herramientas` | lista | fuente | Herramientas que se usan en el curso. | texto libre | 48.5 % |
| `descripcion` | texto | redactado | De qué trata, con palabras propias de quien revisó. | texto libre | 94.9 % |
| `contenidos` | lista | fuente | Temario: módulos o unidades. | texto libre | 67.1 % |
| `resultados_aprendizaje` | lista | fuente | Lo que la persona sabrá hacer al terminar. | texto libre | 57.3 % |
| `calidad` | categoría | guía | Calificación de la guía de Academia Atenea. | A (331); B (777); C (231) | 100.0 % |
| `observaciones` | texto | guía | Justificación de la calidad y advertencias. | texto libre | 100.0 % |
| `pasada` | categoría | proceso | 1: búsqueda con la guía, recurso por recurso. 2: recorrido de catálogos. | 1 (68); 2 (1271) | 100.0 % |
| `origen` | texto | proceso | Área de la búsqueda o catálogo del que salió el registro. | texto libre | 100.0 % |
| `archivo_origen` | texto | proceso | Archivo del repositorio donde está el registro original. | texto libre | 100.0 % |
| `verificacion` | categoría | proceso | abierto: quien lo registró abrió la página propia del curso. catalogo: los datos salen del listado del proveedor. | abierto (1056); catalogo (283) | 100.0 % |
| `fecha_busqueda` | texto | guía | Día en que se registró. | texto libre | 100.0 % |
| `validacion_estado` | categoría | validación | Resultado de volver a pedir la dirección después de reunir los catálogos. | responde (1182); redirige (150); bloquea robots (1); no responde (6); sin validar (0) | 100.0 % |
| `validacion_titulo` | categoría | validación | Si el título de la página que respondió comparte palabras con el título del curso. genérico o distinto es frecuente en sitios que se arman con JavaScript y no prueba que el curso falte; pide revisión con navegador. | coincide (919); genérico o distinto (242); sin comparar (178) | 86.7 % |
| `validacion_titulo_pagina` | texto | validación | Título de la página que respondió. | texto libre | 97.9 % |
| `validacion_codigo` | número | validación | Código de respuesta del servidor. | texto libre | 99.9 % |
| `validacion_fecha` | texto | validación | Día de la validación. | texto libre | 100.0 % |
| `validacion_detalle` | texto | validación | Dirección final si redirige, o el error. | texto libre | 11.7 % |

## Límites

1. La clasificación (enseña IA, área, nivel, calidad) la hicieron modelos de lenguaje y falta la revisión del equipo pedagógico.
2. Gratuito no es lo mismo que abierto: pocos cursos declaran una licencia que permita reutilizarlos.
3. Los cursos por convocatoria pueden estar cerrados el día en que se consulte.
4. Que una dirección responda no prueba que el curso siga vigente ni que sea gratuito.
5. Que un curso exista no significa que Academia Atenea ya lo ofrezca.

Este archivo lo escribe `reia oferta`. No se edita a mano.
