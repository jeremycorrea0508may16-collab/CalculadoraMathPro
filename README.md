# CalculadoraMathPro — versión web

Aplicación web adaptable a PC, tabletas y móviles. Incluye únicamente límites y derivadas.

## Requisitos
- Python 3.11 o 3.12 recomendado.
- Navegador moderno.
- Internet para cargar MathLive, MathJax y Tesseract.js desde CDN. La cámara requiere localhost o HTTPS y permiso del navegador.

## Instalar y ejecutar en Windows
1. Extrae el ZIP.
2. Abre una terminal dentro de la carpeta `CalculadoraMathPro_Web`.
3. Ejecuta:

```bat
py -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python server.py
```

4. En la PC abre `http://localhost:8765`.
5. En un móvil conectado a la misma red Wi-Fi, abre `http://IP-LOCAL-DE-LA-PC:8765`. Para acceder desde el móvil, permite el puerto 8765 en el firewall de Windows si lo solicita.

## Instalar como aplicación
Desde un navegador compatible, abre la web y usa la opción del navegador «Instalar aplicación» o «Añadir a pantalla de inicio». Para una instalación PWA completa en producción se recomienda publicar el sitio con HTTPS.

## Corrección de entrada matemática
- La conversión de LaTeX del editor ahora procesa fracciones y raíces con grupos anidados, por ejemplo `\\frac{\\sqrt{x+2}-2}{\\sqrt{2x+5}-3}`.
- Se actualizó la caché de la aplicación para que el navegador cargue esta versión corregida.

## Alcance y limitaciones de esta versión
- Calcula derivadas de orden 1 a 10 y límites laterales o bilaterales.
- Identifica y explica las reglas de constante, factor constante, potencia, suma/resta, producto, cociente y cadena.
- Incluye funciones trigonométricas e inversas, exponenciales, logarítmicas, hiperbólicas e hiperbólicas inversas.
- Admite derivación implícita cuando se ingresa una relación con `x` e `y`, interpretada como `F(x,y)=0`.
- Intenta aplicar L'Hôpital en indeterminaciones compatibles.
- Los pasos explican las reglas detectadas y muestran el cálculo simbólico; no constituyen todavía una demostración línea por línea de cada transformación algebraica.
- El OCR usa Tesseract general, no un modelo especializado en escritura matemática. Revisa siempre la expresión reconocida.
- Incluye el logotipo de ESPE proporcionado para este proyecto.

## Iniciar en otra máquina
El servidor debe estar ejecutándose en la PC anfitriona. Los móviles acceden usando la IP local de esa PC. No es un servicio público en Internet por defecto.
