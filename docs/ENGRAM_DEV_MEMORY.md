Engram de Desarrollo – Pasofirme

1. Propósito
Este documento define Engram de desarrollo como memoria de continuidad de contexto del asistente para que el contexto relevante no se pierda cuando la conversación se compacte.

No define la memoria de la aplicación.
La memoria de aplicación sigue siendo una capacidad persistente del producto, inspirada en arquitectura Engram, y permanece fuera del slice vigente hasta que se implemente como backend real.

2. Objetivo
La memoria de desarrollo debe:
- preservar el contexto relevante del asistente entre compactaciones
- evitar rediscutir supuestos ya corregidos por pérdida de contexto
- reducir ciclos repetitivos causados por compresión de conversación
- recuperar hechos estables del repo que el asistente necesita para seguir trabajando

3. Implementación vigente
La memoria de desarrollo se implementa en dos capas:

3.1. Memoria operativa corta
Ubicación:
- `/memories/repo/`

Uso:
- hechos breves del repositorio que ayudan a reconstruir contexto
- invariantes confirmados que deben sobrevivir a la compactación
- supuestos corregidos para que no reaparezcan
- restricciones del entorno que afectan trabajo futuro
- workflows verificados que conviene recordar tras compresión de contexto

Regla:
- cada nota debe ser corta, estable y accionable

3.2. Promoción canónica
Ubicación:
- `docs/`

Uso:
- contratos
- arquitectura
- persistencia
- estado real de trazabilidad
- reglas operativas del producto o del slice vigente

Regla:
- si una nota de memoria cambia la forma correcta de implementar el sistema, debe promoverse a la capa canónica

4. Archivos recomendados en `/memories/repo/`
- `project-facts.md` para hechos estables del repositorio
- `kb-authority-model.md` para invariantes del knowledge base ya corregidos
- `engram-dev-memory.md` para protocolo corto y recordatorios de operación del agente

5. Cuándo leer memoria de desarrollo
- antes de cambios arquitectónicos o multiarchivo
- antes de tocar contratos, taxonomías o persistencia
- antes de proponer un nuevo slice
- antes de corregir una decisión que ya fue discutida previamente
- después de una compactación o cuando falte contexto relevante de conversación previa

6. Cuándo escribir memoria de desarrollo
- al corregir una suposición importante
- al fijar una convención estable
- al descubrir una limitación de entorno relevante
- al verificar un flujo operativo que se repetirá

7. Qué sí guardar
- hechos cortos del repo útiles para reconstruir contexto
- invariantes técnicos que no deben olvidarse tras compactación
- decisiones de naming o semántica ya resueltas
- restricciones confirmadas del entorno
- comandos o flujos verificados con valor de continuidad

8. Qué no guardar
- planes especulativos sin decisión
- texto largo duplicado de docs canónicos
- logs temporales
- resúmenes de conversación sin valor operativo posterior
- estado runtime del producto o payloads de memoria de aplicación

9. Regla de promoción
Si una entrada de memoria afecta:
- contratos JSON
- rutas backend o frontend
- persistencia
- arquitectura
- trazabilidad
- límites del slice vigente

entonces debe reflejarse también en la documentación canónica del repositorio.

10. Separación estricta con memoria de aplicación
La memoria de desarrollo:
- sirve solo al asistente para conservar contexto entre compactaciones
- vive en `/memories/repo/`

La memoria de aplicación:
- sirve al producto en runtime
- debe vivir en backend y persistencia propias
- debe inspirarse en arquitectura Engram, no copiar la memoria de desarrollo
- debe distinguir explícitamente caso, KB legal, memoria operacional y artefactos aprendidos

11. Estado actual
- Engram de desarrollo: `implemented`
- Engram de aplicación: `planned`

12. Criterio de éxito
Engram de desarrollo funciona correctamente si:
- el asistente no depende de que el usuario repita contexto ya trabajado tras una compactación
- decisiones previas relevantes se recuperan antes de cambios grandes
- los cambios importantes se promueven a docs canónicos cuando corresponde
- la memoria repo se mantiene corta, estable y útil