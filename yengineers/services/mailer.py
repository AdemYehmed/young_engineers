"""E-mails : notification d'inscription et messages programmés aux parents.

Tout passe par la table `email_outbox` (file d'attente) :
  * une ligne = un e-mail à envoyer ; elle est « réservée » (queued → sending) avant l'envoi, donc
    plusieurs processus ne peuvent jamais envoyer deux fois le même message ;
  * un échec est réessayé (3 essais), puis marqué « failed » avec la cause, visible dans l'administration ;
  * un petit thread de fond (toutes les 30 s) envoie les messages dus et déclenche les messages programmés.
Le mot de passe SMTP vient uniquement du fichier .env du serveur.
"""
import logging
import smtplib
import ssl
import threading
import time
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formataddr

from ..db import DatabaseErrors, connect
from .registrations import EMAIL_RE, clean_text

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
STALE_MINUTES = 10
TICK_SECONDS = 30
PLACEHOLDERS = ("{parent}", "{child}")


def _utc_now():
    return datetime.utcnow()


def _stamp(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# ----------------------------------------------------------------- envoi SMTP
def smtp_configured(cfg):
    return bool(cfg.get("SMTP_HOST") and cfg.get("SMTP_FROM"))


def build_message(cfg, to, subject, body):
    msg = EmailMessage()
    msg["Subject"] = clean_text(subject)[:200]
    msg["From"] = formataddr(("Young Engineers", cfg["SMTP_FROM"]))
    msg["To"] = to
    msg.set_content(body, charset="utf-8", cte="quoted-printable")  # ASCII sur le fil : accepté par tous les serveurs
    return msg


def send_smtp(cfg, to, subject, body):
    """Envoie un message ; lève une exception en cas d'échec."""
    msg = build_message(cfg, to, subject, body)
    host, port, mode = cfg["SMTP_HOST"], cfg["SMTP_PORT"], cfg["SMTP_SECURITY"]
    context = ssl.create_default_context()
    if mode == "ssl":
        server = smtplib.SMTP_SSL(host, port, timeout=25, context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=25)
    with server:
        if mode == "starttls":
            server.starttls(context=context)
        if cfg.get("SMTP_USER"):
            server.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
        server.send_message(msg)


# ----------------------------------------------------------------- file d'attente
def enqueue(db, kind, to, subject, body, scheduled_id=None):
    to = clean_text(to).lower()
    if not EMAIL_RE.match(to):
        return None
    with db:
        return db.insert(
            "INSERT INTO email_outbox(kind, to_email, subject, body, scheduled_id) VALUES (?,?,?,?,?)",
            (kind, to, clean_text(subject)[:200], body, scheduled_id))


def _recover_stale(db):
    cutoff = _stamp(_utc_now() - timedelta(minutes=STALE_MINUTES))
    with db:
        db.execute("UPDATE email_outbox SET status = 'queued' WHERE status = 'sending' AND updated_at < ?",
                   (cutoff,))
        db.execute("UPDATE scheduled_emails SET status = 'scheduled' WHERE status = 'sending' AND sent_at < ? "
                   "AND NOT EXISTS (SELECT 1 FROM email_outbox o WHERE o.scheduled_id = scheduled_emails.id)",
                   (cutoff,))


def deliver_pending(db, cfg, sender=None, limit=25):
    """Envoie les messages en attente. Retourne (envoyés, échecs)."""
    if sender is None and not smtp_configured(cfg):
        return 0, 0
    sender = sender or (lambda to, subject, body: send_smtp(cfg, to, subject, body))
    _recover_stale(db)
    rows = db.execute("SELECT id FROM email_outbox WHERE status = 'queued' ORDER BY id LIMIT ?",
                      (limit,)).fetchall()
    sent = failed = 0
    for row in rows:
        with db:
            claim = db.execute(
                "UPDATE email_outbox SET status = 'sending', attempts = attempts + 1, "
                "updated_at = datetime('now') WHERE id = ? AND status = 'queued'", (row["id"],))
        if claim.rowcount != 1:
            continue  # un autre processus s'en occupe
        mail = db.execute("SELECT * FROM email_outbox WHERE id = ?", (row["id"],)).fetchone()
        try:
            sender(mail["to_email"], mail["subject"], mail["body"])
        except Exception as exc:  # noqa: BLE001 — toute erreur réseau/SMTP : on note et on réessaie
            reason = f"{type(exc).__name__}: {exc}"[:300]
            final = mail["attempts"] >= MAX_ATTEMPTS
            with db:
                db.execute("UPDATE email_outbox SET status = ?, error = ?, updated_at = datetime('now') WHERE id = ?",
                           ("failed" if final else "queued", reason, mail["id"]))
            failed += 1
            log.warning("E-mail %s : échec (essai %s) : %s", mail["id"], mail["attempts"], reason)
        else:
            with db:
                db.execute("UPDATE email_outbox SET status = 'sent', error = '', sent_at = datetime('now'), "
                           "updated_at = datetime('now') WHERE id = ?", (mail["id"],))
            sent += 1
    return sent, failed


# ----------------------------------------------------------------- notification d'inscription
def notify_recipient(cfg, settings_value):
    return clean_text(settings_value) or cfg.get("NOTIFY_EMAIL", "")


def registration_notice(cfg, reg, group_name):
    """(sujet, corps) de la notification envoyée à l'administrateur."""
    subject = f"Nouvelle inscription : {reg['youth_first_name']} ({reg['age']} ans)"
    lines = [
        "Une nouvelle inscription vient d'arriver sur le site.",
        "",
        f"Enfant      : {reg['youth_first_name']}, {reg['age']} ans",
        f"Groupe      : {group_name or 'à définir'}",
        f"Parent      : {reg['parent_name']}",
        f"Téléphone   : {reg['phone']}",
        f"E-mail      : {reg['email']}",
        f"Photo       : {'oui' if reg['photo'] else 'non'}",
        f"Référence   : {reg['reference']}",
    ]
    if reg["message"]:
        lines += ["", "Message du parent :", reg["message"]]
    if cfg.get("SITE_URL"):
        lines += ["", f"Ouvrir la fiche : {cfg['SITE_URL']}/admin/registrations/{reg['id']}"]
    lines += ["", "Appelez le parent pour confirmer la place, puis cliquez sur « Confirmer et créer le membre »."]
    return subject, "\n".join(lines)


def queue_registration_notice(db, cfg, reg, group_name, settings_value=""):
    """Met en file la notification (rien si aucun destinataire ou SMTP non configuré). Retourne l'id ou None."""
    to = notify_recipient(cfg, settings_value)
    if not to or not smtp_configured(cfg):
        return None
    subject, body = registration_notice(cfg, reg, group_name)
    return enqueue(db, "notification", to, subject, body)


# ----------------------------------------------------------------- messages programmés
def fill_template(text, parent, child):
    """Remplace {parent} et {child} (str.replace : aucun autre texte entre accolades n'est interprété)."""
    return text.replace("{parent}", parent or "Parent").replace("{child}", child or "")


def expand_audience(db, audience):
    """Destinataires d'un message : un par adresse e-mail. Retourne (liste, nombre de membres sans e-mail)."""
    where, params = ["m.status = 'active'"], []
    kind, _, value = (audience or "all").partition(":")
    if kind == "group" and value.isdigit():
        where.append("m.group_id = ?")
        params.append(int(value))
    elif kind == "member" and value.isdigit():
        where.append("m.id = ?")
        params.append(int(value))
    rows = db.execute(
        "SELECT m.id, m.first_name, m.parent_name, m.email FROM members m WHERE " + " AND ".join(where) +
        " ORDER BY m.id", params).fetchall()
    by_email, skipped = {}, 0
    for r in rows:
        email = clean_text(r["email"]).lower()
        if not email or not EMAIL_RE.match(email):
            skipped += 1
            continue
        entry = by_email.setdefault(email, {"email": email, "parent": "", "children": []})
        parent = clean_text(r["parent_name"])
        if parent and parent != "Parent" and not entry["parent"]:
            entry["parent"] = parent
        entry["children"].append(r["first_name"])
    people = [{"email": e["email"], "parent": e["parent"] or "Parent", "child": " / ".join(e["children"])}
              for e in by_email.values()]
    return people, skipped


def audience_label(db, audience):
    kind, _, value = (audience or "all").partition(":")
    if kind == "group" and value.isdigit():
        row = db.execute("SELECT name FROM club_groups WHERE id = ?", (int(value),)).fetchone()
        return f"Groupe {row['name']}" if row else "Groupe supprimé"
    if kind == "member" and value.isdigit():
        row = db.execute("SELECT first_name, last_name FROM members WHERE id = ?", (int(value),)).fetchone()
        return f"Parent de {row['first_name']}" if row else "Membre supprimé"
    return "Tous les parents"


def run_due_scheduled(db, cfg, now=None):
    """Transforme les messages programmés arrivés à l'heure en e-mails individuels. Retourne le nombre traité."""
    now_text = _stamp(now or _utc_now())
    due = db.execute("SELECT id FROM scheduled_emails WHERE status = 'scheduled' AND send_at <= ? ORDER BY send_at, id",
                     (now_text,)).fetchall()
    done = 0
    for row in due:
        with db:
            claim = db.execute("UPDATE scheduled_emails SET status = 'sending', sent_at = datetime('now') "
                               "WHERE id = ? AND status = 'scheduled'",
                               (row["id"],))
        if claim.rowcount != 1:
            continue
        job = db.execute("SELECT * FROM scheduled_emails WHERE id = ?", (row["id"],)).fetchone()
        if not smtp_configured(cfg):
            with db:
                db.execute("UPDATE scheduled_emails SET status = 'failed', error = ? WHERE id = ?",
                           ("Envoi impossible : le serveur e-mail (SMTP) n'est pas configuré.", job["id"]))
            continue
        people, skipped = expand_audience(db, job["audience"])
        with db:  # tout ou rien : jamais de moitié de messages en file
            for p in people:
                db.execute(
                    "INSERT INTO email_outbox(kind, to_email, subject, body, scheduled_id) VALUES (?,?,?,?,?)",
                    ("scheduled", p["email"], fill_template(job["subject"], p["parent"], p["child"])[:200],
                     fill_template(job["body"], p["parent"], p["child"]), job["id"]))
            db.execute("UPDATE scheduled_emails SET status = 'sent', recipients = ?, skipped = ?, "
                       "sent_at = datetime('now'), error = '' WHERE id = ?", (len(people), skipped, job["id"]))
        done += 1
    return done


# ----------------------------------------------------------------- thread de fond
def _tick(app):
    cfg = app.config
    conn = connect(cfg["DATABASE"])
    try:
        run_due_scheduled(conn, cfg)
        deliver_pending(conn, cfg)
    finally:
        conn.close()


def kick(app):
    """Envoi immédiat (thread court) : la notification part en quelques secondes."""
    if app.config.get("TESTING") or not smtp_configured(app.config):
        return

    def work():
        try:
            _tick(app)
        except DatabaseErrors + (OSError,):
            log.exception("Envoi d'e-mails : erreur")

    threading.Thread(target=work, name="ye-mail-kick", daemon=True).start()


def start_worker(app):
    """Thread de fond : vérifie toutes les 30 s les messages dus (aucun cron à installer)."""
    if app.config.get("TESTING") or not app.config.get("EMAIL_WORKER"):
        return None

    def loop():
        time.sleep(10)
        while True:
            try:
                if smtp_configured(app.config):
                    _tick(app)
            except Exception:  # noqa: BLE001 — le thread ne doit jamais s'arrêter
                log.exception("Envoi d'e-mails : erreur")
            time.sleep(TICK_SECONDS)

    thread = threading.Thread(target=loop, name="ye-mail-worker", daemon=True)
    thread.start()
    return thread
