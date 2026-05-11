Next.js Routes vigentes – Pasofirme

Alcance
Este documento define únicamente el contrato vigente del frontend.

Layout base
- `frontend/app/layout.tsx`
- `frontend/app/page.tsx`
- `frontend/app/casos/page.tsx`
- `frontend/app/casos/[id]/page.tsx`
- `frontend/app/casos/[id]/evidencia/[evidenceId]/page.tsx`
- `frontend/app/casos/nuevo/[step]/page.tsx`
- `frontend/app/ayuda/page.tsx`

1. Inicio – /
Propósito:
- orientar a la persona usuaria dentro de la aplicación
- separar de inmediato iniciar caso, consultar caso y ayuda

Comportamiento UX vigente:
- la home ya no ejecuta el intake completo
- la navegación lateral es estable y separa modos de uso
- la UI usa lenguaje de usuario y no taxonomías jurídicas internas
- la IA se presenta como apoyo para checklist, retrieval y borrador, no como abogado autónomo

Estado:
- `implemented`

2. Consultar casos – /casos
Propósito:
- listar expedientes existentes
- buscar por número de control o texto del relato
- abrir un caso ya persistido

Estado:
- `implemented`

3. Flujo guiado nuevo caso – /casos/nuevo/[step]
Propósito:
- ejecutar el intake como secuencia real de pantallas
- mostrar un solo paso principal por pantalla
- persistir el caso y avanzar sin saturar la vista
- exponer en `/casos/nuevo/resultado` la trazabilidad del orquestador para checklist, dossier y anexos procesados

Pasos vigentes:
- `/casos/nuevo/paso-1`
- `/casos/nuevo/paso-2`
- `/casos/nuevo/paso-3`
- `/casos/nuevo/paso-4`
- `/casos/nuevo/paso-5`
- `/casos/nuevo/resultado`

Estado:
- `implemented`

4. Detalle de caso – /casos/[id]
Propósito:
- reabrir un expediente existente
- ver resumen, estado y anexos disponibles
- recuperar binarios originales o normalizados de las pruebas ya procesadas
- exponer las últimas trazas persistidas de checklist y dossier, además de trazas por anexo cuando existan

Estado:
- `implemented`

4.1. Detalle de anexo – /casos/[id]/evidencia/[evidenceId]
Propósito:
- abrir un anexo específico del caso
- ver OCR o transcripción completa, estructura conversacional y descargas disponibles
- ver la traza puntual del orquestador para ese anexo cuando fue procesado por la capa actual

Estado:
- `implemented`

5. Ayuda – /ayuda
Propósito:
- explicar el uso básico del sistema
- aclarar el rol de la IA y sus límites

Estado:
- `implemented`

6. Regla del frontend
No se debe documentar una ruta como vigente hasta que:
- exista en `frontend/app`
- tenga contrato de datos definido
- exista al menos un backend contract asociado cuando aplique

7. Configuración esperada del frontend vigente
- framework: Next.js App Router
- autenticación: no integrada en runtime
- consumo de API: backend HTTP externo
