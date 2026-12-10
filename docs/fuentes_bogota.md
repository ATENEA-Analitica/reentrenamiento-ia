# Otras fuentes de vacantes para Bogotá

Averiguación del 10 de diciembre de 2026. No existe hoy una fuente pública descargable con historia de vacantes a nivel de registro y con texto para Bogotá. Hay dos rutas reales: pedir el histórico a la Unidad del SPE y empezar a acumular capturas propias del buscador. Los CSV actuales ya incluyen Bogotá (73.759 vacantes) y las vacantes de la Agencia Distrital de Empleo, que aparece como prestador «BOGOTÁ DISTRITO CAPITAL».

| Fuente | Qué trae | Historia | Acceso | Viabilidad |
|---|---|---|---|---|
| Histórico del SISE, Unidad del SPE | La misma fuente de los CSV: una fila por vacante, con las 20 columnas y posiblemente la descripción completa. El Banco de la República lo ha usado con texto y salario. | Desde 2015 aproximadamente (sin verificar) | Solicitud institucional entre entidades, probablemente con acuerdo de confidencialidad | La mejor ruta para tener historia comparable. Requiere oficio. |
| Buscador de empleo del SPE, captura periódica | Lo mismo que los CSV actuales. La página consulta un servicio propio que entrega los registros por departamento y desde una fecha de publicación; el texto llega cortado a 998 caracteres desde el origen. | Solo vacantes vigentes; no hay historia hacia atrás | Descarga manual como hoy. La consulta automática es técnicamente posible, pero no es un servicio declarado y los términos reservan las bases de datos | Construye el panel hacia adelante y permite ver cuándo desaparece cada vacante. Conviene pedir autorización expresa antes de automatizar. |
| DataEmpleo, Unidad del SPE | Agregados: boletines y anexos en Excel de ofertas y puestos por departamento, ocupación, nivel educativo, experiencia y salario. Sin registros ni texto. | Varios años | Descarga directa | Sirve para reconstruir la serie agregada de Bogotá mientras llega el histórico. |
| Datos abiertos de Bogotá y datos.gov.co | No hay conjuntos de vacantes. Solo indicadores agregados de mercado laboral. | No aplica | Descarga directa | No sirve para este fin. |
| Agencia Distrital de Empleo (SDDE) | Publica conteos semanales en notas de prensa. Sus vacantes ya vienen en la descarga del SPE. | El histórico propio solo por solicitud a la SDDE (sin verificar) | Solicitud institucional | Complemento distrital; se puede aislar hoy por prestador. |
| Banco de la República, índices de vacantes | Índices agregados de vacantes para siete ciudades, incluida Bogotá. | Décadas | Consulta pública | Contexto y validación de tendencia; no es un conjunto de vacantes. |
| Base de la Universidad del Rosario (Cárdenas Rubio) | Cerca de 2,25 millones de vacantes de portales colombianos, con texto (sin verificar: las páginas no cargaron). | 2016 a 2018 | No está publicada; se pediría al autor | Útil como línea de base histórica con texto, no comparable una a una con el SPE. |
| Proveedores comerciales (Techmap, Lightcast) | Avisos de portales privados con texto. | Desde 2020 o 2024 según proveedor (sin verificar) | Compra de licencia | Solo si hay presupuesto; cobertura por ciudad sin confirmar. |
| Portales privados (Computrabajo, elempleo, LinkedIn) | Avisos completos. | Solo vigentes | Sus términos prohíben o bloquean la extracción automática | Descartado sin autorización. |

## Rutas candidatas, en orden

1. Oficio a la Unidad del SPE pidiendo el histórico de vacantes de Bogotá (2015 en adelante, mismas columnas, descripción sin recorte) y, en el mismo oficio, autorización para la consulta periódica del buscador.
2. Mientras tanto, descargar el CSV de Bogotá y Cundinamarca cada semana o cada quince días y acumularlo: `reia vacantes` ya une todos los archivos de `data/entrada/vacantes/` y deja una fila por código.
3. Usar los anexos de DataEmpleo para la serie agregada de años anteriores.

Son candidatas: ninguna está decidida.

## Notas técnicas

El buscador es una aplicación que consulta un servicio propio sin autenticación ni documentación. Acepta como filtros los nombres de columna (departamento, municipio, fecha de publicación desde, palabra clave) y entrega 50 registros por página. No se automatizó nada contra ese servicio: no es una interfaz declarada, sus términos de uso prohíben reproducir las bases de datos sin autorización y un parámetro desconocido produce un error de base de datos, lo que aconseja no explorarlo.

Lo marcado como «sin verificar» viene de resúmenes o de páginas que no cargaron durante la consulta.
