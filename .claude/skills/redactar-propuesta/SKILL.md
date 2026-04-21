---
name: redactar-propuesta
description: Redactar una propuesta comercial profesional para un cliente de Lucas (consultoría Data Engineer) a partir de una transcripción, brief o notas sueltas, y generarla como PDF listo para enviar. Usar cuando Lucas pegue/adjunte una transcripción de reunión con cliente, un brief, notas de una llamada, o pida explícitamente "redacta una propuesta" / "ármame la propuesta".
---

# Redactar propuesta en PDF

## Cuándo invocar este skill

Activarlo cuando Lucas:
- Pegue una transcripción de reunión con un potencial cliente
- Pase notas sueltas de una llamada o brief
- Diga "redacta una propuesta para X" / "ármame la propuesta de Y"
- Pida convertir un borrador en PDF con formato profesional

## Insumos esperados

Idealmente la transcripción o brief contiene:
- Cliente (nombre de la empresa, contacto)
- Problema / necesidad que plantean
- Alcance aproximado
- Tecnologías involucradas
- Plazos y presupuesto (si los mencionaron)

Si la transcripción está en un archivo, buscarla primero en `Agente personal/transcripciones/`.

## Proceso

### 1. Leer y entender el insumo
Lee la transcripción completa. Identifica:
- **Cliente:** empresa + persona(s) de contacto
- **Contexto:** situación actual, por qué buscan ayuda ahora
- **Problema:** qué dolor concreto tienen
- **Alcance solicitado:** qué esperan que Lucas haga
- **Restricciones:** tecnologías, cloud, timeline, presupuesto, equipo interno
- **Criterios de éxito:** cómo medirán que la propuesta funcionó

### 2. Detectar huecos críticos
Si **falta información crítica** (cualquiera de estos), pídele a Lucas que la complete antes de generar:
- Nombre del cliente / empresa
- Email o contacto destinatario
- Pricing (si Lucas no lo dijo, pregúntale cómo cotizar: fixed-price, T&M, retainer, rangos)
- Timeline objetivo

**No inventes pricing, plazos, ni datos de contacto.** Es mejor preguntar una vez que mandar una propuesta con datos inventados.

### 3. Estructurar la propuesta
Arma mentalmente estas secciones (el PDF las renderiza desde un JSON):

1. **Portada** — cliente, proyecto, fecha, autor
2. **Resumen ejecutivo** — 3–5 líneas que resuman qué y por qué
3. **Contexto y problema** — lo que entendiste de la situación del cliente
4. **Objetivos** — qué se va a lograr (bullets accionables, medibles)
5. **Alcance / entregables** — qué incluye y qué NO incluye (explicitar out-of-scope)
6. **Enfoque técnico** — cómo vas a abordarlo; stack sugerido; fases
7. **Plan y timeline** — fases con duración estimada
8. **Inversión** — pricing + condiciones de pago
9. **Supuestos y condiciones** — qué asumes (accesos, disponibilidad del equipo cliente, etc.)
10. **Próximos pasos** — qué tiene que pasar para arrancar

### 4. Voz y tono
- **Español de España**, profesional pero directo. 
- Técnicamente preciso. Si el cliente usa jerga (Snowflake, dbt, Airflow, Databricks, etc.), úsala bien.
- Sin bullshit corporativo ("sinergias", "valor agregado", "end-to-end" vacío).
- Frases cortas. Activa, no pasiva.
- Bullets > párrafos largos cuando hay enumeraciones.

### 5. Construir el JSON de entrada
Arma el JSON siguiendo exactamente la estructura de `ejemplo_propuesta.json` en esta misma carpeta. Guárdalo en:

```
Agente personal/propuestas/<slug>.json
```

donde `<slug>` es `YYYY-MM-DD_<cliente-slug>_propuesta` (ej: `2026-04-21_acme-corp_propuesta`).

### 6. Generar el PDF
Ejecuta el script:

```bash
python3 .claude/skills/redactar-propuesta/generar_pdf.py \
  --input "Agente personal/propuestas/<slug>.json" \
  --output "Agente personal/propuestas/<slug>.pdf"
```

El PDF se genera en la misma carpeta con el mismo slug + `.pdf`.

### 7. Revisar y reportar
Después de generar:
- Confírmale a Lucas dónde quedó el PDF (ruta relativa clickable).
- Resume en 2–3 líneas qué contiene y qué supuestos tomaste.
- Ofrece iterar: "¿quieres que ajuste el pricing / alcance / enfoque?"

## Estructura del JSON

Ver `ejemplo_propuesta.json` en esta carpeta para el esquema completo. Los campos obligatorios son:

- `cliente.empresa`
- `cliente.contacto`
- `proyecto.titulo`
- `proyecto.fecha` (formato ISO: `YYYY-MM-DD`)
- `resumen_ejecutivo`
- `contexto`
- `objetivos` (array de strings)
- `alcance.incluye` (array)
- `alcance.no_incluye` (array)
- `enfoque` (array de fases, cada una con `titulo` y `descripcion`)
- `timeline` (array de fases con `fase`, `duracion`, `entregable`)
- `inversion.modalidad` (`fixed_price` | `tym` | `retainer`)
- `inversion.monto` (string con formato legible, ej: "USD 12.500 + IVA")
- `inversion.condiciones` (string)
- `supuestos` (array de strings)
- `proximos_pasos` (array de strings)

Campos opcionales: `cliente.email`, `proyecto.ref` (ID interno), `notas`.
