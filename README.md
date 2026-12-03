# A11yBogotá 3.0

Prueba de concepto académica de prediagnóstico de accesibilidad digital en documentos HTML. Funciona localmente con HTML, CSS y JavaScript nativos; no necesita servidor ni dependencias para el uso básico.

## Uso
1. Abre `index.html` en Chrome o Edge (también puede servirse como sitio estático).
2. Carga el ejemplo con barreras o corregido, o pega HTML sintético.
3. Analiza hasta tres escenarios, filtra alertas y exporta la matriz CSV.
4. Opcionalmente conserva resultados localmente en el navegador; reinicia para borrarlos. No introduzcas datos personales o credenciales.

## Alcance
Nueve reglas orientativas: idioma, título, alt, enlaces, campos, h1, botones, marcos y duplicidad de IDs. Las prioridades alta/media son sugerencias fijas, no una medición validada de gravedad. El motor no audita URLs reales, contraste, navegación, tecnologías de asistencia ni conformidad integral WCAG. No guarda el HTML fuente; los nombres y resultados pueden quedar en almacenamiento local si se activa la opción. Sin API ni base de datos.

## Validación reproducible
Python 3.10+:

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python pruebas.py
```

La ejecución registrada en `evidencias/` contiene 12 principales, 14 complementarias y 14 de ampliación aprobadas. Debido a restricciones del entorno, se utilizó Chromium con inyección de HTML y doble de almacenamiento para tres pruebas. Para reproducir ese modo: `A11Y_STORAGE_DOUBLE=1 python pruebas.py` (Bash); en PowerShell: `$env:A11Y_STORAGE_DOUBLE='1'; python pruebas.py`. El modo predeterminado abre el archivo directamente y usa almacenamiento nativo; debe verificarse en el navegador de destino. Las pruebas se limitan a casos sintéticos. El CSV experimental contiene tres casos corregidos, mientras que el de demostración contiene uno con barreras y dos corregidos.

## Estructura
- `index.html`: interfaz y motor.
- `pruebas.py`: batería automatizada.
- `requirements.txt`: dependencia de las pruebas.
- `evidencias/`: resultados sintéticos y registro técnico.
- `docs/arquitectura.md`: diseño y limitaciones.
