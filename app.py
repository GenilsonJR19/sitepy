from http import cookies
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
import mimetypes


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"
SECRET = "change-this-secret-for-production"
HOST = "127.0.0.1"
PORT = 8000


CATEGORIES = {
    "clothes": "Roupas",
    "shoes": "Sapatos",
    "jewelry": "Acessórios",
    "perfumes": "Perfumes",
}


PRODUCTS = [


    {
        "name": "Blusa Clementine",
        "category": "clothes",
        "price": 129.00,
        "stock": 14,
        "image": "/static/Imagens/Blusa1.png",
        "description": "Blusa confortável e elegante para o dia a dia.",
    },
    {
        "name": "Conjunto de Vestidos Clementine",
        "category": "clothes",
        "price": 1000.00,
        "stock": 30,
        "image": "/static/Imagens/Vestido.png",
        "description": "Vestido confortável e elegante para o dia a dia.",
    },
    {
        "name": "Conjunto de Calças Clementine",
        "category": "clothes",
        "price": 400.00,
        "stock": 14,
        "image": "/static/Imagens/Calsas.png",
        "description": "Blusa confortável e elegante para o dia a dia.",
    },

    {
        "name": "Basqueteira Clementine ",
        "category": "shoes",
        "price": 600.00,
        "stock": 20,
        "image": "/static/Imagens/Sapato2.png",
        "description": "Basqueteira confortável e elegante para o dia a dia.",
    },
    {
        "name": "Sapatenis Clementine",
        "category": "shoes",
        "price": 300.00,
        "stock": 4,
        "image": "/static/Imagens/Sapato3.png",
        "description": "Sapatenis confortável e elegante para o dia a dia.",
    },

    {
        "name": "Casaco Clementine",
        "category": "clothes",
        "price": 168.00,
        "stock": 8,
        "image": "/static/Imagens/Casaco.png",
        "description": "Casaco confortável perfeito para o dia a dia.",
    },
    {
        "name": "Sandalia Clementine",
        "category": "shoes",
        "price": 450.00,
        "stock": 22,
        "image": "/static/Imagens/Sandalia.png",
        "description": "Sandalia confortável perfeita para o dia a dia.",
    },
    {
        "name": "Sapatos Clementine young",
        "category": "shoes",
        "price": 144.00,
        "stock": 11,
        "image": "/static/Imagens/Sapato1.png",
        "description": "Sapatos confortáveis para o dia a dia.",
    },
    {
        "name": " Anel Clementine",
        "category": "jewelry",
        "price": 74.00,
        "stock": 18,
        "image": "/static/Imagens/Anel.png",
        "description": "Anel perfeito para um dedo delicado.",
    },
    {
        "name": "Colar Clementine",
        "category": "jewelry",
        "price": 58.00,
        "stock": 20,
        "image": "/static/Imagens/Colar.png",
        "description": "Colar perfeito para um estilo refinado.",
    },
    {
        "name": "Conjuto de Joias Clementine",
        "category": "jewelry",
        "price": 200.00,
        "stock": 18,
        "image": "/static/Imagens/Conjunto.png",
        "description": "Conjunto de joias confortável e elegante para o dia a dia.",
    },
    {
        "name": "Brincos Clementine",
        "category": "jewelry",
        "price": 80.00,
        "stock": 6,
        "image": "/static/Imagens/Brincos.png",
        "description": "Brincos confortáveis e elegantes para o dia a dia.",
    },


    {
        "name": "Clementaine Perfume",
        "category": "perfumes",
        "price": 200.00,
        "stock": 12,
        "image": "/static/Imagens/Perfume1.png",
        "description": "Um perfume citrico e fresco, perfeito para o dia a dia.",
    },
    {
        "name": "Conjuto de Perfume Clementine",
        "category": "perfumes",
        "price": 500.00,
        "stock": 13,
        "image": "/static/Imagens/Perfume2.png",
        "description": "Um cheiro perfeito de lavanda e frutas citricas.",
    },
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER NOT NULL,
                image TEXT NOT NULL,
                description TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS carts (
                id TEXT PRIMARY KEY,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cart_items (
                cart_id TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                PRIMARY KEY (cart_id, product_id),
                FOREIGN KEY (cart_id) REFERENCES carts(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                email TEXT NOT NULL,
                address TEXT NOT NULL,
                total REAL NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO products
                    (name, category, price, stock, image, description)
                VALUES
                    (:name, :category, :price, :stock, :image, :description)
                """,
                PRODUCTS,
            )


def money(value):
    return f"R${value:,.2f}"


def sign(value):
    return hmac.new(SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()


def pack_cookie(value):
    return f"{value}.{sign(value)}"


def unpack_cookie(value):
    if not value or "." not in value:
        return None
    raw, signature = value.rsplit(".", 1)
    if hmac.compare_digest(signature, sign(raw)):
        return raw
    return None


def attrs(**items):
    return " ".join(f'{key}="{escape(str(value), quote=True)}"' for key, value in items.items())


def render_page(title, body, cart_count=0, active=None):
    nav = "".join(
        f'<a class="nav-link {"is-active" if active == slug else ""}" href="/category/{slug}">{label}</a>'
        for slug, label in CATEGORIES.items()
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | Prazer, Clementaine!</title>
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body>
  <header class="site-header">
    <a class="brand" href="/" aria-label="Prazer, Clementaine! home">
      <span class="brand-mark">CP</span>
      <span>Prazer, Clementaine!</span>
    </a>
    <nav class="main-nav">{nav}</nav>
    <a class="cart-link" href="/cart">Carrinho <span>{cart_count}</span></a>
  </header>
  <main>{body}</main>
  <footer class="site-footer">
    <p>Prazer, Clementaine!  Moda e acessórios.</p>
  </footer>
</body>
</html>"""


def product_card(product):
    return f"""
    <article class="product-card">
      <a href="/product/{product['id']}" class="product-image">
        <img src="{escape(product['image'])}" alt="{escape(product['name'])}">
      </a>
      <div class="product-info">
        <p class="product-category">{escape(CATEGORIES[product['category']])}</p>
        <h3><a href="/product/{product['id']}">{escape(product['name'])}</a></h3>
        <p>{escape(product['description'])}</p>
        <div class="product-actions">
          <strong>{money(product['price'])}</strong>
          <form method="post" action="/add-to-cart">
            <input type="hidden" name="product_id" value="{product['id']}">
            <button type="submit">Add</button>
          </form>
        </div>
      </div>
    </article>
    """


def get_or_create_cart(handler):
    cookie_header = handler.headers.get("Cookie", "")
    jar = cookies.SimpleCookie(cookie_header)
    cart_id = unpack_cookie(jar.get("cart_id").value) if jar.get("cart_id") else None
    is_new = False
    if not cart_id:
        cart_id = secrets.token_urlsafe(16)
        is_new = True
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO carts (id, created_at) VALUES (?, ?)",
            (cart_id, int(time.time())),
        )
    return cart_id, is_new


def cart_count(cart_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) AS total FROM cart_items WHERE cart_id = ?",
            (cart_id,),
        ).fetchone()
    return int(row["total"])


def cart_rows(cart_id):
    with get_db() as conn:
        return conn.execute(
            """
            SELECT p.*, ci.quantity, p.price * ci.quantity AS line_total
            FROM cart_items ci
            JOIN products p ON p.id = ci.product_id
            WHERE ci.cart_id = ?
            ORDER BY p.name
            """,
            (cart_id,),
        ).fetchall()


class ShopHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        cart_id, is_new = get_or_create_cart(self)
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path.startswith("/static/"):
            self.serve_static(path)
            return
        if path == "/":
            self.respond(self.home(cart_id), is_new, cart_id)
            return
        if path.startswith("/category/"):
            self.respond(self.category(path.split("/")[-1], cart_id), is_new, cart_id)
            return
        if path.startswith("/product/"):
            self.respond(self.product(path.split("/")[-1], cart_id), is_new, cart_id)
            return
        if path == "/cart":
            self.respond(self.cart(cart_id), is_new, cart_id)
            return
        if path == "/checkout":
            self.respond(self.checkout(cart_id), is_new, cart_id)
            return
        self.not_found()

    def do_POST(self):
        cart_id, is_new = get_or_create_cart(self)
        length = int(self.headers.get("Content-Length", "0"))
        data = parse_qs(self.rfile.read(length).decode())
        path = urlparse(self.path).path.rstrip("/") or "/"

        if path == "/add-to-cart":
            product_id = int(data.get("product_id", ["0"])[0])
            quantity = max(1, int(data.get("quantity", ["1"])[0]))
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO cart_items (cart_id, product_id, quantity)
                    VALUES (?, ?, ?)
                    ON CONFLICT(cart_id, product_id)
                    DO UPDATE SET quantity = quantity + excluded.quantity
                    """,
                    (cart_id, product_id, quantity),
                )
            self.redirect("/cart", is_new, cart_id)
            return
        if path == "/update-cart":
            product_id = int(data.get("product_id", ["0"])[0])
            quantity = max(0, int(data.get("quantity", ["0"])[0]))
            with get_db() as conn:
                if quantity == 0:
                    conn.execute(
                        "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
                        (cart_id, product_id),
                    )
                else:
                    conn.execute(
                        "UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND product_id = ?",
                        (quantity, cart_id, product_id),
                    )
            self.redirect("/cart", is_new, cart_id)
            return
        if path == "/checkout":
            order_id = self.create_order(cart_id, data)
            self.redirect(f"/checkout?order={order_id}", is_new, cart_id)
            return
        self.not_found()

    def home(self, cart_id):
        with get_db() as conn:
            products = conn.execute("SELECT * FROM products ORDER BY id LIMIT 8").fetchall()
        categories = "".join(
            f"""
            <a class="category-tile category-{slug}" href="/category/{slug}">
              <span>{label}</span>
              <small>Compre agora</small>
            </a>
            """
            for slug, label in CATEGORIES.items()
        )
        cards = "".join(product_card(product) for product in products)
        body = f"""
        <section class="hero">
          <div class="hero-copy">
            <p class="eyebrow">Pronto para o envio</p>
            <h1>Rupas, sapatos, e acessórios.</h1>
            <p>Compre as melhores roupas e acessórios para o seu estilo.</p>
            <a class="primary-link" href="/category/clothes">Comece as compras</a>
          </div>
        </section>
        <section class="category-strip">{categories}</section>
        <section class="section">
          <div class="section-heading">
            <p class="eyebrow">Nova coleção</p>
            <h2>Produtos em destaque</h2>
          </div>
          <div class="product-grid">{cards}</div>
        </section>
        """
        return render_page("Compre roupas e acessórios", body, cart_count(cart_id))

    def category(self, slug, cart_id):
        if slug not in CATEGORIES:
            return render_page("Categoria não encontrada", "<section class='section'><h1>Categoria não encontrada</h1></section>", cart_count(cart_id))
        with get_db() as conn:
            products = conn.execute(
                "SELECT * FROM products WHERE category = ? ORDER BY name",
                (slug,),
            ).fetchall()
        cards = "".join(product_card(product) for product in products)
        body = f"""
        <section class="page-title">
          <p class="eyebrow">Coleção</p>
          <h1>{escape(CATEGORIES[slug])}</h1>
        </section>
        <section class="section"><div class="product-grid">{cards}</div></section>
        """
        return render_page(CATEGORIES[slug], body, cart_count(cart_id), active=slug)

    def product(self, product_id, cart_id):
        with get_db() as conn:
            product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not product:
            return render_page("Product not found", "<section class='section'><h1>Produto não encontrado</h1></section>", cart_count(cart_id))
        body = f"""
        <section class="product-detail">
          <div class="detail-image"><img src="{escape(product['image'])}" alt="{escape(product['name'])}"></div>
          <div class="detail-copy">
            <p class="eyebrow">{escape(CATEGORIES[product['category']])}</p>
            <h1>{escape(product['name'])}</h1>
            <p>{escape(product['description'])}</p>
            <p class="stock">{product['stock']} no estoque</p>
            <strong class="detail-price">{money(product['price'])}</strong>
            <form class="detail-form" method="post" action="/add-to-cart">
              <input type="hidden" name="product_id" value="{product['id']}">
              <label>QTD<input type="number" name="quantity" min="1" max="{product['stock']}" value="1"></label>
              <button type="submit">Adicionar ao carrinho</button>
            </form>
          </div>
        </section>
        """
        return render_page(product["name"], body, cart_count(cart_id), active=product["category"])

    def cart(self, cart_id):
        rows = cart_rows(cart_id)
        if not rows:
            body = """
            <section class="empty-state">
              <h1>Seu carrinho está vazio</h1>
              <p>Escolha uma peça de destaque e um acessório para finalizar o seu visual.</p>
              <a class="primary-link" href="/">Adicione seus produtos</a>
            </section>
            """
            return render_page("Carrinho", body, 0)
        total = sum(row["line_total"] for row in rows)
        items = "".join(
            f"""
            <article class="cart-row">
              <img src="{escape(row['image'])}" alt="{escape(row['name'])}">
              <div>
                <h3>{escape(row['name'])}</h3>
                <p>{money(row['price'])}</p>
              </div>
              <form method="post" action="/update-cart">
                <input type="hidden" name="product_id" value="{row['id']}">
                <input type="number" name="quantity" min="0" max="{row['stock']}" value="{row['quantity']}">
                <button type="submit">Add</button>
              </form>
              <strong>{money(row['line_total'])}</strong>
            </article>
            """
            for row in rows
        )
        body = f"""
        <section class="page-title"><h1>Seu Carrinho</h1></section>
        <section class="cart-layout">
          <div class="cart-list">{items}</div>
          <aside class="summary">
            <h2>Resumo do Pedido</h2>
            <p><span>Valor Total</span><strong>{money(total)}</strong></p>
            <p><span>Frete</span><strong>gratis</strong></p>
            <a class="primary-link" href="/checkout">Adicione</a>
          </aside>
        </section>
        """
        return render_page("Carrinho", body, cart_count(cart_id))

    def checkout(self, cart_id):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if params.get("order"):
            body = f"""
            <section class="empty-state">
              <h1>Pedido #{escape(params['order'][0])} Feito</h1>
              <p>Seu pedido foi recebido com sucesso.</p>
              <a class="primary-link" href="/">Continue comprando</a>
            </section>
            """
            return render_page("Pedido Feito", body, cart_count(cart_id))
        rows = cart_rows(cart_id)
        if not rows:
            return self.cart(cart_id)
        total = sum(row["line_total"] for row in rows)
        body = f"""
        <section class="page-title"><h1>Informe o local de entrega</h1></section>
        <section class="checkout-layout">
          <form class="checkout-form" method="post" action="/checkout">
            <label>Name <input name="Nome" required></label>
            <label>Email <input name="email" type="email" required></label>
            <label>Endereço <textarea name="address" required></textarea></label>
            <button type="submit">Finalize o seu pedido</button>
          </form>
          <aside class="summary">
            <h2>Total</h2>
            <p><span>Itens</span><strong>{cart_count(cart_id)}</strong></p>
            <p><span>Total a pagar</span><strong>{money(total)}</strong></p>
          </aside>
        </section>
        """
        return render_page("Informe o seu endereço", body, cart_count(cart_id))

    def create_order(self, cart_id, data):
        rows = cart_rows(cart_id)
        if not rows:
            return 0
        total = sum(row["line_total"] for row in rows)
        with get_db() as conn:
            cursor = conn.execute(
                """
                INSERT INTO orders (customer_name, email, address, total, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    data.get("name", [""])[0],
                    data.get("email", [""])[0],
                    data.get("address", [""])[0],
                    total,
                    int(time.time()),
                ),
            )
            order_id = cursor.lastrowid
            conn.executemany(
                """
                INSERT INTO order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
                """,
                [(order_id, row["id"], row["quantity"], row["price"]) for row in rows],
            )
            conn.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart_id,))
        return order_id

    def serve_static(self, path):
        target = BASE_DIR / path.lstrip("/")

        if not target.exists():
            self.not_found()
            return

        content = target.read_bytes()
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def respond(self, html, is_new=False, cart_id=None):
        payload = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        if is_new and cart_id:
            self.send_header("Set-Cookie", f"cart_id={pack_cookie(cart_id)}; Path=/; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(payload)

    def redirect(self, location, is_new=False, cart_id=None):
        self.send_response(303)
        self.send_header("Location", location)
        if is_new and cart_id:
            self.send_header("Set-Cookie", f"cart_id={pack_cookie(cart_id)}; Path=/; HttpOnly; SameSite=Lax")
        self.end_headers()

    def not_found(self):
        payload = b"Not found"
        self.send_response(404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), ShopHandler)
    try:
        print(f"Prazer, Clementaine! running at http://{HOST}:{PORT}")
    except OSError:
        pass
    server.serve_forever()


if __name__ == "__main__":
    main()
