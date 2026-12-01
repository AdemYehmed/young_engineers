"""Site public : accueil, inscription, pages légales, langue, médias."""
import re
from pathlib import Path

from flask import (Blueprint, Response, abort, current_app, flash, redirect,
                   render_template, request, send_from_directory, session, url_for)

from .. import security
from ..db import DatabaseErrors, get_db
from ..i18n import LANGS, current_lang, t
from ..services.settings import setting
from ..services import child_photos, club, mailer, media_files
from ..services import registrations as regs

bp = Blueprint("public", __name__)

MEDIA_RE = re.compile(r"^[0-9a-f]{32}\.(png|jpg|gif|webp)$")


@bp.route("/")
def home():
    db = get_db()
    activities = db.execute(
        "SELECT * FROM activities WHERE is_published = 1 ORDER BY sort_order, id"
    ).fetchall()
    faqs = db.execute(
        "SELECT * FROM faqs WHERE is_published = 1 ORDER BY sort_order, id"
    ).fetchall()
    photos = [m for m in media_files.list_items(db, public_only=True, limit=12) if m["kind"] == "photo"][:6]
    return render_template("index.html", activities=activities, faqs=faqs,
                           groups=club.public_groups(db), photos=photos)


@bp.route("/lang/<code>")
def set_language(code):
    if code in LANGS:
        session["lang"] = code
    target = security.safe_next(request.args.get("next"), prefix="/")
    return redirect(target or url_for("public.home"))


def _render_form(values=None, errors=None, status=200):
    return render_template(
        "register.html",
        values=values or {},
        errors=errors or {},
        form_token=security.make_form_token(),
        groups=club.public_groups(get_db()),
        max_age=regs.MAX_AGE,
    ), status


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return _render_form()

    form = request.form
    cfg = current_app.config

    # 1) Piège à robots : champ caché que seul un script remplit.
    if form.get("company_website"):
        session["reg_done"] = {"reference": "", "duplicate": False, "age": 0}
        return redirect(url_for("public.register_done"))

    values = {k: form.get(k, "") for k in
              ("parent_name", "youth_first_name", "age", "phone", "email", "message")}
    values["consent"] = form.get("consent")

    # 2) Limitation par connexion (clé HMAC, pas d'IP en clair).
    client = security.client_key()
    if security.rate_count("register", client, 3600) >= cfg["REGISTER_MAX_PER_HOUR"]:
        flash(t("err.rate_limited"), "error")
        return _render_form(values, status=429)

    # 3) Jeton temporel : trop rapide = robot ; trop ancien = formulaire expiré.
    age = security.form_token_age(form.get("form_token"))
    if age is None:
        flash(t("err.expired"), "error")
        return _render_form(values, status=400)
    if age < cfg["MIN_FORM_SECONDS"]:
        flash(t("err.too_fast"), "error")
        return _render_form(values, status=400)

    # 4) Validation serveur (la validation navigateur n'est qu'un confort).
    form = form.copy()
    form["preferred_language"] = current_lang()  # la langue du site vaut langue de contact
    data, errors = regs.validate(form)
    photo_upload = None
    try:  # photo facultative : vérifiée (type, taille, signature) avant tout enregistrement
        photo_upload = child_photos.read_upload(request.files.get("photo"),
                                                cfg["MAX_CHILD_PHOTO_MB"] * 1024 * 1024)
    except child_photos.PhotoError as exc:
        errors["photo"] = (exc.key, exc.params)
    if errors:
        return _render_form(values, errors, status=422)

    # 5) Enregistrement réel dans SQLite.
    db = get_db()
    try:
        reference = regs.create_registration(db, data)
    except regs.DuplicateRegistration:
        security.rate_add("register", client)
        session["reg_done"] = {"reference": "", "duplicate": True, "age": data["age"]}
        return redirect(url_for("public.register_done"))
    except DatabaseErrors + (RuntimeError,):
        current_app.logger.exception("Échec d'enregistrement d'une inscription")
        flash(t("err.db"), "error")
        return _render_form(values, status=500)

    security.rate_add("register", client)
    _after_registration(db, reference, photo_upload)
    session["reg_done"] = {"reference": reference, "duplicate": False, "age": data["age"],
                           "child": data["youth_first_name"]}
    return redirect(url_for("public.register_done"))


def _after_registration(db, reference, photo_upload):
    """Photo + e-mail de notification. Ne fait JAMAIS échouer l'inscription (déjà enregistrée)."""
    cfg = current_app.config
    try:
        if photo_upload:
            try:
                regs.set_photo(db, reference, child_photos.save(cfg["MEDIA_DIR"], *photo_upload))
            except (child_photos.PhotoError, OSError):
                current_app.logger.exception("Photo d'inscription non enregistrée (%s)", reference)
        reg = regs.get_by_reference(db, reference)
        age = reg["age"]
        group = next((g for g in club.public_groups(db) if g["age_min"] <= age <= g["age_max"]), None)
        mailer.queue_registration_notice(db, cfg, reg, group["name"] if group else "",
                                         setting("notify_email"))
        mailer.kick(current_app)
    except Exception:  # noqa: BLE001
        current_app.logger.exception("Notification d'inscription non mise en file (%s)", reference)


@bp.route("/register/done")
def register_done():
    done = session.get("reg_done")
    if not done:
        return redirect(url_for("public.register"))
    age = done.get("age") or 0
    group = next((g for g in club.public_groups(get_db()) if g["age_min"] <= age <= g["age_max"]), None)
    return render_template("confirmation.html", done=done, group=group)


@bp.route("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.route("/legal")
def legal():
    return render_template("legal.html")


@bp.route("/media/<path:filename>")
def media(filename):
    if not MEDIA_RE.match(filename):
        abort(404)
    row = get_db().execute("SELECT mimetype, data FROM media WHERE name = ?", (filename,)).fetchone()
    if row is not None:
        response = Response(bytes(row["data"]), mimetype=row["mimetype"])
    else:  # anciennes installations : images stockées sur le disque
        legacy = Path(current_app.config["UPLOAD_DIR"]) / filename
        if not legacy.is_file():
            abort(404)
        response = send_from_directory(current_app.config["UPLOAD_DIR"], filename)
    # Les noms sont aléatoires et uniques : un nouveau fichier = un nouveau nom, cache long sans risque.
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response


GALLERY_PAGE_SIZE = 24


@bp.route("/gallery")
def gallery():
    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    db = get_db()
    total = media_files.count_public(db)
    items = media_files.list_items(db, public_only=True, limit=GALLERY_PAGE_SIZE,
                                   offset=(page - 1) * GALLERY_PAGE_SIZE)
    pages = max(1, -(-total // GALLERY_PAGE_SIZE))
    return render_template("gallery.html", items=items, page=page, pages=pages)


@bp.route("/files/<name>")
def media_file(name):
    """Photos et vidéos : publiques pour tous, privées pour l'administrateur connecté seulement."""
    if not media_files.NAME_RE.match(name):
        abort(404)
    item = media_files.get_item_by_filename(get_db(), name)
    if item is None or not media_files.file_exists(current_app.config["MEDIA_DIR"], name):
        abort(404)
    is_public = bool(item["is_public"])
    if not is_public:
        admin_id = session.get("admin_id")
        if not admin_id or get_db().execute("SELECT 1 FROM admins WHERE id = ?", (admin_id,)).fetchone() is None:
            abort(404)  # 404 plutôt que 403 : on ne révèle pas l'existence du fichier
    # conditional=True : prise en charge des requêtes partielles (lecture/avance rapide des vidéos)
    response = send_from_directory(current_app.config["MEDIA_DIR"], name, mimetype=item["mimetype"],
                                   conditional=True, max_age=86400 if is_public else 0)
    response.headers["Cache-Control"] = "public, max-age=86400" if is_public else "private, no-store"
    response.headers["Content-Disposition"] = "inline"
    return response


@bp.route("/robots.txt")
def robots():
    body = "User-agent: *\nDisallow: /admin\nDisallow: /register/done\n"
    return Response(body, mimetype="text/plain")


@bp.route("/healthz")
def healthz():
    get_db().execute("SELECT 1").fetchone()
    return Response("ok", mimetype="text/plain")
