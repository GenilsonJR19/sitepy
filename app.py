from http import cookies
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import bcrypt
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
SESSION_COOKIE = "session_id"
SESSION_MAX_AGE = 60 * 60 * 24 * 14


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

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash BLOB NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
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
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()]
        if "user_id" not in columns:
            conn.execute("ALTER TABLE orders ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL")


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


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def normalize_email(email):
    return email.strip().lower()


def get_field(data, name):
    return data.get(name, [""])[0].strip()


def get_current_user(handler):
    cookie_header = handler.headers.get("Cookie", "")
    jar = cookies.SimpleCookie(cookie_header)
    session_id = unpack_cookie(jar.get(SESSION_COOKIE).value) if jar.get(SESSION_COOKIE) else None
    if not session_id:
        return None
    now = int(time.time())
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT u.*
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.id = ? AND s.expires_at > ?
            """,
            (session_id, now),
        ).fetchone()
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    return row


def create_session(user_id):
    session_id = secrets.token_urlsafe(32)
    now = int(time.time())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO sessions (id, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (session_id, user_id, now, now + SESSION_MAX_AGE),
        )
    return session_id


def delete_session(handler):
    cookie_header = handler.headers.get("Cookie", "")
    jar = cookies.SimpleCookie(cookie_header)
    session_id = unpack_cookie(jar.get(SESSION_COOKIE).value) if jar.get(SESSION_COOKIE) else None
    if session_id:
        with get_db() as conn:
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))


def auth_link(user):
    if user:
        return f"""
        <a class="account-link" href="/account">OlÃ¡, {escape(user['name'])}</a>
        <form class="logout-form" method="post" action="/logout">
          <button type="submit">Sair</button>
        </form>
        """
    return """
    <a class="account-link" href="/login">Entrar</a>
    <a class="account-link is-primary" href="/signup">Criar conta</a>
    """


def attrs(**items):
    return " ".join(f'{key}="{escape(str(value), quote=True)}"' for key, value in items.items())


def render_page(title, body, cart_count=0, active=None, user=None):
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
    <div class="header-actions">
      {auth_link(user)}
      <a class="cart-link" href="/cart">Carrinho <span>{cart_count}</span></a>
    </div>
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
        user = get_current_user(self)
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path.startswith("/static/"):
            self.serve_static(path)
            return
        if path == "/":
            self.respond(self.home(cart_id, user), is_new, cart_id)
            return
        if path == "/signup":
            self.respond(self.signup(cart_id, user), is_new, cart_id)
            return
        if path == "/login":
            self.respond(self.login(cart_id, user), is_new, cart_id)
            return
        if path == "/account":
            self.respond(self.account(cart_id, user), is_new, cart_id)
            return
        if path.startswith("/category/"):
            self.respond(self.category(path.split("/")[-1], cart_id, user), is_new, cart_id)
            return
        if path.startswith("/product/"):
            self.respond(self.product(path.split("/")[-1], cart_id, user), is_new, cart_id)
            return
        if path == "/cart":
            self.respond(self.cart(cart_id, user), is_new, cart_id)
            return
        if path == "/checkout":
            self.respond(self.checkout(cart_id, user), is_new, cart_id)
            return
        self.not_found()

    def do_POST(self):
        cart_id, is_new = get_or_create_cart(self)
        user = get_current_user(self)
        length = int(self.headers.get("Content-Length", "0"))
        data = parse_qs(self.rfile.read(length).decode())
        path = urlparse(self.path).path.rstrip("/") or "/"

        if path == "/signup":
            self.handle_signup(cart_id, is_new, data)
            return
        if path == "/login":
            self.handle_login(cart_id, is_new, data)
            return
        if path == "/logout":
            delete_session(self)
            self.redirect("/", is_new, cart_id, clear_session=True)
            return
        if path == "/change-password":
            self.handle_change_password(cart_id, is_new, data, user)
            return
        if path == "/delete-account":
            self.handle_delete_account(cart_id, is_new, data, user)
            return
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
            if not user:
                self.redirect("/login?next=/checkout", is_new, cart_id)
                return
            order_id = self.create_order(cart_id, data, user)
            self.redirect(f"/checkout?order={order_id}", is_new, cart_id)
            return
        self.not_found()

    def signup(self, cart_id, user, message=""):
        if user:
            return self.account(cart_id, user)
        body = f"""
        <section class="auth-panel">
          <div>
            <p class="eyebrow">Sua conta</p>
            <h1>Criar conta</h1>
            <p>Salve seus dados, acompanhe pedidos e finalize compras com seguranca.</p>
          </div>
          <form class="auth-form" method="post" action="/signup">
            {f'<p class="form-error">{escape(message)}</p>' if message else ''}
            <label>Nome <input name="name" autocomplete="name" required></label>
            <label>Email <input name="email" type="email" autocomplete="email" required></label>
            <label>Senha <input name="password" type="password" minlength="8" autocomplete="new-password" required></label>
            <button type="submit">Criar conta</button>
            <p>Ja tem conta? <a href="/login">Entrar</a></p>
          </form>
        </section>
        """
        return render_page("Criar conta", body, cart_count(cart_id), user=user)

    def login(self, cart_id, user, message=""):
        if user:
            return self.account(cart_id, user)
        parsed = urlparse(self.path)
        next_url = parse_qs(parsed.query).get("next", ["/account"])[0]
        if not next_url.startswith("/") or next_url.startswith("//"):
            next_url = "/account"
        body = f"""
        <section class="auth-panel">
          <div>
            <p class="eyebrow">Bem-vinda de volta</p>
            <h1>Entrar</h1>
            <p>Acesse seu perfil, historico de pedidos e carrinho.</p>
          </div>
          <form class="auth-form" method="post" action="/login">
            {f'<p class="form-error">{escape(message)}</p>' if message else ''}
            <input type="hidden" name="next" value="{escape(next_url, quote=True)}">
            <label>Email <input name="email" type="email" autocomplete="email" required></label>
            <label>Senha <input name="password" type="password" autocomplete="current-password" required></label>
            <button type="submit">Entrar</button>
            <p>Nao tem conta? <a href="/signup">Criar conta</a></p>
          </form>
        </section>
        """
        return render_page("Entrar", body, cart_count(cart_id), user=user)

    def account(self, cart_id, user, message="", error=""):
        if not user:
            return self.login(cart_id, user, "Entre para ver sua conta.")
        params = parse_qs(urlparse(self.path).query)
        if params.get("password") == ["changed"] and not message:
            message = "Senha alterada com sucesso."
        with get_db() as conn:
            orders = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
                (user["id"],),
            ).fetchall()
            order_items = {}
            if orders:
                ids = ",".join("?" for _ in orders)
                rows = conn.execute(
                    f"""
                    SELECT oi.order_id, p.name, oi.quantity, oi.price
                    FROM order_items oi
                    JOIN products p ON p.id = oi.product_id
                    WHERE oi.order_id IN ({ids})
                    ORDER BY oi.order_id DESC, p.name
                    """,
                    [order["id"] for order in orders],
                ).fetchall()
                for row in rows:
                    order_items.setdefault(row["order_id"], []).append(row)
        if orders:
            orders_html = "".join(
                f"""
                <article class="order-card">
                  <div class="order-head">
                    <h3>Pedido #{order['id']}</h3>
                    <strong>{money(order['total'])}</strong>
                  </div>
                  <p>{time.strftime('%d/%m/%Y %H:%M', time.localtime(order['created_at']))}</p>
                  <ul>
                    {''.join(f'<li>{item["quantity"]}x {escape(item["name"])} - {money(item["price"])}</li>' for item in order_items.get(order["id"], []))}
                  </ul>
                </article>
                """
                for order in orders
            )
        else:
            orders_html = "<p class='muted'>Voce ainda nao fez pedidos com esta conta.</p>"
        body = f"""
        <section class="page-title">
          <p class="eyebrow">Perfil</p>
          <h1>{escape(user['name'])}</h1>
        </section>
        <section class="account-layout">
          <div class="profile-panel">
            {f'<p class="form-success">{escape(message)}</p>' if message else ''}
            {f'<p class="form-error">{escape(error)}</p>' if error else ''}
            <h2>Dados da conta</h2>
            <p><strong>Email:</strong> {escape(user['email'])}</p>
            <p><strong>Conta criada:</strong> {time.strftime('%d/%m/%Y', time.localtime(user['created_at']))}</p>
            <h2>Alterar senha</h2>
            <form class="auth-form compact" method="post" action="/change-password">
              <label>Senha atual <input name="current_password" type="password" autocomplete="current-password" required></label>
              <label>Nova senha <input name="new_password" type="password" minlength="8" autocomplete="new-password" required></label>
              <button type="submit">Alterar senha</button>
            </form>
            <h2>Excluir conta</h2>
            <form class="auth-form compact danger-zone" method="post" action="/delete-account">
              <label>Digite sua senha <input name="password" type="password" autocomplete="current-password" required></label>
              <button type="submit">Excluir minha conta</button>
            </form>
          </div>
          <div class="orders-panel">
            <h2>Historico de pedidos</h2>
            {orders_html}
          </div>
        </section>
        """
        return render_page("Minha conta", body, cart_count(cart_id), user=user)

    def handle_signup(self, cart_id, is_new, data):
        name = get_field(data, "name")
        email = normalize_email(get_field(data, "email"))
        password = get_field(data, "password")
        if not name or not email or len(password) < 8:
            self.respond(self.signup(cart_id, None, "Preencha todos os campos. A senha precisa ter pelo menos 8 caracteres."), is_new, cart_id)
            return
        try:
            with get_db() as conn:
                cursor = conn.execute(
                    "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    (name, email, hash_password(password), int(time.time())),
                )
                user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            self.respond(self.signup(cart_id, None, "Este email ja esta cadastrado."), is_new, cart_id)
            return
        self.redirect("/account", is_new, cart_id, session_id=create_session(user_id))

    def handle_login(self, cart_id, is_new, data):
        email = normalize_email(get_field(data, "email"))
        password = get_field(data, "password")
        next_url = get_field(data, "next") or "/account"
        if not next_url.startswith("/") or next_url.startswith("//"):
            next_url = "/account"
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            self.respond(self.login(cart_id, None, "Email ou senha invalidos."), is_new, cart_id)
            return
        self.redirect(next_url, is_new, cart_id, session_id=create_session(user["id"]))

    def handle_change_password(self, cart_id, is_new, data, user):
        if not user:
            self.redirect("/login", is_new, cart_id)
            return
        current = get_field(data, "current_password")
        new_password = get_field(data, "new_password")
        if not verify_password(current, user["password_hash"]):
            self.respond(self.account(cart_id, user, error="Senha atual incorreta."), is_new, cart_id)
            return
        if len(new_password) < 8:
            self.respond(self.account(cart_id, user, error="A nova senha precisa ter pelo menos 8 caracteres."), is_new, cart_id)
            return
        with get_db() as conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user["id"]))
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
        self.redirect("/account?password=changed", is_new, cart_id, session_id=create_session(user["id"]))

    def handle_delete_account(self, cart_id, is_new, data, user):
        if not user:
            self.redirect("/login", is_new, cart_id)
            return
        if not verify_password(get_field(data, "password"), user["password_hash"]):
            self.respond(self.account(cart_id, user, error="Senha incorreta. A conta nao foi excluida."), is_new, cart_id)
            return
        with get_db() as conn:
            conn.execute("UPDATE orders SET user_id = NULL WHERE user_id = ?", (user["id"],))
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
            conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
        self.redirect("/", is_new, cart_id, clear_session=True)

    def home(self, cart_id, user):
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
        return render_page("Compre roupas e acessórios", body, cart_count(cart_id), user=user)

    def category(self, slug, cart_id, user):
        if slug not in CATEGORIES:
            return render_page("Categoria não encontrada", "<section class='section'><h1>Categoria não encontrada</h1></section>", cart_count(cart_id), user=user)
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
        return render_page(CATEGORIES[slug], body, cart_count(cart_id), active=slug, user=user)

    def product(self, product_id, cart_id, user):
        with get_db() as conn:
            product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not product:
            return render_page("Product not found", "<section class='section'><h1>Produto não encontrado</h1></section>", cart_count(cart_id), user=user)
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
        return render_page(product["name"], body, cart_count(cart_id), active=product["category"], user=user)

    def cart(self, cart_id, user):
        rows = cart_rows(cart_id)
        if not rows:
            body = """
            <section class="empty-state">
              <h1>Seu carrinho está vazio</h1>
              <p>Escolha uma peça de destaque e um acessório para finalizar o seu visual.</p>
              <a class="primary-link" href="/">Adicione seus produtos</a>
            </section>
            """
            return render_page("Carrinho", body, 0, user=user)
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
        return render_page("Carrinho", body, cart_count(cart_id), user=user)

    def checkout(self, cart_id, user):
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
            return render_page("Pedido Feito", body, cart_count(cart_id), user=user)
        rows = cart_rows(cart_id)
        if not rows:
            return self.cart(cart_id, user)
        if not user:
            return self.login(cart_id, user, "Entre ou crie uma conta para finalizar o pedido.")
        total = sum(row["line_total"] for row in rows)
        body = f"""
        <section class="page-title"><h1>Informe o local de entrega</h1></section>
        <section class="checkout-layout">
          <form class="checkout-form" method="post" action="/checkout">
            <label>Nome <input name="name" value="{escape(user['name'], quote=True)}" required></label>
            <label>Email <input name="email" type="email" value="{escape(user['email'], quote=True)}" required></label>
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
        return render_page("Informe o seu endereço", body, cart_count(cart_id), user=user)

    def create_order(self, cart_id, data, user):
        rows = cart_rows(cart_id)
        if not rows:
            return 0
        total = sum(row["line_total"] for row in rows)
        with get_db() as conn:
            cursor = conn.execute(
                """
                INSERT INTO orders (customer_name, email, address, total, created_at, user_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    get_field(data, "name") or user["name"],
                    normalize_email(get_field(data, "email")) or user["email"],
                    get_field(data, "address"),
                    total,
                    int(time.time()),
                    user["id"],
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

    def set_cookie_headers(self, is_new=False, cart_id=None, session_id=None, clear_session=False):
        if is_new and cart_id:
            self.send_header("Set-Cookie", f"cart_id={pack_cookie(cart_id)}; Path=/; HttpOnly; SameSite=Lax")
        if session_id:
            self.send_header(
                "Set-Cookie",
                f"{SESSION_COOKIE}={pack_cookie(session_id)}; Path=/; Max-Age={SESSION_MAX_AGE}; HttpOnly; SameSite=Lax",
            )
        if clear_session:
            self.send_header("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")

    def respond(self, html, is_new=False, cart_id=None, session_id=None, clear_session=False):
        payload = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.set_cookie_headers(is_new, cart_id, session_id, clear_session)
        self.end_headers()
        self.wfile.write(payload)

    def redirect(self, location, is_new=False, cart_id=None, session_id=None, clear_session=False):
        self.send_response(303)
        self.send_header("Location", location)
        self.set_cookie_headers(is_new, cart_id, session_id, clear_session)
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
