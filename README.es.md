![AWS Cloud Security & CSPM Platform](assets/banner.svg)

# AWS Cloud Security & CSPM Platform

**Detect. Protect. Govern. Remediate.**

Edición de ingeniería 1.0.0 · Arquitectura V3 · Serie 05/07 · [English](README.md)

Plataforma de seguridad AWS con Terraform modular, motor Python de hallazgos y dashboard React independiente. Permite normalizar hallazgos, revisar riesgo, medir cobertura y evaluar propuestas de remediación en un entorno local reproducible.

**Estado de entrega:** código ejecutable y sandbox local con datos sintéticos. Terraform se validó con proveedores simulados; AWS real permanece sin verificar. La CLI bloquea evaluación cloud, plan y despliegue. [Estado de implementación](IMPLEMENTATION-STATUS.md)

[Arquitectura](#arquitectura) · [Vista local](#dashboard-propio--vista-previa-local) · [Inicio rápido](#inicio-rápido) · [Consultas comerciales](#entrega-y-consultas-comerciales)

## Encaje comercial

**Convertir hallazgos de seguridad en prioridades de revisión explicables.**

**Cliente objetivo:** Equipos de seguridad cloud que evalúan hallazgos y respuesta controlada.

**Entregable actual:** Inteligencia local de hallazgos, cobertura, simulación de remediación y Terraform.

**Estado de compra técnica:** Edición local de ingeniería; fuentes reales, scanners y aceptación AWS pendientes.

[Alcance, evaluación y criterios de aceptación](COMMERCIAL-BRIEF.es.md) · [Conversar sobre tu proyecto](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

## Valor para el negocio

Para equipos de seguridad cloud, responsables de plataforma y consultores que evalúan una base de operaciones cuyo código y reglas pueden inspeccionar.

| Necesidad | Mecanismo incluido | Utilidad para el equipo |
| --- | --- | --- |
| Comparar hallazgos de varias fuentes | Modelo normalizado, alcance por cuenta/región y consultas acotadas | Revisar evidencia con un formato y contexto de propiedad comunes. |
| Priorizar con información incompleta | Ponderaciones, incertidumbre visible y cobertura separada | Distinguir prioridad de riesgo y completitud de la evaluación. |
| Revisar una respuesta antes de ejecutarla | Propuestas locales, exportaciones y simulación | Evaluar el proceso antes de integrar acciones reales. |

El comprador conserva cuentas, datos, activación de servicios y costos. La edición permite evaluación local y planificación; la operación real necesita integración y aceptación adicionales.

## Arquitectura

![Arquitectura de seguridad AWS con fondo blanco y responsabilidades separadas](architecture/diagrams/high-level.png)

Seis stacks separan bootstrap, foundation, governance, detection, automation y reporting. El orden de dependencia es **00 → 01 → 02 → 03 → 05 → 04**, porque automation consume la tabla y las notificaciones de reporting. El navegador accede directamente a la API autenticada.

[Diagrama editable](architecture/diagrams/high-level.svg) · [Arquitectura y límites](docs/ARCHITECTURE.md)

## Capacidades

- ASFF, subconjunto OCSF y adaptadores seleccionados; alcance por cuenta/región, paginación acotada, escrituras optimistas y deduplicación.
- Priorización por severidad, exposición, criticidad y sensibilidad; la falta de contexto genera un rango visible.
- Postura y cobertura con denominadores separados y control de vigencia; suprimir un fallo no lo convierte en aprobado.
- Propuestas locales vinculadas a hashes, revisión independiente simulada, vencimiento y detección de cambios.
- Terraform para Security Hub CSPM, GuardDuty, Inspector, Access Analyzer, Config, CloudTrail y Macie opcional, con almacenamiento, colas y monitoreo.
- Exportaciones JSON/CSV/HTML, configuración y empaquetado determinista.

## Dashboard propio — vista previa local

![Dashboard independiente ejecutado localmente con hallazgos sintéticos; no es la consola de AWS](assets/dashboard.png)

**Esta es la interfaz React del proyecto, no la AWS Management Console ni una interfaz oficial de AWS.** La captura muestra datos sintéticos locales. El proyecto es independiente y no está afiliado ni avalado por AWS.

El dashboard local permite revisar hallazgos, postura, propuestas y reportes. El código del dashboard cloud incluye lectura autenticada de hallazgos y exportación de la página actual. Inventario de postura cloud, remediación real y archivo automático de reportes siguen pendientes. Los fixtures sintéticos están identificados y se excluyen del paquete Lambda.

## Perfiles e integración

| Perfil | Configuración de detección | Alcance previsto |
| --- | --- | --- |
| Starter | CSPM, Access Analyzer, Config y CloudTrail | Base inicial. |
| Professional | Starter más GuardDuty e Inspector | Detección ampliada. |
| Enterprise | Defaults Professional y entradas extensibles de cuentas/regiones | Gobierno revisado por el comprador. |

Los ejemplos comienzan en Development Mode. Macie es opcional. Los servicios existentes requieren referencias. Inscripción y delegación en Organizations son prerrequisitos del comprador; la plataforma no cambia sus políticas automáticamente. Los perfiles son presets, no prueba de cobertura desplegada.

## Inicio rápido

Requiere Python 3.10+, Node.js y npm. La instalación descarga dependencias públicas; no necesita credenciales AWS.

**PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m security_platform validate
.\.venv\Scripts\python.exe -m security_platform build
.\.venv\Scripts\python.exe -m security_platform local
```

**Bash**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m security_platform validate
.venv/bin/python -m security_platform build
.venv/bin/python -m security_platform local
```

Abre `http://127.0.0.1:8787` y detén el servidor con Ctrl+C. La base sintética persistente queda en `.local/security.db`. [CLI y verificación](QUICKSTART.md)

## Seguridad y validación

Lectura y procesamiento Lambda usan roles separados. La API exige tokens Cognito y pertenencia a un grupo de seguridad permitido. Los grupos autorizados comparten el alcance de cuentas configurado: la aplicación de operadores no implementa aislamiento SaaS por tenant. La identidad local no demuestra separación de funciones organizacional.

Pasaron **38 pruebas Python**, Ruff, TypeScript/Vite, el recorrido local del navegador y planes simulados de **seis raíces Terraform**. Checkov no completó su ejecución por un fallo del lanzador. Trivy, Gitleaks, TFLint y OPA no fueron validados. AWS real, Cognito e instalación Linux nativa siguen pendientes.

[Validación](VALIDATION.md) · [Seguridad](SECURITY.md) · [Costos](COST-ESTIMATION.md)

## Mapa del repositorio

| Ruta | Contenido |
| --- | --- |
| [security_platform](security_platform/) | Hallazgos, puntuación, persistencia, simulador y CLI |
| [application/frontend](application/frontend/) | React, TypeScript, Vite y cliente Cognito |
| [terraform](terraform/) | Seis stacks, módulos y pruebas simuladas |
| [config](config/) / [profiles](profiles/) | Esquema y presets |
| [tests](tests/) / [examples](examples/) | Comportamiento y evidencia sintética |
| [docs](docs/) | Arquitectura, operación e integración |

## Entrega y consultas comerciales

La edición reúne motor, dashboard, infraestructura, perfiles, fixtures, pruebas y documentación para evaluación técnica.

| Incluido | Aceptación adicional para producción |
| --- | --- |
| Hallazgos, puntuación, postura y reportes locales | Fuentes reales, inventario de cobertura y recuperación |
| Propuestas con hashes y remediación simulada | Aprobación autenticada, acciones reales y auditoría |
| Terraform, locks y pruebas simuladas | IAM del cliente, incorporación de cuentas y despliegue |
| Dashboard, guías y archivo fuente con checksums | Escáneres completos, licencia y soporte |

**Ruta de evaluación:** ejecutar el flujo sintético → revisar semántica de riesgo y cobertura → mapear cuentas y servicios existentes → acordar integración y aceptación.

[Descargar candidato de ingeniería](https://github.com/emanuelgm1998-byte/aws-cloud-security-platform/releases/tag/v1.0.0-engineering) · [Estado de entrega](IMPLEMENTATION-STATUS.md) · [Licencia](LICENSE)

El archivo incluye manifiesto SHA-256 y checksum externo. Cada release conserva su versión fija. El acceso público al código no concede licencia general de uso o redistribución; los derechos comerciales se acuerdan por separado.

Para definir un proyecto, [contacta a Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) e indica el uso previsto, tu entorno actual y los criterios de aceptación. Licencia, implementación, precio y soporte se acuerdan por separado. El repositorio no incluye un servicio gestionado ni un SLA.

## Autor y credenciales

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Selecciona una insignia para verificar la credencial en Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification"></a>
