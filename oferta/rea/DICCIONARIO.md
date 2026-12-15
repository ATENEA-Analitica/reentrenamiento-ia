# Cursos gratuitos en español para integrar la IA en el trabajo

Inventario de cursos y recursos educativos gratuitos en español, reunido para orientar la oferta de Academia Atenea frente a lo que piden las vacantes de Bogotá y Cundinamarca.

Registros: 1552. Enseñan IA: 652. Habilidades de base sin IA: 900. Fecha de corte: 2026-12-15.

Unidad de observación: Un curso o recurso, identificado por la dirección de su página propia.

Método: Cursos de la matriz de Academia Atenea y dos pasadas hechas por agentes de IA con la guía de búsqueda de Academia Atenea. La primera abre cada recurso. La segunda recorre catálogos completos, curso por curso. Después se vuelve a pedir cada dirección para comprobar que responde (campos validacion).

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
| Academia | Matriz de cursos y catálogo público de Academia Atenea. |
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
| `academia_atenea` | categoría | Academia | Si el curso es de la casa. selección TIC: hoja TIC de la matriz, la que curó Academia Atenea. otros de la matriz: las demás hojas. otros de su catálogo: están en el catálogo público y no en la matriz. | selección TIC (125); otros de la matriz (168); otros de su catálogo (21); no (1238) | 100.0 % |
| `en_catalogo_academia` | categoría | Academia | Si el curso de la casa aparecía en el catálogo público de Academia el día de la consulta. | sí (289); no (25); no aplica (1238) | 100.0 % |
| `aliado` | texto | Academia | Entidad que produce el curso que ofrece Academia. | texto libre | 18.9 % |
| `url_aliado` | texto | Academia | Página del curso en el sitio del aliado. | texto libre | 12.9 % |
| `eje_academia` | texto | Academia | Eje temático que le asigna la matriz. | texto libre | 18.9 % |
| `pais` | texto | guía | País de la institución. | texto libre | 95.7 % |
| `region` | categoría | calculado | Agrupación del país. | Colombia (534); Resto de América Latina (170); España (254); Internacional (594) | 100.0 % |
| `plataforma` | texto | catálogo | Sitio donde se toma el curso, cuando es distinto de la institución. | texto libre | 95.6 % |
| `tipo_recurso` | categoría | calculado | Tipo de recurso, normalizado a partir del texto de la guía. | Simulador (5); Video (16); Ruta o módulo interactivo (184); Curso en línea (1140); Tutorial o ejercicios con código (6); Libro web (34); Guía o material descargable (8); Otro (159) | 100.0 % |
| `idioma` | categoría | calculado | Cómo está en español. El texto original de la fuente va en idioma_detalle. | original en español (1079); traducción (374); traducción automática (99); sin dato (0) | 100.0 % |
| `idioma_detalle` | texto | guía | Idioma tal como lo anotó quien revisó el curso. | texto libre | 100.0 % |
| `fecha_publicacion` | texto | guía | Fecha de publicación o de última actualización que declara la fuente. N/D si no la publica. | texto libre | 61.5 % |
| `ensena_ia` | sí o no | clasificación | Sí cuando el curso enseña a usar o a construir IA. No cuando es una habilidad de base (hojas de cálculo, contabilidad, ventas, programación) sin IA. | sí (652); no (900) | 100.0 % |
| `area_tematica` | categoría | calculado | Área del curso, normalizada. El texto original va en area_detalle. | Habilidades de base sin IA (293); Alfabetización en IA (130); IA aplicada al trabajo (303); Ciberseguridad, privacidad y ética (210); Aprendizaje automático (115); Programación y automatización (229); Datos (270); sin clasificar (2) | 100.0 % |
| `area_detalle` | texto | clasificación | Área tal como la anotó quien revisó el curso. | texto libre | 100.0 % |
| `temas_demanda` | lista | clasificación | Temas de la demanda (vacantes) a los que responde. Separados por punto y coma. | texto libre | 89.2 % |
| `competencia_unesco` | categoría | clasificación | Competencia del marco de Unesco que más trabaja. | Planificación y diseño digital (266); Gobernanza y uso de los datos (438); Gestión y ejecución digital (736); sin dato (112) | 92.8 % |
| `nivel` | categoría | clasificación | Nivel de entrada. | inicial (1161); intermedio (331); avanzado (41); sin dato (19) | 98.8 % |
| `horas` | número | fuente | Horas que declara la fuente. Vacío si no las publica. | texto libre | 77.6 % |
| `modalidad` | categoría | fuente | Cómo se cursa. | a ritmo propio (1132); con tutor (112); sincrónico (11); sin dato (297) | 80.9 % |
| `acceso` | categoría | fuente | Qué hay que hacer para entrar. Convocatoria quiere decir que solo abre por temporadas. | libre (311); registro gratuito (832); oyente (189); convocatoria (152); sin dato (68) | 95.6 % |
| `gratuidad` | categoría | calculado | confirmada cuando la fuente deja entrar sin pagar (libre, registro gratuito o convocatoria pública). sin confirmar cuando depende de una opción de oyente que la ficha no garantiza, o cuando no hay dato de acceso. | confirmada (1363); sin confirmar (189) | 100.0 % |
| `certificado` | categoría | fuente | Si entrega certificado y si cuesta. | gratuito (396); de pago (269); no (321); sin dato (566) | 63.5 % |
| `pago_para_practicar` | sí o no | clasificación | Sí cuando leer es gratis pero practicar exige una herramienta o licencia de pago. | sí (135); no (1417) | 100.0 % |
| `licencia` | texto | fuente | Licencia de uso que declara la fuente. La mayoría son gratuitos pero no abiertos. | texto libre | 4.6 % |
| `publico` | texto | fuente | A quién se dirige. | texto libre | 65.7 % |
| `requisitos` | texto | fuente | Conocimientos o condiciones previas, incluido el país de residencia si lo exige. | texto libre | 53.9 % |
| `herramientas` | lista | fuente | Herramientas que se usan en el curso. | texto libre | 41.9 % |
| `descripcion` | texto | redactado | De qué trata, con palabras propias de quien revisó. | texto libre | 95.6 % |
| `contenidos` | lista | fuente | Temario: módulos o unidades. | texto libre | 64.6 % |
| `resultados_aprendizaje` | lista | fuente | Lo que la persona sabrá hacer al terminar. | texto libre | 59.0 % |
| `calidad` | categoría | guía | Calificación de la guía de Academia Atenea. sin calificar: llegó por la matriz y no pasó por la guía. | A (331); B (761); C (231); sin calificar (229) | 100.0 % |
| `observaciones` | texto | guía | Justificación de la calidad y advertencias. | texto libre | 85.2 % |
| `pasada` | categoría | proceso | 1: búsqueda con la guía, recurso por recurso. 2: recorrido de catálogos. 3: matriz de Academia Atenea. | 1 (68); 2 (1255); 3 (229) | 100.0 % |
| `origen` | texto | proceso | Área de la búsqueda o catálogo del que salió el registro. | texto libre | 100.0 % |
| `archivo_origen` | texto | proceso | Archivo del repositorio donde está el registro original. | texto libre | 100.0 % |
| `verificacion` | categoría | proceso | abierto: quien lo registró abrió la página propia del curso. catalogo: los datos salen del listado del proveedor. | abierto (1056); catalogo (496) | 100.0 % |
| `fecha_busqueda` | texto | guía | Día en que se registró. | texto libre | 100.0 % |
| `validacion_estado` | categoría | validación | Resultado de volver a pedir la dirección después de reunir los catálogos. | responde (1177); redirige (150); bloquea robots (1); no responde (6); sin validar (218) | 86.0 % |
| `validacion_titulo` | categoría | validación | Si el título de la página que respondió comparte palabras con el título del curso. genérico o distinto es frecuente en sitios que se arman con JavaScript y no prueba que el curso falte; pide revisión con navegador. | coincide (918); genérico o distinto (238); sin comparar (396) | 74.5 % |
| `validacion_titulo_pagina` | texto | validación | Título de la página que respondió. | texto libre | 84.1 % |
| `validacion_codigo` | número | validación | Código de respuesta del servidor. | texto libre | 85.9 % |
| `validacion_fecha` | texto | validación | Día de la validación. | texto libre | 86.0 % |
| `validacion_detalle` | texto | validación | Dirección final si redirige, o el error. | texto libre | 10.1 % |

## Límites

1. La clasificación (enseña IA, área, nivel, calidad) la hicieron modelos de lenguaje y falta la revisión del equipo pedagógico.
2. Gratuito no es lo mismo que abierto: pocos cursos declaran una licencia que permita reutilizarlos.
3. Los cursos por convocatoria pueden estar cerrados el día en que se consulte.
4. Que una dirección responda no prueba que el curso siga vigente ni que sea gratuito.
5. Que un curso de otra entidad exista no significa que Academia Atenea lo ofrezca: los de la casa están marcados en academia_atenea.

Este archivo lo escribe `reia oferta`. No se edita a mano.
