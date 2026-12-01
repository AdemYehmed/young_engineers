"""Photos des enfants (inscription, fiche membre) : fichiers PRIVÉS sur le disque du serveur.

Contrairement à la galerie, ces photos ne sont jamais publiques : elles ne sont servies qu'à
l'administrateur connecté. Type vérifié par signature, taille limitée, nom aléatoire.
"""
import re
import secrets
import shutil
from pathlib import Path

SIGNATURES = {
    "jpg": lambda h: h.startswith(b"\xff\xd8\xff"),
    "png": lambda h: h.startswith(b"\x89PNG\r\n\x1a\n"),
    "webp": lambda h: h[:4] == b"RIFF" and h[8:12] == b"WEBP",
}
ALIASES = {"jpeg": "jpg"}
MIME = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
NAME_RE = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")
SUBDIR = "children"


class PhotoError(Exception):
    """key = clé de traduction « err.photo_* » (le site public la traduit, l'admin la lit en français)."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key, self.params = key, params


def read_upload(file_storage, max_bytes):
    """Valide l'envoi. Retourne (extension, octets), ou None si aucun fichier. Lève PhotoError."""
    if file_storage is None or not file_storage.filename:
        return None
    name = Path(file_storage.filename).name
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    ext = ALIASES.get(ext, ext)
    data = file_storage.stream.read(max_bytes + 1)
    if not data:
        return None  # champ fichier vide
    if ext not in SIGNATURES:
        raise PhotoError("err.photo_type")
    if len(data) > max_bytes:
        raise PhotoError("err.photo_size", n=max_bytes // (1024 * 1024))
    if not SIGNATURES[ext](data[:16]):
        raise PhotoError("err.photo_content")
    return ext, data


def _dir(media_dir):
    return Path(media_dir) / SUBDIR


def save(media_dir, ext, data):
    directory = _dir(media_dir)
    directory.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(directory).free < 50 * 1024 * 1024:
        raise PhotoError("err.photo_disk")
    filename = f"{secrets.token_hex(16)}.{ext}"
    target = directory / filename
    target.write_bytes(data)
    try:
        target.chmod(0o640)
    except OSError:
        pass
    return filename


def delete(media_dir, filename):
    if filename and NAME_RE.match(filename):
        (_dir(media_dir) / filename).unlink(missing_ok=True)


def copy(media_dir, filename):
    """Copie une photo (la fiche membre garde la sienne même si l'inscription est supprimée)."""
    if not filename or not NAME_RE.match(filename):
        return ""
    source = _dir(media_dir) / filename
    if not source.is_file():
        return ""
    ext = filename.rsplit(".", 1)[1]
    new_name = f"{secrets.token_hex(16)}.{ext}"
    shutil.copyfile(source, _dir(media_dir) / new_name)
    return new_name


def path_for(media_dir, filename):
    if filename and NAME_RE.match(filename):
        p = _dir(media_dir) / filename
        if p.is_file():
            return p
    return None


def mimetype_for(filename):
    return MIME.get(filename.rsplit(".", 1)[-1], "application/octet-stream")


def admin_message(exc):
    """Message en français pour l'administration."""
    from ..i18n import translate
    return translate("fr", exc.key, **exc.params)
