# Sistema de Conciliación de Datos

Sistema web completo desarrollado en Flask para la conciliación de datos entre dos columnas (CEN y MIDAS) de archivos Excel o CSV.

## Características

- ✅ Carga de archivos Excel (.xlsx, .xls) y CSV
- ✅ Comparación automática entre columnas CEN y MIDAS
- ✅ Identificación de coincidencias y diferencias
- ✅ Interfaz moderna con drag & drop
- ✅ Historial persistente de conciliaciones
- ✅ Manejo robusto de errores

## Requisitos

- Python 3.8 o superior
- pip (gestor de paquetes de Python)

## Instalación

1. Clona o descarga este proyecto

2. Instala las dependencias:
```bash
pip3 install -r requirements.txt
```

**Nota para macOS:** Si `pip` no está disponible, usa `pip3` en su lugar.

## Uso

1. Ejecuta la aplicación:
```bash
python3 app.py
```

**Nota para macOS:** Usa `python3` en lugar de `python`.

2. Abre tu navegador y ve a:
```
http://localhost:5000
```

3. Sube un archivo Excel o CSV que contenga las columnas "CEN" y "MIDAS"

4. Visualiza los resultados de la conciliación:
   - Registros iguales (coincidencias)
   - Valores en CEN que no están en MIDAS
   - Valores en MIDAS que no están en CEN

5. Revisa el historial de conciliaciones en el panel lateral

## Estructura del Proyecto

```
conciliacion_datos/
├── app.py                 # Servidor Flask y lógica de negocio
├── templates/
│   └── index.html         # Interfaz de usuario
├── uploads/               # Directorio temporal para archivos (se crea automáticamente)
├── history.json           # Historial de conciliaciones (se genera automáticamente)
├── requirements.txt       # Dependencias del proyecto
└── README.md             # Este archivo
```

## Formato de Archivo Requerido

El archivo debe contener obligatoriamente dos columnas con estos nombres exactos:
- **CEN**: Columna con los valores a comparar
- **MIDAS**: Columna con los valores a comparar

Ejemplo de estructura:
```
CEN     | MIDAS
--------|--------
12345   | 12345
67890   | 11111
11111   | 99999
```

## Funcionalidades Técnicas

- **Limpieza de datos**: Elimina espacios en blanco y maneja valores nulos
- **Múltiples encodings**: Soporta diferentes codificaciones para archivos CSV
- **Validación**: Verifica que las columnas requeridas existan
- **Persistencia**: Guarda automáticamente el historial en formato JSON
- **Seguridad**: Valida tipos de archivo y sanitiza nombres de archivo

## Notas

- Los archivos subidos se procesan temporalmente y se eliminan después del procesamiento
- El historial se guarda en `history.json` en el directorio raíz del proyecto
- La aplicación está configurada para ejecutarse en modo debug (desarrollo)

