# Cloud Security & CSPM — ficha de evaluación

[English](COMMERCIAL-BRIEF.md) · [Alcance técnico](README.es.md) · [Validación registrada](VALIDATION.md)

## La decisión que facilita

¿Puede tu equipo explicar por qué un hallazgo necesita atención, distinguir cobertura de evaluación y riesgo, y revisar una respuesta antes de ejecutarla? Esta edición local de ingeniería ofrece un flujo inspeccionable para responder esas preguntas.

El repositorio incluye motor Python de hallazgos, dashboard React propio, simulación de remediación y seis stacks Terraform. La integración real con AWS y la finalización de scanners siguen pendientes de aceptación. El dashboard es una aplicación independiente, no la AWS Management Console.

## Primer piloto acotado

Comenzar con los hallazgos sintéticos incluidos. Seleccionar uno, revisar sus campos normalizados y contexto de riesgo, comparar postura y cobertura, preparar una respuesta y exportar la evidencia. Las identidades locales y la remediación son simuladas.

| Elemento de revisión | Entregable a inspeccionar | Pregunta de aceptación |
| --- | --- | --- |
| Hallazgo y responsable | Registro normalizado con cuenta, región y recurso | ¿Conserva la información necesaria para el responsable de respuesta? |
| Prioridad y cobertura | Explicación del puntaje, incertidumbre visible y denominador de cobertura | ¿Puede explicarse la prioridad sin interpretar evidencia ausente como un control aprobado? |
| Respuesta propuesta | Propuesta vinculada y evidencia de aprobación/ejecución simulada | ¿Son claros el objetivo, la acción y los controles de aprobación y cambios de estado? |
| Transferencia de evidencia | Exportación JSON, CSV o HTML | ¿Puede otro revisor reproducir la decisión a partir de las entradas registradas? |

El piloto evalúa el flujo local. La incorporación de fuentes, las aprobaciones autenticadas y la remediación real corresponden a una fase de integración con alcance propio.

## Información para proponer una integración

Describir cuentas y regiones, responsables de servicios de seguridad existentes, formatos de origen, inventario de controles y responsables de respuesta. Acordar tratamiento de datos, retención y acceso antes de aportar hallazgos operativos.

La propuesta debe identificar la fuente seleccionada, límite de cuenta, permisos de lectura, casos esperados y procedimiento de recuperación. La aceptación debe cubrir pruebas autorizadas con fuentes reales, identidad, resultados de scanners y transferencia operativa; las pruebas locales simuladas no demuestran esos resultados.

## Alcance comercial

Revisión de arquitectura, piloto, implementación y transferencia pueden acordarse por separado. El contrato debe definir entregables, exclusiones, revisores, tratamiento de defectos, licencia y soporte. Publicar este código no incluye servicio de monitoreo productivo, certificación normativa ni SLA.

El comprador conserva cuentas, credenciales, activación de servicios AWS y sus costos. La [licencia del repositorio](LICENSE) rige el material publicado; los derechos comerciales requieren acuerdo.

## Comenzar por un flujo de seguridad

[Conversar con Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) indicando fuente de hallazgos, decisión que necesitas mejorar y responsable de respuesta. Mantener credenciales y hallazgos operativos fuera de canales públicos.

[Comparar soluciones del portafolio](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.es.md)
