"""Administration des e-mails : messages programmés pour les parents, test d'envoi, suivi des envois."""
from datetime import datetime, timedelta

from flask import current_app, flash, redirect, render_template, request, url_for

from ..db import get_db
from ..services import club, mailer
from ..services.registrations import clean_text
from ..services.settings import setting
from .admin import bp
from .admin_club import _flash_all, _get_or_404, _today

DEFAULT_SUBJECT = "Young Engineers : rappel pour {child}"
DEFAULT_BODY = (
    "Bonjour {parent},\n\n"
    "Petit rappel : la prochaine séance de {child} a lieu dimanche.\n\n"
    "À très vite,\nL'équipe Young Engineers"
)


def _local_to_utc(date_text, time_text):
    """('2026-12-06', '09:30') heure de Tunisie → datetime UTC, ou None si invalide."""
    try:
        local = datetime.strptime(f"{clean_text(date_text)} {clean_text(time_text)}", "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return local - timedelta(hours=current_app.config["LOCAL_UTC_OFFSET_HOURS"])


def validate_scheduled(db, form, now=None):
    errors, data = [], {}
    subject = clean_text(form.get("subject"))
    if not 3 <= len(subject) <= 150:
        errors.append("Objet : entre 3 et 150 caractères.")
    data["subject"] = subject
    body = clean_text(form.get("body"), multiline=True)
    if not 10 <= len(body) <= 5000:
        errors.append("Message : entre 10 et 5000 caractères.")
    data["body"] = body
    audience = clean_text(form.get("audience")) or "all"
    kind, _, value = audience.partition(":")
    if audience != "all" and not (kind in ("group", "member") and value.isdigit()):
        errors.append("Destinataires invalides.")
        audience = "all"
    elif kind == "group" and club.get_group(db, int(value)) is None:
        errors.append("Groupe inconnu.")
    elif kind == "member" and club.get_member(db, int(value)) is None:
        errors.append("Membre inconnu.")
    data["audience"] = audience
    when = _local_to_utc(form.get("send_date"), form.get("send_time"))
    now = now or datetime.utcnow()
    if when is None:
        errors.append("Date et heure d'envoi invalides.")
    elif when < now - timedelta(minutes=1):
        errors.append("La date d'envoi doit être dans le futur.")
    elif when > now + timedelta(days=366):
        errors.append("La date d'envoi est trop lointaine (maximum un an).")
    data["send_at"] = when.strftime("%Y-%m-%d %H:%M:%S") if when else None
    return data, errors


def _audience_options(db):
    groups = club.list_groups(db, active_only=True)
    members = [m for m in club.list_members(db, {"status": "active"})]
    return groups, members


def _page(values=None, status=200):
    db = get_db()
    cfg = current_app.config
    groups, members = _audience_options(db)
    scheduled = db.execute("SELECT * FROM scheduled_emails ORDER BY send_at DESC, id DESC LIMIT 40").fetchall()
    scheduled = [dict(r, audience_label=mailer.audience_label(db, r["audience"])) for r in scheduled]
    outbox = db.execute("SELECT * FROM email_outbox ORDER BY id DESC LIMIT 25").fetchall()
    notify_to = mailer.notify_recipient(cfg, setting("notify_email"))
    today = _today().isoformat()
    defaults = {"subject": DEFAULT_SUBJECT, "body": DEFAULT_BODY, "audience": "all",
                "send_date": today, "send_time": "09:00"}
    return render_template("admin/emails.html", scheduled=scheduled, outbox=outbox, groups=groups,
                           members=members, v=values or defaults, smtp_ok=mailer.smtp_configured(cfg),
                           notify_to=notify_to, today=today), status


@bp.route("/emails")
def emails_page():
    return _page()


@bp.route("/emails/new", methods=["POST"])
def email_schedule():
    db = get_db()
    data, errors = validate_scheduled(db, request.form)
    if errors:
        _flash_all(errors)
        return _page(values=request.form, status=422)
    people, skipped = mailer.expand_audience(db, data["audience"])
    with db:
        db.execute("INSERT INTO scheduled_emails(subject, body, audience, send_at) VALUES (?,?,?,?)",
                   (data["subject"], data["body"], data["audience"], data["send_at"]))
    flash(f"Message programmé : {len(people)} parent(s) le recevront"
          + (f" ; {skipped} membre(s) sans adresse e-mail seront ignorés." if skipped else "."), "success")
    if not mailer.smtp_configured(current_app.config):
        flash("Attention : le serveur e-mail (SMTP) n'est pas encore configuré, rien ne partira avant.", "error")
    return redirect(url_for("admin.emails_page"))


@bp.route("/emails/<int:email_id>/cancel", methods=["POST"])
def email_cancel(email_id):
    db = get_db()
    _get_or_404(db.execute("SELECT id FROM scheduled_emails WHERE id = ?", (email_id,)).fetchone())
    with db:
        cur = db.execute("UPDATE scheduled_emails SET status = 'cancelled' WHERE id = ? AND status = 'scheduled'",
                         (email_id,))
    flash("Envoi annulé." if cur.rowcount == 1 else "Ce message n'est plus programmé : rien à annuler.",
          "success" if cur.rowcount == 1 else "error")
    return redirect(url_for("admin.emails_page"))


@bp.route("/emails/test", methods=["POST"])
def email_test():
    """Envoie le message saisi, avec des noms d'exemple, à l'adresse de notification (pour vérifier le rendu)."""
    cfg = current_app.config
    to = mailer.notify_recipient(cfg, setting("notify_email"))
    if not mailer.smtp_configured(cfg):
        flash("Le serveur e-mail (SMTP) n'est pas configuré : voir la page « Configuration » ci-dessous.", "error")
    elif not to:
        flash("Aucune adresse de notification : renseignez-la dans « Contenu du site ».", "error")
    else:
        subject = clean_text(request.form.get("subject")) or "Test Young Engineers"
        body = clean_text(request.form.get("body"), multiline=True) or "Ceci est un message de test."
        mailer.enqueue(get_db(), "test", to,
                       "[TEST] " + mailer.fill_template(subject, "Sami Ben Ali", "Yassine"),
                       mailer.fill_template(body, "Sami Ben Ali", "Yassine"))
        mailer.kick(current_app)
        flash(f"Message de test envoyé à {to} (exemple : parent « Sami Ben Ali », enfant « Yassine »). "
              "Vérifiez aussi le dossier spam.", "success")
    return redirect(url_for("admin.emails_page"))


@bp.route("/emails/outbox/<int:mail_id>/retry", methods=["POST"])
def email_retry(mail_id):
    db = get_db()
    _get_or_404(db.execute("SELECT id FROM email_outbox WHERE id = ?", (mail_id,)).fetchone())
    with db:
        db.execute("UPDATE email_outbox SET status = 'queued', attempts = 0, error = '', "
                   "updated_at = datetime('now') WHERE id = ? AND status = 'failed'", (mail_id,))
    mailer.kick(current_app)
    flash("Nouvel essai lancé.", "success")
    return redirect(url_for("admin.emails_page"))
