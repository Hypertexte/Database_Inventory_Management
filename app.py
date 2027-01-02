import base64
import datetime
import html
import os
import socket
import sys
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import database

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "serveur.log")


def log_event(level, message, error_trace=""):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] [{level}] {message}\n"
    if error_trace:
        line += error_trace + "\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            log.write(line)
    except Exception:
        pass


def escape(value):
    if value is None:
        return ""
    return html.escape(str(value))


def get_local_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "127.0.0.1"


def page(title, body, message=""):
    message_html = f'<p class="message">{escape(message)}</p>' if message else ""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape(title)}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1100px;
            margin: 0 auto;
            padding: 16px;
            background: #f6f7f9;
            color: #222;
        }}
        h1 {{ margin-bottom: 8px; }}
        .subtitle {{ color: #555; margin-top: 0; }}
        .nav {{ margin: 16px 0; }}
        .nav a, .btn {{
            display: inline-block;
            padding: 8px 14px;
            background: #2c6e49;
            color: white;
            text-decoration: none;
            border-radius: 4px;
            border: none;
            cursor: pointer;
            font-size: 14px;
        }}
        .nav a:hover, .btn:hover {{ background: #245a3d; }}
        .btn-secondary {{
            background: #666;
        }}
        .btn-danger {{
            background: #b23a48;
        }}
        .message {{
            padding: 10px;
            background: #e7f4ea;
            border: 1px solid #b7d7bf;
            border-radius: 4px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            margin-top: 16px;
        }}
        th, td {{
            padding: 10px;
            border-bottom: 1px solid #ddd;
            text-align: left;
            vertical-align: top;
        }}
        th {{ background: #eef2ee; }}
        .actions form {{ display: inline; }}
        .card {{
            background: white;
            padding: 16px;
            border-radius: 6px;
            border: 1px solid #ddd;
            max-width: 620px;
        }}
        label {{ display: block; margin-top: 12px; font-weight: bold; }}
        input[type="text"], input[type="number"], textarea {{
            width: 100%;
            padding: 8px;
            margin-top: 4px;
            border: 1px solid #ccc;
            border-radius: 4px;
            box-sizing: border-box;
            font-size: 14px;
        }}
        textarea {{ min-height: 80px; }}
        .search-bar {{
            margin: 16px 0;
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .search-bar input[type="text"] {{
            flex: 1;
            min-width: 220px;
            margin-top: 0;
        }}
        .small-form input[type="number"] {{
            width: 90px;
            display: inline-block;
        }}
        .muted {{ color: #666; font-size: 13px; }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }}
        .available {{
            background: #e7f4ea;
            color: #245a3d;
        }}
        .borrowed {{
            background: #fde7e9;
            color: #a12632;
        }}
        .broken {{
            background: #fff1cc;
            color: #8a5a00;
        }}
        @media (max-width: 700px) {{
            table, thead, tbody, th, td, tr {{ display: block; }}
            thead {{ display: none; }}
            tr {{ border-bottom: 1px solid #ccc; padding: 8px 0; }}
            td {{ border: none; padding: 4px 0; }}
            td::before {{
                font-weight: bold;
                display: inline-block;
                width: 90px;
            }}
        }}
    </style>
</head>
<body>
    <h1>Inventaire du laboratoire</h1>
    <p class="subtitle">Inventaire des objets.</p>
    <div class="nav">
        <a href="/">Tous les objets</a>
        <a href="/borrowed">Objets empruntés</a>
        <a href="/broken">Objets cassés</a>
        <a href="/add">Ajouter un objet</a>
    </div>
    {message_html}
    {body}
</body>
</html>"""


def render_items_page(items, search_query="", message=""):
    rows_html = ""
    for item in items:
        status = item["status"] or "Disponible"
        borrowed_room = item["borrowed_room"] or ""
        damage_note = item["damage_note"] or ""

        if status == "Emprunté":
            status_html = f'<span class="badge borrowed">Emprunté</span><br><span class="muted">Dans la salle : {escape(borrowed_room)}</span>'
            borrow_action = f"""
                <form method="POST" action="/return" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn" type="submit">Rendre</button>
                </form>
            """
            broken_action = f"""
                <form method="GET" action="/report-broken" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn btn-secondary" type="submit">Signaler cassé</button>
                </form>
            """
        elif status == "Cassé":
            details = f"<br><span class='muted'>{escape(damage_note)}</span>" if damage_note else ""
            status_html = f'<span class="badge broken">Cassé</span>{details}'
            borrow_action = f"""
                <form method="POST" action="/repair" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn" type="submit">Marquer réparé</button>
                </form>
            """
            broken_action = ""
        else:
            status_html = '<span class="badge available">Disponible</span>'
            borrow_action = f"""
                <form method="GET" action="/borrow" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn" type="submit">Emprunter</button>
                </form>
            """
            broken_action = f"""
                <form method="GET" action="/report-broken" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn btn-secondary" type="submit">Signaler cassé</button>
                </form>
            """

        rows_html += f"""
        <tr>
            <td>{item['id']}</td>
            <td><strong>{escape(item['name'])}</strong></td>
            <td>{escape(item['category'])}</td>
            <td>{escape(item['quantity'])} {escape(item['unit'])}</td>
            <td>{escape(item['location'])}</td>
            <td>{status_html}</td>
            <td>{escape(item['notes'])}</td>
            <td class="muted">{escape(item['last_updated'])}</td>
            <td class="actions">
                {borrow_action}
                {broken_action}
                <form method="GET" action="/edit" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn btn-secondary" type="submit">Modifier</button>
                </form>
                <form method="POST" action="/delete" style="display:inline;" onsubmit="return confirm('Supprimer cet objet ?');">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn btn-danger" type="submit">Supprimer</button>
                </form>
            </td>
        </tr>
        """

    if not items:
        rows_html = '<tr><td colspan="9">Aucun objet trouvé.</td></tr>'

    body = f"""
    <form class="search-bar" method="GET" action="/">
        <input type="text" name="q" placeholder="Rechercher par nom, catégorie, salle, statut..." value="{escape(search_query)}">
        <button class="btn" type="submit">Rechercher</button>
        <a class="btn btn-secondary" href="/">Effacer</a>
    </form>

    <p class="muted">Nombre d'objets : {len(items)}</p>

    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Nom</th>
                <th>Catégorie</th>
                <th>Quantité</th>
                <th>Salle de stockage</th>
                <th>Statut</th>
                <th>Notes</th>
                <th>Dernière mise à jour</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """
    return page("Inventaire du laboratoire", body, message)


def render_add_form(message=""):
    body = """
    <div class="card">
        <h2>Ajouter un objet</h2>
        <form method="POST" action="/add">
            <label for="name">Nom *</label>
            <input type="text" id="name" name="name" required>

            <label for="category">Catégorie</label>
            <input type="text" id="category" name="category" placeholder="ex. Produits chimiques, Verrerie">

            <label for="quantity">Quantité *</label>
            <input type="number" id="quantity" name="quantity" value="0" required>

            <label for="unit">Unité</label>
            <input type="text" id="unit" name="unit" placeholder="ex. mL, g, pièces">

            <label for="location">Salle de stockage / emplacement</label>
            <input type="text" id="location" name="location" placeholder="ex. Salle B204">

            <label for="notes">Notes</label>
            <textarea id="notes" name="notes"></textarea>

            <p style="margin-top: 16px;">
                <button class="btn" type="submit">Ajouter</button>
                <a class="btn btn-secondary" href="/">Annuler</a>
            </p>
        </form>
    </div>
    """
    return page("Ajouter un objet", body, message)


def render_edit_form(item, message=""):
    status = item["status"] or "Disponible"
    borrowed_room = item["borrowed_room"] or "-"
    damage_note = item["damage_note"] or "-"
    if status == "Emprunté":
        status_text = f"{status} (dans la salle : {borrowed_room})"
    elif status == "Cassé":
        status_text = f"{status} (détail : {damage_note})"
    else:
        status_text = status
    body = f"""
    <div class="card">
        <h2>Modifier l'objet #{item['id']}</h2>
        <p class="muted">Statut : <strong>{escape(status_text)}</strong></p>
        <form method="POST" action="/edit">
            <input type="hidden" name="id" value="{item['id']}">

            <label for="name">Nom *</label>
            <input type="text" id="name" name="name" value="{escape(item['name'])}" required>

            <label for="category">Catégorie</label>
            <input type="text" id="category" name="category" value="{escape(item['category'])}">

            <label for="quantity">Quantité *</label>
            <input type="number" id="quantity" name="quantity" value="{escape(item['quantity'])}" required>

            <label for="unit">Unité</label>
            <input type="text" id="unit" name="unit" value="{escape(item['unit'])}">

            <label for="location">Salle de stockage / emplacement</label>
            <input type="text" id="location" name="location" value="{escape(item['location'])}">

            <label for="notes">Notes</label>
            <textarea id="notes" name="notes">{escape(item['notes'])}</textarea>

            <p style="margin-top: 16px;">
                <button class="btn" type="submit">Enregistrer</button>
                <a class="btn btn-secondary" href="/">Annuler</a>
            </p>
        </form>
    </div>
    """
    return page("Modifier un objet", body, message)


def render_borrow_form(item, message=""):
    body = f"""
    <div class="card">
        <h2>Emprunter l'objet : {escape(item['name'])}</h2>
        <p class="muted">L'objet restera dans la liste, mais sera marqué comme emprunté.</p>
        <form method="POST" action="/borrow">
            <input type="hidden" name="id" value="{item['id']}">

            <label for="borrowed_room">Salle où l'objet sera utilisé *</label>
            <input type="text" id="borrowed_room" name="borrowed_room" placeholder="ex. Salle C101" required>

            <p style="margin-top: 16px;">
                <button class="btn" type="submit">Confirmer l'emprunt</button>
                <a class="btn btn-secondary" href="/">Annuler</a>
            </p>
        </form>
    </div>
    """
    return page("Emprunter un objet", body, message)


def render_borrowed_page(items):
    rows_html = ""
    for item in items:
        rows_html += f"""
        <tr>
            <td>{item['id']}</td>
            <td><strong>{escape(item['name'])}</strong></td>
            <td>{escape(item['category'])}</td>
            <td>{escape(item['quantity'])} {escape(item['unit'])}</td>
            <td>{escape(item['location'])}</td>
            <td><strong>{escape(item['borrowed_room'])}</strong></td>
            <td class="muted">{escape(item['last_updated'])}</td>
            <td class="actions">
                <form method="POST" action="/return" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn" type="submit">Rendre</button>
                </form>
            </td>
        </tr>
        """

    if not items:
        rows_html = '<tr><td colspan="8">Aucun objet emprunté pour le moment.</td></tr>'

    body = f"""
    <p class="muted">Cette page montre les objets empruntés et la salle dans laquelle ils se trouvent.</p>
    <p class="muted">Objets empruntés : {len(items)}</p>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Nom</th>
                <th>Catégorie</th>
                <th>Quantité</th>
                <th>Salle de stockage</th>
                <th>Emprunté dans la salle</th>
                <th>Dernière mise à jour</th>
                <th>Action</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """
    return page("Objets empruntés", body)


def render_broken_page(items):
    rows_html = ""
    for item in items:
        rows_html += f"""
        <tr>
            <td>{item['id']}</td>
            <td><strong>{escape(item['name'])}</strong></td>
            <td>{escape(item['category'])}</td>
            <td>{escape(item['quantity'])} {escape(item['unit'])}</td>
            <td>{escape(item['location'])}</td>
            <td>{escape(item['damage_note'])}</td>
            <td class="muted">{escape(item['last_updated'])}</td>
            <td class="actions">
                <form method="POST" action="/repair" style="display:inline;">
                    <input type="hidden" name="id" value="{item['id']}">
                    <button class="btn" type="submit">Marquer réparé</button>
                </form>
            </td>
        </tr>
        """

    if not items:
        rows_html = '<tr><td colspan="8">Aucun objet cassé signalé.</td></tr>'

    body = f"""
    <p class="muted">Cette page montre le matériel signalé comme cassé.</p>
    <p class="muted">Objets cassés : {len(items)}</p>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Nom</th>
                <th>Catégorie</th>
                <th>Quantité</th>
                <th>Salle de stockage</th>
                <th>Problème signalé</th>
                <th>Dernière mise à jour</th>
                <th>Action</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """
    return page("Objets cassés", body)


def render_report_broken_form(item, message=""):
    body = f"""
    <div class="card">
        <h2>Signaler du matériel cassé : {escape(item['name'])}</h2>
        <p class="muted">L'objet restera dans la liste, mais sera marqué comme cassé.</p>
        <form method="POST" action="/report-broken">
            <input type="hidden" name="id" value="{item['id']}">

            <label for="damage_note">Description du problème (optionnel)</label>
            <textarea id="damage_note" name="damage_note" placeholder="ex. verre fissuré, ne s'allume plus..."></textarea>

            <p style="margin-top: 16px;">
                <button class="btn" type="submit">Confirmer le signalement</button>
                <a class="btn btn-secondary" href="/">Annuler</a>
            </p>
        </form>
    </div>
    """
    return page("Signaler du matériel cassé", body, message)


def get_form_data(handler):
    length = int(handler.headers.get("Content-Length", 0))
    raw_data = handler.rfile.read(length).decode("utf-8")
    data = parse_qs(raw_data)
    return {key: values[0] for key, values in data.items()}


class InventoryHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.safe_handle(self.handle_get)

    def do_POST(self):
        self.safe_handle(self.handle_post)

    def safe_handle(self, handler):
        try:
            handler()
        except Exception:
            log_event("ERREUR", f"{self.command} {self.path}", traceback.format_exc())
            try:
                self.send_html(page("Erreur", "<p>Une erreur est survenue. Consultez serveur.log.</p>"), status=500)
            except Exception:
                pass

    def is_authorized(self):
        if not APP_PASSWORD:
            return True

        auth_header = self.headers.get("Authorization", "")
        if not auth_header.startswith("Basic "):
            return False

        encoded = auth_header.split(" ", 1)[1].strip()
        try:
            decoded = base64.b64decode(encoded).decode("utf-8")
        except Exception:
            return False

        if ":" not in decoded:
            return False

        _, password = decoded.split(":", 1)
        return password == APP_PASSWORD

    def ask_auth(self):
        content = b"Authentification requise."
        self.send_response(401)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("WWW-Authenticate", 'Basic realm="Inventaire"')
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def handle_get(self):
        if not self.is_authorized():
            self.ask_auth()
            return
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/":
            search_query = query.get("q", [""])[0].strip()
            if search_query:
                items = database.search_items(search_query)
            else:
                items = database.get_all_items()
            self.send_html(render_items_page(items, search_query))

        elif path == "/add":
            self.send_html(render_add_form())

        elif path == "/borrowed":
            items = database.get_borrowed_items()
            self.send_html(render_borrowed_page(items))

        elif path == "/broken":
            items = database.get_broken_items()
            self.send_html(render_broken_page(items))

        elif path == "/borrow":
            item_id = query.get("id", [""])[0]
            if not item_id.isdigit():
                self.send_html(render_items_page(database.get_all_items(), message="ID d'objet invalide."), status=400)
                return
            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return
            if item["status"] == "Cassé":
                self.send_html(render_items_page(database.get_all_items(), message="Cet objet est signalé comme cassé et ne peut pas être emprunté."), status=400)
                return
            self.send_html(render_borrow_form(item))

        elif path == "/report-broken":
            item_id = query.get("id", [""])[0]
            if not item_id.isdigit():
                self.send_html(render_items_page(database.get_all_items(), message="ID d'objet invalide."), status=400)
                return
            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return
            self.send_html(render_report_broken_form(item))

        elif path == "/edit":
            item_id = query.get("id", [""])[0]
            if not item_id.isdigit():
                self.send_html(render_items_page(database.get_all_items(), message="ID d'objet invalide."), status=400)
                return
            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return
            self.send_html(render_edit_form(item))

        else:
            self.send_html(page("Introuvable", "<p>Page introuvable.</p>"), status=404)

    def handle_post(self):
        if not self.is_authorized():
            self.ask_auth()
            return

        parsed = urlparse(self.path)
        path = parsed.path
        form = get_form_data(self)

        if path == "/add":
            name = form.get("name", "").strip()
            category = form.get("category", "").strip()
            quantity_text = form.get("quantity", "0").strip()
            unit = form.get("unit", "").strip()
            location = form.get("location", "").strip()
            notes = form.get("notes", "").strip()

            if not name:
                self.send_html(render_add_form("Le nom est obligatoire."), status=400)
                return

            try:
                quantity = int(quantity_text)
            except ValueError:
                self.send_html(render_add_form("La quantité doit être un nombre entier."), status=400)
                return

            database.add_item(name, category, quantity, unit, location, notes)
            self.redirect("/")

        elif path == "/edit":
            item_id = form.get("id", "").strip()
            if not item_id.isdigit():
                self.send_html(page("Erreur", "<p>ID d'objet invalide.</p>"), status=400)
                return

            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return

            name = form.get("name", "").strip()
            category = form.get("category", "").strip()
            quantity_text = form.get("quantity", "0").strip()
            unit = form.get("unit", "").strip()
            location = form.get("location", "").strip()
            notes = form.get("notes", "").strip()

            if not name:
                self.send_html(render_edit_form(item, "Le nom est obligatoire."), status=400)
                return

            try:
                quantity = int(quantity_text)
            except ValueError:
                self.send_html(render_edit_form(item, "La quantité doit être un nombre entier."), status=400)
                return

            database.update_item(int(item_id), name, category, quantity, unit, location, notes)
            self.redirect("/")

        elif path == "/borrow":
            item_id = form.get("id", "").strip()
            borrowed_room = form.get("borrowed_room", "").strip()

            if not item_id.isdigit():
                self.send_html(page("Erreur", "<p>ID d'objet invalide.</p>"), status=400)
                return

            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return

            if item["status"] == "Cassé":
                self.send_html(render_items_page(database.get_all_items(), message="Cet objet est signalé comme cassé et ne peut pas être emprunté."), status=400)
                return

            if not borrowed_room:
                self.send_html(render_borrow_form(item, "Veuillez indiquer la salle où l'objet sera utilisé."), status=400)
                return

            database.borrow_item(int(item_id), borrowed_room)
            self.redirect("/")

        elif path == "/return":
            item_id = form.get("id", "").strip()
            if item_id.isdigit():
                database.return_item(int(item_id))
            self.redirect("/")

        elif path == "/report-broken":
            item_id = form.get("id", "").strip()
            damage_note = form.get("damage_note", "").strip()

            if not item_id.isdigit():
                self.send_html(page("Erreur", "<p>ID d'objet invalide.</p>"), status=400)
                return

            item = database.get_item_by_id(int(item_id))
            if item is None:
                self.send_html(page("Introuvable", "<p>Objet introuvable.</p>"), status=404)
                return

            database.report_broken(int(item_id), damage_note)
            self.redirect("/broken")

        elif path == "/repair":
            item_id = form.get("id", "").strip()
            if item_id.isdigit():
                database.repair_item(int(item_id))
            self.redirect("/")

        elif path == "/delete":
            item_id = form.get("id", "").strip()
            if item_id.isdigit():
                database.delete_item(int(item_id))
            self.redirect("/")

        else:
            self.send_html(page("Introuvable", "<p>Page introuvable.</p>"), status=404)

    def send_html(self, content, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()   
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def log_message(self, format, *args):
        message = f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}"
        print(message)
        log_event("REQ", message)


def run():
    database.init_db()
    server = HTTPServer((HOST, PORT), InventoryHandler)
    local_ip = get_local_ip()
    log_event("INFO", f"Demarrage du serveur sur {HOST}:{PORT}")

    print("=" * 50)
    print("Gestion d'inventaire du laboratoire (Web)")
    print("=" * 50)
    print("Serveur démarré sur cet ordinateur.")
    print(f"Accès local :   http://localhost:{PORT}")
    print(f"Accès réseau local : http://{local_ip}:{PORT}")
    if APP_PASSWORD:
        print("Protection par mot de passe : activée (APP_PASSWORD).")
    else:
        print("Protection par mot de passe : désactivée.")
    print()
    print("Pour un accès hors du réseau local, utilisez un tunnel (ex. ngrok) ou un hébergement.")
    print("Appuyez sur Ctrl+C pour arrêter le serveur.")
    print("=" * 50)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
        log_event("INFO", "Arret du serveur (Ctrl+C)")
    finally:
        server.server_close()


if __name__ == "__main__":
    try:
        run()
    except Exception:
        log_event("FATAL", "Arret inattendu du serveur", traceback.format_exc())
        raise
