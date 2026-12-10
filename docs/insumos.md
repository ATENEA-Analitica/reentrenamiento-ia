# Insumos

Estado al 10 de diciembre de 2026. Los archivos no se versionan: los correos
son de circulación interna y las descargas del SPE pesan cerca de 170 MB.

## Vacantes del Servicio Público de Empleo

| Archivo | Territorio | Filas | Vacantes únicas |
|---|---|---|---|
| `BUE-1-10122026-164620.csv` | Bogotá | 95.438 | 73.759 |
| `BUE-1-10122026-165708.csv` | Cundinamarca | 17.806 | 16.804 |

Descargados el 10 de diciembre de 2026 del buscador de empleo. Veinte columnas:
código, título, descripción, nivel de estudios, rango salarial, prestador,
departamento, municipio, tipo de contrato, enlace, cantidad de puestos, cargo,
fechas de publicación y vencimiento, sector, teletrabajo, discapacidad, meses
de experiencia, hidrocarburos y plaza de práctica.

Casi todas las publicaciones son de octubre a diciembre de 2026. Cerca del 80%
llega por un solo prestador (Computrabajo).

## Correos

| Correo | Fecha | Adjuntos | Para qué sirve |
|---|---|---|---|
| Borrador proyección identificación necesidades de formación IA | 5/12/2026 | `Identificación necesidad formación IA_2026.docx` | Propone cinco necesidades y ocho temáticas en tres niveles, con cifras de IPO 2026, Asocapitales, SDDE, SPE, Fedesoft, Experis, OCDE e ILIA. De aquí sale `conf/tematicas.yaml` |
| Base de conocimiento, rastreo de contenidos, inteligencia artificial | 7/12/2026 | `Guia_busqueda_REA_Inteligencia Artificial 2026.txt`, `Competencias IA_Funcionarios Publicos_2022.pdf` | Guía para buscar y evaluar recursos educativos abiertos en IA y marco de competencias de la Unesco (2022). El CSV que produce la guía entra directo como catálogo en `reia alinear` |

`reia insumos` deja los adjuntos en `ref/`, una carpeta por correo.

## Catálogo de cursos

Pendiente. Cuando llegue, se copia como CSV a `data/entrada/cursos/` con las
columnas de `conf/catalogo_plantilla.csv` (título, institución, enlace, temas,
horas, observaciones) o con el formato de la guía de búsqueda.
