import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify
import pandas as pd
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'xlsx', 'xls', 'csv'}
app.config['HISTORY_MAX_ITEMS'] = 200

# Crear directorio de uploads si no existe
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('templates', exist_ok=True)

# Archivo de historial
HISTORY_FILE = 'history.json'


def allowed_file(filename):
    """Verifica si el archivo tiene una extensión permitida"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def clean_value(value):
    """Limpia espacios en blanco y maneja valores nulos"""
    if pd.isna(value) or value is None:
        return None
    if isinstance(value, (int, float)):
        # Convertir a string y eliminar .0 de números enteros
        str_value = str(value).strip()
        # Si termina en .0, eliminarlo (solo si es un número entero)
        if str_value.endswith('.0') and '.' in str_value:
            # Verificar que no sea un número decimal real (ej: 123.05)
            try:
                float_val = float(value)
                if float_val == int(float_val):
                    return str(int(float_val))
            except (ValueError, OverflowError):
                pass
        return str_value
    return str(value).strip() if value else None


def load_history():
    """Carga el historial desde el archivo JSON"""
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    except Exception as e:
        print(f"Error al cargar historial: {str(e)}")
        return []


def save_history(entry):
    """Guarda una nueva entrada en el historial"""
    try:
        history = load_history()
        history.append(entry)
        # Mantener tamaño del historial acotado
        max_items = int(app.config.get('HISTORY_MAX_ITEMS', 200))
        if max_items > 0 and len(history) > max_items:
            history = history[-max_items:]
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Error al guardar historial: {str(e)}")
        return False


def read_file(file_path):
    """Lee un archivo Excel o CSV y retorna un DataFrame"""
    try:
        if file_path.endswith('.csv'):
            # Intentar diferentes encodings comunes
            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
            df = None
            for encoding in encodings:
                try:
                    # Leer todo como texto: así no se pierden ceros a la izquierda
                    # ni dígitos de identificadores largos (ej. CLABE de 18 dígitos)
                    df = pd.read_csv(file_path, encoding=encoding, dtype=str)
                    break
                except UnicodeDecodeError:
                    continue
            if df is None:
                raise ValueError("No se pudo leer el archivo CSV con ningún encoding común")
        else:
            df = pd.read_excel(file_path, engine='openpyxl')
        
        return df
    except Exception as e:
        print(f"Error al leer archivo: {str(e)}")
        raise


def reconcile_data(df):
    """Realiza la conciliación entre las columnas CEN y MIDAS"""
    try:
        # Verificar que existan las columnas requeridas
        required_columns = ['CEN', 'MIDAS']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise ValueError(f"Columnas faltantes: {', '.join(missing_columns)}")
        
        # Limpiar y procesar datos
        cen_values = df['CEN'].apply(clean_value).dropna().unique().tolist()
        midas_values = df['MIDAS'].apply(clean_value).dropna().unique().tolist()
        
        # Convertir a sets para comparación eficiente
        cen_set = set(cen_values)
        midas_set = set(midas_values)
        
        # Encontrar coincidencias
        matches = sorted(list(cen_set & midas_set))
        
        # Encontrar diferencias
        cen_not_in_midas = sorted(list(cen_set - midas_set))
        midas_not_in_cen = sorted(list(midas_set - cen_set))
        
        return {
            'matches': matches,
            'cen_not_in_midas': cen_not_in_midas,
            'midas_not_in_cen': midas_not_in_cen,
            'total_cen': len(cen_values),
            'total_midas': len(midas_values),
            'total_matches': len(matches)
        }
    except Exception as e:
        print(f"Error en conciliación: {str(e)}")
        raise


@app.route('/')
def index():
    """Página principal"""
    try:
        history = load_history()
        # Ordenar historial por fecha descendente (más reciente primero)
        history.sort(key=lambda x: x.get('fecha', ''), reverse=True)
        return render_template('index.html', history=history)
    except Exception as e:
        print(f"Error al cargar página principal: {str(e)}")
        return render_template('index.html', history=[])


@app.route('/upload', methods=['POST'])
def upload_file():
    """Endpoint para procesar la carga de archivos"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No se proporcionó ningún archivo'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No se seleccionó ningún archivo'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Tipo de archivo no permitido. Use .xlsx, .xls o .csv'}), 400
        
        # Guardar archivo temporalmente
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            # Leer archivo
            df = read_file(file_path)
            
            # Realizar conciliación
            results = reconcile_data(df)
            
            # Guardar en historial
            history_entry = {
                'fecha': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'nombre_archivo': filename,
                'total_registros_cen': results['total_cen'],
                'total_registros_midas': results['total_midas'],
                'coincidencias': results['total_matches'],
                'diferencias': len(results['cen_not_in_midas']) + len(results['midas_not_in_cen']),
                # Detalle para poder re-visualizar el análisis desde el historial
                'detalle': {
                    'matches': results['matches'],
                    'cen_not_in_midas': results['cen_not_in_midas'],
                    'midas_not_in_cen': results['midas_not_in_cen'],
                    'total_cen': results['total_cen'],
                    'total_midas': results['total_midas'],
                    'total_matches': results['total_matches'],
                }
            }
            
            save_history(history_entry)
            
            # Eliminar archivo temporal
            os.remove(file_path)
            
            return jsonify({
                'success': True,
                'results': results,
                'history_entry': history_entry
            })
            
        except ValueError as e:
            # Error de formato o columnas faltantes
            os.remove(file_path)
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            # Otros errores
            if os.path.exists(file_path):
                os.remove(file_path)
            print(f"Error al procesar archivo: {str(e)}")
            return jsonify({'error': 'Error al procesar el archivo. Verifique el formato y las columnas requeridas.'}), 500
            
    except Exception as e:
        print(f"Error en upload_file: {str(e)}")
        return jsonify({'error': 'Error inesperado al procesar la solicitud'}), 500


@app.route('/history', methods=['GET'])
def get_history():
    """Endpoint para obtener el historial"""
    try:
        history = load_history()
        history.sort(key=lambda x: x.get('fecha', ''), reverse=True)
        return jsonify({'history': history})
    except Exception as e:
        print(f"Error al obtener historial: {str(e)}")
        return jsonify({'history': []})


@app.route('/history/<int:index>', methods=['GET'])
def get_history_item(index: int):
    """Obtiene un elemento del historial por índice (según el orden actual: más reciente primero)."""
    try:
        history = load_history()
        history.sort(key=lambda x: x.get('fecha', ''), reverse=True)
        if index < 0 or index >= len(history):
            return jsonify({'error': 'Registro de historial no encontrado'}), 404
        return jsonify({'item': history[index]})
    except Exception as e:
        print(f"Error al obtener item de historial: {str(e)}")
        return jsonify({'error': 'Error al obtener el registro del historial'}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

