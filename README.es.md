![AWS Cloud Security & CSPM](assets/banner.svg)

# AWS Cloud Security & CSPM Platform

**Detect. Protect. Govern. Remediate.**

Architecture V3 · Serie 05/07 · [English](README.md)

Plataforma de seguridad nativa AWS con seis stacks Terraform, motor Python de hallazgos y consola React. Incluye un entorno local ejecutable con datos sintéticos, reportes y propuestas de remediación sujetas a revisión.

El código permite normalizar hallazgos, separar cuentas y regiones, calcular riesgo con incertidumbre explícita y medir postura junto con cobertura. La simulación comprueba aprobación independiente, vencimiento y cambios en la configuración del recurso.

## Instalación

Sigue los comandos de [inicio rápido](README.md#quick-start). Abre `http://127.0.0.1:8787` después de compilar e iniciar el servidor local. No se necesitan credenciales AWS.

## Alcance de esta entrega

Se incluyen código fuente, configuración, pruebas, dashboard y documentación. Terraform se valida con proveedores simulados. No se desplegaron recursos AWS y la integración real sigue pendiente. La consola cloud ofrece lectura autenticada; postura cloud y ejecución real de remediaciones requieren desarrollo e integración adicionales.

[Arquitectura](docs/ARCHITECTURE.md) · [Estado](IMPLEMENTATION-STATUS.md) · [Verificación](VALIDATION.md) · [Seguridad](SECURITY.md)

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)
