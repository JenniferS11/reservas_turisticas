from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from models.bd import conectar
import mysql.connector
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os   
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = '202507'  
try: 
    conexion = conectar()
    print("Conexión exitosa a la base de datos.")
except Exception as e:
    print("Error al conectar a la base de datos:", e)
    conexion = None

# Decorador para proteger rutas administrativas
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión para acceder a esta página.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/islas-rosario')
def islas_rosario():
    return render_template('islas-rosario.html')

@app.route('/isla-tierra-bomba')
def isla_tierra_bomba():
    return render_template('isla-tierra-bomba.html')

@app.route('/tours_quilla-sama')
def tours_quilla_sama():
    return render_template('tours_quilla-sama.html')

@app.route('/tours-bahia')
def tours_bahia():
    return render_template('tours-bahia.html')

@app.route('/islas-baru')
def islas_baru():
    return render_template('islas-baru.html')

@app.route('/city-tours')
def city_tours():
    return render_template('city-tours.html')

# Rutas de autenticación
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        correo_electronico = request.form.get('correo_electronico')
        contrasena = request.form.get('contrasena')
        
        if not correo_electronico or not contrasena:
            flash('Por favor, completa todos los campos.', 'error')
            return render_template('login.html')
        
        try:
            conn = conectar()
            cursor = conn.cursor()
            
            # Buscar usuario en usuarios_admin
            query = "SELECT id, usuario, contrasena, nombre_completo, estado_admin FROM usuarios_admin WHERE usuario = %s"
            cursor.execute(query, (correo_electronico,))
            user = cursor.fetchone()
            
            if user and user[4] == 'activo':  # Verificar que el usuario esté activo
                # Verificar contraseña (sin hash por ahora)
                if user[2] == contrasena:
                    session['user_id'] = user[0]
                    session['username'] = user[1]
                    session['nombre_completo'] = user[3]
                    flash('Inicio de sesión exitoso.', 'success')
                    return redirect(url_for('admin_index'))
                else:
                    flash('Contraseña incorrecta.', 'error')
            else:
                flash('Usuario no encontrado o inactivo.', 'error')
            
            cursor.close()
            conn.close()
            
        except mysql.connector.Error as e:
            flash(f'Error de base de datos: {str(e)}', 'error')
        except Exception as e:
            flash(f'Error interno: {str(e)}', 'error')
    
    return render_template('login.html')

@app.route('/registro', methods=['POST'])
def registro():
    nombre_completo = request.form.get('nombre_completo')
    correo_electronico = request.form.get('correo_electronico')
    usuario = request.form.get('usuario')
    contrasena = request.form.get('contrasena')
    
    if not all([nombre_completo, correo_electronico, usuario, contrasena]):
        flash('Por favor, completa todos los campos.', 'error')
        return redirect(url_for('login'))
    
    try:
        conn = conectar()
        cursor = conn.cursor()
        
        # Verificar si el usuario ya existe
        cursor.execute("SELECT id FROM usuarios_admin WHERE usuario = %s", (usuario,))
        if cursor.fetchone():
            flash('El usuario ya existe.', 'error')
            return redirect(url_for('login'))
        
        # Insertar nuevo usuario (sin hash por ahora)
        query = "INSERT INTO usuarios_admin (usuario, contrasena, nombre_completo) VALUES (%s, %s, %s)"
        cursor.execute(query, (usuario, contrasena, nombre_completo))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        flash('Registro exitoso. Ahora puedes iniciar sesión.', 'success')
        return redirect(url_for('login'))
        
    except mysql.connector.Error as e:
        flash(f'Error de base de datos: {str(e)}', 'error')
        return redirect(url_for('login'))
    except Exception as e:
        flash(f'Error interno: {str(e)}', 'error')
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado sesión exitosamente.', 'success')
    return redirect(url_for('login'))

@app.route('/admin/reservas')
@login_required
def admin_reservas():
    return render_template('admin_reservas.html')

@app.route('/admin/tours')
@login_required
def admin_tours():
    return render_template('admin_tours.html')

@app.route('/admin')
@login_required
def admin_index():
    return render_template('admin_index.html')

@app.route('/admin/reportes')
@login_required
def admin_reportes():
    return render_template('admin_reportes.html')

@app.route('/admin/configuracion')
@login_required
def admin_configuracion():
    return render_template('admin_configuracion.html')

# Ruta para procesar reservas
@app.route('/procesar_reserva', methods=['POST'])
def procesar_reserva():
    try:
        # Obtener datos del formulario
        identificacion = request.form.get('id')
        nombres_completos = request.form.get('nombres_completos')
        correo_electronico = request.form.get('correo')
        telefono = request.form.get('telefono')
        fecha_inicio = request.form.get('fecha_inicio')
        fecha_fin = request.form.get('fecha_fin')
        destino = request.form.get('destino')
        numero_personas = request.form.get('tipo_tour')
        mensaje = request.form.get('mensaje')
        
        # Validar campos requeridos
        if not all([nombres_completos, correo_electronico, destino]):
            return jsonify({'success': False, 'message': 'Faltan campos requeridos'}), 400
        
        # Conectar a la base de datos
        conn = conectar()
        cursor = conn.cursor()
        
        # Insertar reserva en la base de datos
        query = """
            INSERT INTO reservas (identificacion, nombres_completos, correo_electronico, 
                                telefono, fecha_inicio, fecha_fin, destino, 
                                numero_personas, mensaje, estado_reserva)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pendiente')
        """
        
        cursor.execute(query, (
            identificacion, nombres_completos, correo_electronico,
            telefono, fecha_inicio, fecha_fin, destino,
            numero_personas, mensaje
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Reserva enviada con éxito'})
        
    except mysql.connector.Error as e:
        return jsonify({'success': False, 'message': f'Error de base de datos: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error interno: {str(e)}'}), 500

# Ruta para consultar reservas (para administración)
@app.route('/consultar_reservas')
def consultar_reservas():
    try:
        conn = conectar()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT id, identificacion, nombres_completos, correo_electronico, 
                   telefono, fecha_inicio, fecha_fin, destino, numero_personas, 
                   mensaje, estado_reserva, fecha_reserva
            FROM reservas 
            ORDER BY fecha_reserva DESC
        """)
        
        reservas = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'reservas': reservas})
        
    except mysql.connector.Error as e:
        return jsonify({'success': False, 'message': f'Error de base de datos: {str(e)}'}), 500
    except Exception as e:
         return jsonify({'success': False, 'message': f'Error interno: {str(e)}'}), 500

# Ruta para actualizar estado de reservas
@app.route('/actualizar_reserva', methods=['POST'])
def actualizar_reserva():
    try:
        reserva_id = request.form.get('id')
        nuevo_estado = request.form.get('estado')
        
        if not reserva_id or not nuevo_estado:
            return jsonify({'success': False, 'message': 'Faltan parámetros requeridos'}), 400
        
        if nuevo_estado not in ['pendiente', 'confirmada', 'cancelada']:
            return jsonify({'success': False, 'message': 'Estado no válido'}), 400
        
        conn = conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE reservas SET estado_reserva = %s WHERE id = %s",
            (nuevo_estado, reserva_id)
        )
        
        if cursor.rowcount == 0:
            return jsonify({'success': False, 'message': 'Reserva no encontrada'}), 404
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'message': f'Reserva {nuevo_estado} exitosamente'})
        
    except mysql.connector.Error as e:
        return jsonify({'success': False, 'message': f'Error de base de datos: {str(e)}'}), 500
    except Exception as e:
         return jsonify({'success': False, 'message': f'Error interno: {str(e)}'}), 500

# Rutas para gestión de tours
@app.route('/agregar_tour', methods=['POST'])
def agregar_tour():
    try:
        titulo = request.form['titulo']
        precio = request.form['precio']
        descripcion = request.form['descripcion']
        imagen = request.files.get('imagen')

        # Carpeta donde se guardarán las imágenes
        upload_folder = os.path.join(app.root_path, 'static', 'uploads')
        os.makedirs(upload_folder, exist_ok=True)

        imagen_url = None
        if imagen and imagen.filename != '':
            filename = secure_filename(imagen.filename)
            ruta = os.path.join(upload_folder, filename)
            imagen.save(ruta)
            imagen_url = url_for('static', filename=f'uploads/{filename}')


        # Guardar el tour en la base de datos
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tours (titulo, precio, descripcion, imagen, estado, fecha_creacion)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """, (titulo, precio, descripcion, imagen_url, 'activo'))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Tour agregado correctamente'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error al agregar el tour: {str(e)}'})

@app.route('/consultar_tours')
def consultar_tours():
    try:
        conn = conectar()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT id, titulo, descripcion, imagen, precio, estado, fecha_creacion
            FROM tours 
            ORDER BY fecha_creacion DESC
        """)
        
        tours = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'tours': tours})
        
    except mysql.connector.Error as e:
        return jsonify({'success': False, 'message': f'Error de base de datos: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error interno: {str(e)}'}), 500

@app.route('/actualizar_tour', methods=['POST'])
def actualizar_tour():
    try:
        tour_id = request.form.get('id')
        nuevo_estado = request.form.get('estado')
        
        if not tour_id or not nuevo_estado:
            return jsonify({'success': False, 'message': 'Faltan parámetros requeridos'}), 400
        
        if nuevo_estado not in ['activo', 'inactivo']:
            return jsonify({'success': False, 'message': 'Estado no válido'}), 400
        
        conn = conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE tours SET estado = %s WHERE id = %s",
            (nuevo_estado, tour_id)
        )
        
        if cursor.rowcount == 0:
            return jsonify({'success': False, 'message': 'Tour no encontrado'}), 404
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True, 'message': f'Tour {nuevo_estado} exitosamente'})
        
    except mysql.connector.Error as e:
        return jsonify({'success': False, 'message': f'Error de base de datos: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error interno: {str(e)}'}), 500

@app.route('/cerrar_conexion')
def cerrar_conexion():
    if conexion:
        from models.bd import cerrar_conexion
        cerrar_conexion(conexion)
    return "Conexión cerrada."

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
from flask import Flask
from models.bd import conectar
app = Flask(__name__)

try: 
    conexion = conectar()
    print("Conexión exitosa a la base de datos.")
except Exception as e:
    print("Error al conectar a la base de datos:", e)
    conexion = None
@app.route('/')
def index():
    return "Bienvenido a la aplicación de reservas turísticas"
@app.route('/cerrar_conexion')
def cerrar_conexion():
    if conexion:
        from models.bd import cerrar_conexion
        cerrar_conexion(conexion)
    return "Conexión cerrada."  
