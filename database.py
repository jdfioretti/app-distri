import sqlite3

DB_NAME = "distri.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Tabla de Clientes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            rubro TEXT,
            domicilio TEXT,
            localidad TEXT,
            telefono TEXT,
            email TEXT,
            transporte TEXT,
            condicion_pago TEXT DEFAULT 'Contado',
            origen_bd TEXT
        )
    """)
    
    # Agrega origen_bd si la tabla ya existía sin esa columna
    cursor.execute("PRAGMA table_info(clientes)")
    columnas = [col[1] for col in cursor.fetchall()]
    if "origen_bd" not in columnas:
        cursor.execute("ALTER TABLE clientes ADD COLUMN origen_bd TEXT")
    if "domicilio" not in columnas:
        cursor.execute("ALTER TABLE clientes ADD COLUMN domicilio TEXT")

    # 2. Tabla de Productos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            nombre TEXT NOT NULL,
            marca TEXT,
            proveedor TEXT,
            costo REAL DEFAULT 0,
            precio_venta REAL NOT NULL,
            stock INTEGER DEFAULT 0
        )
    """)

    # 3. Tabla de Pedidos / Ventas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            cliente_id INTEGER NOT NULL,
            estado TEXT DEFAULT 'Pendiente',
            total REAL DEFAULT 0,
            notas TEXT,
            FOREIGN KEY (cliente_id) REFERENCES clientes (id)
        )
    """)

    # 4. Tabla de Detalle del Pedido
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pedido_detalle (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos (id),
            FOREIGN KEY (producto_id) REFERENCES productos (id)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Base de datos 'distri.db' inicializada correctamente.")
