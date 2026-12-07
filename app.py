from flask import Flask, flash, render_template, request, redirect, url_for
from database import get_db_connection, init_db
import sqlite3
import re
from urllib.parse import quote

app = Flask(__name__)

# Inicializa las tablas apenas arranca la aplicación
init_db()

def normalizar_whatsapp_ar(telefono):
    if not telefono:
        return ""
    digitos = re.sub(r"\D", "", str(telefono))
    if not digitos:
        return ""
    if digitos.startswith("549"):
        return digitos
    if digitos.startswith("54"):
        return "549" + digitos[2:]
    # Quita un 0 inicial si lo cargaron con 0
    digitos = digitos.lstrip("0")
    return "549" + digitos


@app.context_processor
def utilidades_plantilla():
    return {
        "wa_numero": normalizar_whatsapp_ar,
        "url_encode": quote,
    }


@app.route("/agregar_cliente", methods=["POST"])
def agregar_cliente():
    nombre = request.form.get("nombre")
    rubro = request.form.get("rubro")
    localidad = request.form.get("localidad")
    telefono = request.form.get("telefono")
    email = request.form.get("email")
    transporte = request.form.get("transporte")
    condicion_pago = request.form.get("condicion_pago")
    origen_bd = (request.form.get("origen_bd") or "").strip() or None

    if nombre:
        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO clientes (
                nombre, rubro, localidad, telefono, email, transporte, condicion_pago, origen_bd
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (nombre, rubro, localidad, telefono, email, transporte, condicion_pago, origen_bd),
        )
        conn.commit()
        conn.close()

    return redirect(url_for("index"))


@app.route("/")
def index():
    conn = get_db_connection()
    clientes = conn.execute("SELECT * FROM clientes ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", clientes=clientes)


@app.route("/productos")
def productos():
    conn = get_db_connection()
    filas = conn.execute("SELECT * FROM productos ORDER BY id DESC").fetchall()
    conn.close()

    lista_productos = []
    for p in filas:
        costo = p["costo"] or 0.0
        precio = p["precio_venta"] or 0.0
        ganancia = precio - costo
        margen = (ganancia / precio * 100) if precio > 0 else 0.0
        lista_productos.append(
            {
                "id": p["id"],
                "codigo": p["codigo"],
                "nombre": p["nombre"],
                "marca": p["marca"],
                "proveedor": p["proveedor"],
                "costo": costo,
                "precio_venta": precio,
                "stock": p["stock"],
                "ganancia": ganancia,
                "margen": margen,
            }
        )

    return render_template("productos.html", productos=lista_productos)


@app.route("/agregar_producto", methods=["POST"])
def agregar_producto():
    codigo = request.form.get("codigo") or None
    nombre = request.form.get("nombre")
    marca = request.form.get("marca")
    proveedor = request.form.get("proveedor")
    costo = float(request.form.get("costo") or 0)
    precio_venta = float(request.form.get("precio_venta") or 0)
    stock = int(request.form.get("stock") or 0)

    if nombre:
        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO productos (codigo, nombre, marca, proveedor, costo, precio_venta, stock)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (codigo, nombre, marca, proveedor, costo, precio_venta, stock),
        )
        conn.commit()
        conn.close()

    return redirect(url_for("productos"))

@app.route("/pedido/<int:pedido_id>/etiqueta")
def etiqueta_pedido(pedido_id):
    conn = get_db_connection()
    pedido = conn.execute(
        """
        SELECT
            p.id,
            p.observaciones,
            c.transporte AS transporte,
            c.nombre AS cliente_nombre,
            c.domicilio AS cliente_domicilio,
            c.localidad AS cliente_localidad
        FROM pedidos p
        JOIN clientes c ON p.cliente_id = c.id
        WHERE p.id = ?
        """,
        (pedido_id,),
    ).fetchone()
    conn.close()

    if not pedido:
        return redirect(url_for("pedidos"))

    bultos = request.args.get("bultos", default=1, type=int) or 1
    if bultos < 1:
        bultos = 1
    if bultos > 50:
        bultos = 50

    return render_template("etiqueta_pedido.html", pedido=pedido, bultos=bultos)

@app.route("/editar_cliente/<int:id>", methods=["GET", "POST"])
def editar_cliente(id):
    conn = get_db_connection()
    if request.method == "POST":
        nombre = (request.form.get("nombre") or "").strip()
        rubro = (request.form.get("rubro") or "").strip() or None
        domicilio = (request.form.get("domicilio") or "").strip() or None
        localidad = (request.form.get("localidad") or "").strip() or None
        telefono = (request.form.get("telefono") or "").strip() or None
        email = (request.form.get("email") or "").strip() or None
        transporte = (request.form.get("transporte") or "").strip() or None
        condicion_pago = (request.form.get("condicion_pago") or "").strip() or "Contado"
        origen_bd = (request.form.get("origen_bd") or "").strip() or None

        if nombre:
            conn.execute(
                """
                UPDATE clientes
                SET nombre = ?, rubro = ?, domicilio = ?, localidad = ?, telefono = ?, email = ?, transporte = ?, condicion_pago = ?, origen_bd = ?
                WHERE id = ?
                """,
                (
                    nombre,
                    rubro,
                    domicilio,
                    localidad,
                    telefono,
                    email,
                    transporte,
                    condicion_pago,
                    origen_bd,
                    id,
                ),
            )
            conn.commit()
        conn.close()
        return redirect(url_for("index"))

    cliente = conn.execute("SELECT * FROM clientes WHERE id = ?", (id,)).fetchone()
    conn.close()
    if not cliente:
        return redirect(url_for("index"))
    return render_template("editar_cliente.html", cliente=cliente)


@app.route("/borrar_cliente/<int:id>", methods=["POST"])
def borrar_cliente(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM clientes WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/editar_producto/<int:id>", methods=["GET", "POST"])
def editar_producto(id):
    conn = get_db_connection()
    if request.method == "POST":
        codigo = request.form.get("codigo") or None
        nombre = request.form.get("nombre")
        marca = request.form.get("marca")
        proveedor = request.form.get("proveedor")
        costo = float(request.form.get("costo") or 0)
        precio_venta = float(request.form.get("precio_venta") or 0)
        stock = int(request.form.get("stock") or 0)

        if nombre:
            conn.execute(
                """
                UPDATE productos
                SET codigo = ?, nombre = ?, marca = ?, proveedor = ?, costo = ?, precio_venta = ?, stock = ?
                WHERE id = ?
                """,
                (codigo, nombre, marca, proveedor, costo, precio_venta, stock, id),
            )
            conn.commit()
        conn.close()
        return redirect(url_for("productos"))

    producto = conn.execute("SELECT * FROM productos WHERE id = ?", (id,)).fetchone()
    conn.close()
    if not producto:
        return redirect(url_for("productos"))
    return render_template("editar_producto.html", producto=producto)


@app.route("/borrar_producto/<int:id>", methods=["POST"])
def borrar_producto(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM productos WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("productos"))


@app.route("/pedidos")
def pedidos():
    conn = get_db_connection()
    cursor = conn.cursor()

    clientes = cursor.execute("""
        SELECT id, nombre, localidad, transporte, condicion_pago
        FROM clientes
        ORDER BY nombre ASC
    """).fetchall()

    productos = cursor.execute("""
        SELECT id, codigo, nombre, marca, precio_venta, stock
        FROM productos
        ORDER BY nombre ASC
    """).fetchall()

    lista_pedidos = cursor.execute("""
        SELECT p.id, p.fecha, p.estado, p.total, p.observaciones,
        c.nombre AS cliente_nombre, c.localidad, c.transporte, c.condicion_pago
        FROM pedidos p
        JOIN clientes c ON p.cliente_id = c.id
        ORDER BY p.id DESC
    """).fetchall()

    conn.close()
    return render_template(
        "pedidos.html",
        clientes=clientes,
        productos=productos,
        pedidos=lista_pedidos,
    )


@app.route("/agregar_pedido", methods=["POST"])
def agregar_pedido():
    cliente_id = request.form.get("cliente_id")
    observaciones = request.form.get("observaciones", "").strip()
    producto_ids = request.form.getlist("producto_id[]")
    cantidades = request.form.getlist("cantidad[]")
    precios = request.form.getlist("precio_unitario[]")

    if not cliente_id:
        return redirect(url_for("pedidos"))

    items = []
    total = 0.0

    for prod_id, cant, precio in zip(producto_ids, cantidades, precios):
        if not prod_id or not cant or not precio:
            continue
        cant_int = int(cant)
        precio_float = float(precio)
        if cant_int > 0 and precio_float >= 0:
            subtotal = round(cant_int * precio_float, 2)
            total = round(total + subtotal, 2)
            items.append((int(prod_id), cant_int, precio_float, subtotal))

    if not items:
        return redirect(url_for("pedidos"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO pedidos (cliente_id, estado, total, observaciones)
        VALUES (?, 'Pendiente', ?, ?)
    """,
        (int(cliente_id), total, observaciones),
    )
    pedido_id = cursor.lastrowid

    for prod_id, cant_int, precio_float, subtotal in items:
        cursor.execute(
            """
            INSERT INTO pedido_detalle (pedido_id, producto_id, cantidad, precio_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?)
        """,
            (pedido_id, prod_id, cant_int, precio_float, subtotal),
        )

    conn.commit()
    conn.close()
    return redirect(url_for("pedidos"))

@app.route("/pedidos/<int:pedido_id>/estado", methods=["POST"])
def cambiar_estado_pedido(pedido_id):
    nuevo_estado = request.form.get("estado", "").strip()
    estados_validos = {"Pendiente", "Preparado", "Despachado", "Entregado", "Cancelado"}
    if nuevo_estado in estados_validos:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE pedidos SET estado = ? WHERE id = ?",
            (nuevo_estado, pedido_id),
        )
        conn.commit()
        conn.close()
    return redirect(url_for("pedidos"))


@app.route("/pedidos/<int:pedido_id>/eliminar", methods=["POST"])
def eliminar_pedido(pedido_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM pedido_detalle WHERE pedido_id = ?", (pedido_id,))
    cursor.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("pedidos"))

@app.route("/pedidos/<int:pedido_id>/editar", methods=["GET"])
def editar_pedido(pedido_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    pedido = cursor.execute(
        "SELECT * FROM pedidos WHERE id = ?", (pedido_id,)
    ).fetchone()

    if not pedido:
        conn.close()
        return redirect(url_for("pedidos"))

    detalles = cursor.execute(
        """
        SELECT d.*, p.nombre AS producto_nombre, p.codigo AS producto_codigo, p.marca AS producto_marca
        FROM pedido_detalle d
        JOIN productos p ON d.producto_id = p.id
        WHERE d.pedido_id = ?
        ORDER BY d.id ASC
        """,
        (pedido_id,),
    ).fetchall()

    clientes = cursor.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
    productos = cursor.execute("SELECT * FROM productos ORDER BY nombre").fetchall()
    conn.close()

    return render_template(
        "editar_pedido.html",
        pedido=pedido,
        detalles=detalles,
        clientes=clientes,
        productos=productos,
    )


@app.route("/pedidos/<int:pedido_id>/editar", methods=["POST"])
def guardar_edicion_pedido(pedido_id):
    cliente_id = request.form.get("cliente_id")
    observaciones = request.form.get("observaciones", "").strip()
    producto_ids = request.form.getlist("producto_id[]")
    cantidades = request.form.getlist("cantidad[]")
    precios = request.form.getlist("precio_unitario[]")

    if not cliente_id:
        return redirect(url_for("editar_pedido", pedido_id=pedido_id))

    items = []
    total = 0.0

    for prod_id, cant, precio in zip(producto_ids, cantidades, precios):
        if not prod_id or not cant or not precio:
            continue
        cant_int = int(cant)
        precio_float = float(precio)
        if cant_int > 0 and precio_float >= 0:
            subtotal = round(cant_int * precio_float, 2)
            total = round(total + subtotal, 2)
            items.append((int(prod_id), cant_int, precio_float, subtotal))

    if not items:
        return redirect(url_for("editar_pedido", pedido_id=pedido_id))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE pedidos
        SET cliente_id = ?, total = ?, observaciones = ?
        WHERE id = ?
        """,
        (int(cliente_id), total, observaciones, pedido_id),
    )

    cursor.execute("DELETE FROM pedido_detalle WHERE pedido_id = ?", (pedido_id,))

    for prod_id, cant_int, precio_float, subtotal in items:
        cursor.execute(
            """
            INSERT INTO pedido_detalle (pedido_id, producto_id, cantidad, precio_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?)
            """,
            (pedido_id, prod_id, cant_int, precio_float, subtotal),
        )

    conn.commit()
    conn.close()
    return redirect(url_for("pedidos"))


if __name__ == "__main__":
    # host='0.0.0.0' permite verlo incluso desde tu celular si estás en el mismo Wi-Fi
    app.run(debug=True, host="0.0.0.0", port=5000)
