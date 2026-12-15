---
name: pertinencia-cursos
description: Compara lo que enseña cada curso con lo que piden las vacantes y calcula match, cobertura y pertinencia por tema, con validación a ciegas por agentes. Usar cuando cambien los cursos, los avisos o la instrucción que decide las parejas.
---

# Pertinencia de los cursos

Necesita lo que dejan `demanda-habilidades` y `oferta-cursos`, credenciales de la
API de Claude y Ollama con `jina/jina-embeddings-v2-base-es`. La corrida completa
cuesta unos dólares: pedir permiso antes.

1. `reia temarios`: lee la página pública de los cursos sin temario completo. El
   texto queda en `data/`, que no se publica. Después `reia etiquetar`, que
   asigna a cada curso los temas que surgieron de los avisos.
2. `reia pertinencia`: extrae lo que enseña cada curso con cita, lo empareja y
   escribe las tablas y los JSON de `oferta/rea/pertinencia/`. Se reanuda sola. Si
   cambia una instrucción, apartar antes el `.jsonl` de ese paso en
   `data/intermedio/cursos/`. Cada pareja aceptada (`DECIDE`, `pares.jsonl`) pasa
   por una segunda lectura (`CONFIRMA`, `confirmadas.jsonl`).
   Si cambia el texto de un curso que ya estaba, quitar sus líneas de
   `ensena.jsonl` y `pares.jsonl`.
3. `reia muestras --ronda N`, con un N nuevo si cambió la instrucción: una pareja
   usada para corregir no sirve para calificar. Con `--casa` la muestra sale solo
   de la matriz de Academia Atenea.
4. En paralelo, cada uno con su carpeta de `data/intermedio/cursos/validacionN/` y
   sin que pueda ver `clave.json`:
   - dos `validador-de-parejas`: `v1/parejas.json` (de la 1 a la 200) y
     `v2/parejas.json` (de la 200 a la 1);
   - dos `auditor-de-extraccion`: revisión A con `a/cursos.json` y revisión B con
     `b/codigos.json`.
   Cada uno escribe `salida.json` en su carpeta.
5. `reia medir --ronda N`. Si hubo desacuerdos, los deja en `arb/desacuerdos.json`:
   llamar a un `arbitro-de-parejas` y volver a medir.
6. Decidir con el resultado. Si el modelo se aparta mucho de los validadores,
   corregir `DECIDE` o `CONFIRMA` y repetir con otra ronda; no publicar esos porcentajes.
7. Escribir `informes/datos/pertinencia_confianza.json` (clave `texto`) con lo
   medido, y correr `reia pertinencia`, `reia tablero`, `reia informe` y
   `reia verificar`.
8. Anotar la ronda en `oferta/rea/AGENTES.md`.

Al contar resultados: la validación es de agentes, no de personas, y comparten
familia de modelo con quien se evalúa. Los cursos sin evidencia quedan sin
porcentaje, no en cero. Match, cobertura y pertinencia no miden calidad.
Publicar siempre con permiso.
