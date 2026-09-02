# Resumen Final de Validaciones Text-to-SQL

Accuracy original, media bootstrap (2000 muestras) ± desviación estándar,
e intervalo de confianza al 95%, por agente, métrica y nivel.

## Todos los niveles (combinado)

| Agente                | Métrica | Accuracy | Bootstrap mean ± std | IC 95%         |
| --------------------- | ------- | -------- | -------------------- | -------------- |
| our_agent             | EX      | 0.698    | 0.697 ± 0.070        | [0.558, 0.837] |
| our_agent             | FLEX    | 0.837    | 0.837 ± 0.056        | [0.721, 0.930] |
| baseline_agent_simple | EX      | 0.605    | 0.604 ± 0.073        | [0.465, 0.744] |
| baseline_agent_simple | FLEX    | 0.721    | 0.721 ± 0.067        | [0.581, 0.837] |
| baseline_template     | EX      | 0.512    | 0.514 ± 0.077        | [0.372, 0.651] |
| baseline_template     | FLEX    | 0.581    | 0.583 ± 0.077        | [0.419, 0.721] |

## Basic

| Agente                | Métrica | Accuracy | Bootstrap mean ± std | IC 95%         |
| --------------------- | ------- | -------- | -------------------- | -------------- |
| our_agent             | EX      | 0.833    | 0.834 ± 0.111        | [0.583, 1.000] |
| our_agent             | FLEX    | 1.000    | 1.000 ± 0.000        | [1.000, 1.000] |
| baseline_agent_simple | EX      | 0.833    | 0.834 ± 0.109        | [0.583, 1.000] |
| baseline_agent_simple | FLEX    | 0.917    | 0.915 ± 0.080        | [0.750, 1.000] |
| baseline_template     | EX      | 0.750    | 0.751 ± 0.124        | [0.500, 1.000] |
| baseline_template     | FLEX    | 0.917    | 0.917 ± 0.079        | [0.750, 1.000] |

## Intermediate

| Agente                | Métrica | Accuracy | Bootstrap mean ± std | IC 95%         |
| --------------------- | ------- | -------- | -------------------- | -------------- |
| our_agent             | EX      | 0.900    | 0.902 ± 0.095        | [0.700, 1.000] |
| our_agent             | FLEX    | 1.000    | 1.000 ± 0.000        | [1.000, 1.000] |
| baseline_agent_simple | EX      | 0.700    | 0.696 ± 0.145        | [0.400, 0.900] |
| baseline_agent_simple | FLEX    | 0.800    | 0.797 ± 0.126        | [0.500, 1.000] |
| baseline_template     | EX      | 0.500    | 0.501 ± 0.157        | [0.200, 0.800] |
| baseline_template     | FLEX    | 0.500    | 0.503 ± 0.159        | [0.200, 0.800] |

## Advanced

| Agente                | Métrica | Accuracy | Bootstrap mean ± std | IC 95%         |
| --------------------- | ------- | -------- | -------------------- | -------------- |
| our_agent             | EX      | 0.524    | 0.525 ± 0.108        | [0.333, 0.714] |
| our_agent             | FLEX    | 0.667    | 0.667 ± 0.101        | [0.476, 0.857] |
| baseline_agent_simple | EX      | 0.429    | 0.425 ± 0.108        | [0.238, 0.667] |
| baseline_agent_simple | FLEX    | 0.571    | 0.570 ± 0.108        | [0.333, 0.762] |
| baseline_template     | EX      | 0.381    | 0.384 ± 0.106        | [0.190, 0.573] |
| baseline_template     | FLEX    | 0.429    | 0.432 ± 0.111        | [0.190, 0.667] |
