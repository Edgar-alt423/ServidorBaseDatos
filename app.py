import os
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import sqlite3

# --- Configuración ---
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
DB_PATH = 'app_database.db'

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# --- Funciones de Ayuda ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Creación de la Base de Datos ---
def init_db():
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    conn = get_db_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS lugares (
                                                           id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                           imagen TEXT,
                                                           nombre TEXT NOT NULL,
                                                           salon TEXT,
                                                           descripcion TEXT,
                                                           latitud REAL NOT NULL,
                                                           longitud REAL NOT NULL
                    )''')
    conn.commit()
    conn.close()

# --- Rutas ---
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/lugares', methods=['GET'])
def get_lugares_all():
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM lugares').fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/lugares/<int:id>', methods=['GET'])
def get_lugar_by_id(id):
    conn = get_db_connection()
    row = conn.execute('SELECT * FROM lugares WHERE id = ?', (id,)).fetchone()
    conn.close()
    if row is None:
        return jsonify({'error': 'Lugar no encontrado'}), 404
    return jsonify(dict(row))

@app.route('/lugares', methods=['POST'])
def create_lugar():
    if 'imagen' not in request.files or 'nombre' not in request.form or 'latitud' not in request.form or 'longitud' not in request.form:
        return jsonify({'error': 'Faltan datos requeridos'}), 400

    file = request.files['imagen']
    nombre = request.form['nombre']
    salon = request.form.get('salon', '')
    descripcion = request.form.get('descripcion', '')
    latitud = float(request.form['latitud'])
    longitud = float(request.form['longitud'])

    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Archivo de imagen no válido'}), 400

    filename = secure_filename(file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    imagen_url = f"uploads/{filename}"

    conn = get_db_connection()
    cur = conn.execute(
        'INSERT INTO lugares (imagen, nombre, salon, descripcion, latitud, longitud) VALUES (?, ?, ?, ?, ?, ?)',
        (imagen_url, nombre, salon, descripcion, latitud, longitud)
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()

    return jsonify({'message': 'Lugar creado con éxito', 'id': new_id}), 201

# <-- ¡¡NUEVA RUTA PARA ACTUALIZAR!! -->
@app.route('/lugares/<int:id>', methods=['PUT'])
def actualizar_lugar(id):
    if 'nombre' not in request.form or 'salon' not in request.form or 'descripcion' not in request.form:
        return jsonify({'error': 'Faltan campos (nombre, salon, descripcion)'}), 400

    nombre = request.form['nombre']
    salon = request.form['salon']
    descripcion = request.form['descripcion']

    conn = get_db_connection()
    conn.execute(
        'UPDATE lugares SET nombre = ?, salon = ?, descripcion = ? WHERE id = ?',
        (nombre, salon, descripcion, id)
    )
    conn.commit()
    conn.close()

    return jsonify({'message': 'Lugar actualizado con éxito'})


@app.route('/lugares/<int:id>', methods=['DELETE'])
def delete_lugar(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM lugares WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Lugar eliminado'})


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
