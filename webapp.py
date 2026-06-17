import os
import json
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_from_directory
)
from config_manager import (
    list_clients as _list_clients,
    add_client, update_client, remove_client, get_client, get_all_clients
)
from publisher import Publisher, PublishError

app = Flask(__name__)
app.secret_key = os.urandom(24).hex()
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
HISTORY_FILE = os.path.join(os.path.dirname(__file__), "history.json")
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")
MAX_CONTENT_LENGTH = 300 * 1024 * 1024


def _load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"senha": "admin123"}
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _get_senha():
    return _load_config().get("senha", "admin123")


def _load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_history(entry):
    history = _load_history()
    history.insert(0, entry)
    if len(history) > 500:
        history = history[:500]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("senha") == _get_senha():
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        flash("Senha incorreta", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    clients = get_all_clients()
    history = _load_history()[:20]
    return render_template("dashboard.html", clients=clients, history=history)


@app.route("/clients/add", methods=["GET", "POST"])
@login_required
def clients_add():
    if request.method == "POST":
        cid = request.form.get("id")
        nome = request.form.get("nome")
        page_id = request.form.get("page_id")
        instagram_id = request.form.get("instagram_id")
        access_token = request.form.get("access_token")
        if not all([cid, nome, page_id, access_token]):
            flash("Preencha ID, Nome, Page ID e Access Token", "error")
        else:
            add_client(cid, nome, page_id, instagram_id, access_token)
            flash(f"Cliente '{cid}' cadastrado!", "success")
            return redirect(url_for("dashboard"))
    return render_template("client_form.html", client=None)


@app.route("/clients/edit/<client_id>", methods=["GET", "POST"])
@login_required
def clients_edit(client_id):
    client = get_client(client_id)
    if not client:
        flash("Cliente não encontrado", "error")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        kw = {
            "nome": request.form.get("nome"),
            "page_id": request.form.get("page_id"),
            "instagram_id": request.form.get("instagram_id"),
            "access_token": request.form.get("access_token"),
        }
        update_client(client_id, **kw)
        flash(f"Cliente '{client_id}' atualizado!", "success")
        return redirect(url_for("dashboard"))
    return render_template("client_form.html", client=client, client_id=client_id)


@app.route("/clients/delete/<client_id>")
@login_required
def clients_delete(client_id):
    remove_client(client_id)
    flash(f"Cliente '{client_id}' removido!", "success")
    return redirect(url_for("dashboard"))


@app.route("/publish", methods=["GET", "POST"])
@login_required
def publish():
    if request.method == "POST":
        client_id = request.form.get("client_id")
        caption = request.form.get("caption", "")
        schedule = request.form.get("schedule", "")
        facebook_only = request.form.get("facebook_only") == "on"
        instagram_only = request.form.get("instagram_only") == "on"
        is_album = request.form.get("is_album") == "on"
        post_type = request.form.get("post_type", "feed")

        client = get_client(client_id)
        if not client:
            flash("Cliente não encontrado", "error")
            return redirect(url_for("publish"))

        schedule_ts = None
        if schedule:
            try:
                dt = datetime.strptime(schedule, "%d/%m/%Y %H:%M")
                schedule_ts = dt.timestamp()
            except ValueError:
                flash("Formato de data inválido. Use DD/MM/AAAA HH:MM", "error")
                return redirect(url_for("publish"))

        files = request.files.getlist("media")
        if not files or all(f.filename == "" for f in files):
            flash("Selecione pelo menos uma mídia", "error")
            return redirect(url_for("publish"))

        pub = Publisher(
            access_token=client["access_token"],
            page_id=client["page_id"],
            instagram_id=client.get("instagram_id"),
        )

        media_paths = []
        for f in files:
            if f.filename:
                filename = f"{datetime.now().timestamp()}_{f.filename}"
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                f.save(path)
                media_paths.append(path)

        to_fb = not instagram_only
        to_ig = not facebook_only

        try:
            if len(media_paths) == 1 and not is_album:
                result = pub.publish_crosspost(
                    media_path=media_paths[0],
                    caption=caption,
                    to_facebook=to_fb,
                    to_instagram=to_ig,
                    schedule_time=schedule_ts,
                    post_type=post_type,
                )
            else:
                result = pub.publish_album(
                    image_paths=media_paths,
                    caption=caption,
                    to_facebook=to_fb,
                    to_instagram=to_ig,
                    schedule_time=schedule_ts,
                )

            entry = {
                "cliente": client_id,
                "cliente_nome": client.get("nome", client_id),
                "caption": caption[:100],
                "resultado": {k: str(v) for k, v in result.items()},
                "data": datetime.now().isoformat(),
                "sucesso": True,
            }
            _save_history(entry)
            flash("Publicação concluída com sucesso!", "success")
        except PublishError as e:
            entry = {
                "cliente": client_id,
                "cliente_nome": client.get("nome", client_id),
                "caption": caption[:100],
                "erro": str(e),
                "data": datetime.now().isoformat(),
                "sucesso": False,
            }
            _save_history(entry)
            flash(f"Erro: {e}", "error")

        return redirect(url_for("dashboard"))
    return render_template("publish.html", clients=get_all_clients())


@app.route("/history")
@login_required
def history():
    h = _load_history()
    return render_template("history.html", history=h)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        nova = request.form.get("nova_senha")
        if nova:
            cfg = _load_config()
            cfg["senha"] = nova
            _save_config(cfg)
            flash("Senha alterada com sucesso!", "success")
    return render_template("settings.html")


@app.route("/howto")
@login_required
def howto():
    return render_template("howto.html")


if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
