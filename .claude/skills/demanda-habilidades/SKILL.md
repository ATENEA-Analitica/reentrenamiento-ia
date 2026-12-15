---
name: demanda-habilidades
description: Construye las categorías de habilidades que piden las vacantes, desde los avisos y sin taxonomía previa (teoría fundamentada), y estima cuáles puede mejorar la IA. Usar al recibir un corte nuevo de vacantes o para ampliar el libro de categorías.
---

# Habilidades que piden los avisos

Método completo en `docs/metodo_cualitativo.md`. El orden importa: primero se
escucha el aviso; la IA y los informes solo entran al final.

1. `reia vacantes`, `reia clasificar`, `reia descriptivo`.
2. `reia muestrear --lotes 8 --por-lote 25`. Un agente `codificador-abierto` por
   lote. Repetir hasta que un lote nuevo no agregue categorías.
3. `reia axial` y un agente `codificador-axial`. Después `reia cualitativo`.
4. `reia lotes enviar`, `estado` y `recoger`: un modelo lee todos los avisos con
   la misma pregunta. Cuesta dinero y manda el texto a la API: pedir permiso.
5. `reia conceptos` (necesita Ollama con los vectores de
   `jina/jina-embeddings-v2-base-es`). Un agente `lector-de-conceptos` por tramo
   de `cualitativo/masivo/tramos/`.
6. Un agente `lector-ia` por tramo. Después `reia integrar`.

Comprobar: toda ficha con decisión, toda cita aparece en su aviso.
