'''
Google Drive sync: OAuth (installed-app flow) and manual settings and story JSON sync.
All functions here are blocking; call them with asyncio.to_thread from the UI.
'''

import io
import asyncio
import hashlib
import json
import os
import socket
import sys
import tempfile
import threading
from datetime import datetime, timezone
import httplib2
from cryptography.fernet import Fernet, InvalidToken
from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload
import keyring.errors
import uuid
from constants import APP_DATA_PATH, STORIES_DIRECTORY_PATH
from models.dataclasses.templates import TEMPLATE_DEFAULTS, get_template
from utils.safe_string_checker import return_safe_name

if sys.platform == "win32":
    from win32ctypes.pywin32.pywintypes import error as NativeStorageError
elif sys.platform.startswith("linux"):
    from secretstorage.exceptions import SecretStorageException as NativeStorageError
else:
    NativeStorageError = keyring.errors.KeyringError

# drive.file only grants access to files/folders this app created
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
DRIVE_FOLDER_NAME = "StoryBoard"
FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_DOC_MIME = "application/vnd.google-apps.document"
SETTINGS_FILE_NAME = "settings.json"
STORIES_FOLDER_NAME = "stories"

TOKEN_FILE_NAME = "google_token.json"
TOKEN_PATH = os.path.join(APP_DATA_PATH, TOKEN_FILE_NAME)
CLIENT_SECRET_FILE_NAME = "google_client_secret.json"
BUNDLED_CLIENT_SECRET_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", CLIENT_SECRET_FILE_NAME)
CLIENT_SECRET_PATH = os.path.join(APP_DATA_PATH, CLIENT_SECRET_FILE_NAME)

# Never uploaded, downloaded, or deleted
EXCLUDED_FILES = {TOKEN_FILE_NAME, CLIENT_SECRET_FILE_NAME}


class SecureStorageError(RuntimeError):
    ''' Google credentials could not be protected or recovered. '''


_key_lock = threading.Lock()


def _keyring():
    # Select only native secure stores, not configurable third-party backends.
    try:
        if sys.platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring
            _ = WinVaultKeyring.priority
            return WinVaultKeyring()
        if sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
            _ = Keyring.priority
            return Keyring()
        if sys.platform.startswith("linux"):
            from keyring.backends.SecretService import Keyring
            _ = Keyring.priority
            return Keyring()
    except (ImportError, RuntimeError) as e:
        raise SecureStorageError("The OS credential store is unavailable. Unlock or configure it and try again.") from e
    raise SecureStorageError("Secure Google credential storage is not supported on this platform.")


def _key_name() -> str:
    path = os.path.normcase(os.path.abspath(TOKEN_PATH))
    return hashlib.sha256(os.fsencode(path)).hexdigest()


def _encryption_key(create: bool = False) -> bytes:
    try:
        with _key_lock:
            store = _keyring()
            key = store.get_password("StoryBoard Google Drive", _key_name())
            if key is None:
                if not create:
                    raise SecureStorageError("The Google credential encryption key is missing. Reconnect to Google Drive.")
                key = Fernet.generate_key().decode("ascii")
                store.set_password("StoryBoard Google Drive", _key_name(), key)
        return key.encode("ascii")
    except (keyring.errors.KeyringError, NativeStorageError, OSError, RuntimeError) as e:
        if isinstance(e, SecureStorageError):
            raise
        raise SecureStorageError("The OS credential store is unavailable. Unlock or configure it and try again.") from e


def _read_credentials() -> Credentials | None:
    if not os.path.exists(TOKEN_PATH):
        return None
    with open(TOKEN_PATH, "rb") as f:
        data = f.read()
    legacy = data.lstrip().startswith(b"{")
    if not legacy:
        try:
            data = Fernet(_encryption_key()).decrypt(data)
        except (InvalidToken, ValueError) as e:
            raise SecureStorageError("Google credentials cannot be decrypted. Reconnect to Google Drive.") from e
    creds = Credentials.from_authorized_user_info(json.loads(data), SCOPES)
    if legacy:
        _save_credentials(creds, allow_key_creation=True)
    return creds


def _load_credentials() -> Credentials | None:
    ''' Loads saved credentials, refreshing them if expired. Returns None if unavailable/invalid '''
    try:
        creds = _read_credentials()
    except ValueError as e:
        print(f"Google credentials invalid: {e}")
        return None
    if creds is None:
        return None
    if creds.valid:
        return creds
    if not creds.refresh_token:
        return None
    creds.refresh(Request())
    _save_credentials(creds)
    return creds


def _save_credentials(creds: Credentials, allow_key_creation: bool = False) -> None:
    directory = os.path.dirname(TOKEN_PATH)
    os.makedirs(directory, exist_ok=True)
    create = allow_key_creation or not os.path.exists(TOKEN_PATH)
    encrypted = Fernet(_encryption_key(create=create)).encrypt(creds.to_json().encode("utf-8"))
    fd, temp_path = tempfile.mkstemp(prefix=".google-token-", dir=directory)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(encrypted)
        os.replace(temp_path, TOKEN_PATH)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def is_authenticated() -> bool:
    ''' Local check only (works offline): True if saved credentials exist that can be used or refreshed '''
    try:
        creds = _read_credentials()
        if creds is None:
            return False
        return bool(creds.valid or (creds.refresh_token and creds.client_id and creds.client_secret and creds.token_uri))
    except (OSError, ValueError, SecureStorageError) as e:
        print(f"Could not load Google credentials: {e}")
        return False


def _client_config(client_id: str, client_secret: str) -> dict:
    return {"installed": {
        "client_id": client_id,
        "client_secret": client_secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": ["http://localhost"],
    }}


def ensure_client_secret_file() -> str:
    ''' Returns a usable OAuth client secret path, creating it in the app data folder if missing.
    Sources, in order: bundled assets file, GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET env vars.
    If neither exists, writes a placeholder template to fill in and raises FileNotFoundError '''
    if os.path.exists(BUNDLED_CLIENT_SECRET_PATH):
        return BUNDLED_CLIENT_SECRET_PATH

    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if client_id and client_secret:
        os.makedirs(APP_DATA_PATH, exist_ok=True)
        with open(CLIENT_SECRET_PATH, "w", encoding="utf-8") as f:
            json.dump(_client_config(client_id, client_secret), f, indent=2)
        return CLIENT_SECRET_PATH

    if os.path.exists(CLIENT_SECRET_PATH):
        try:
            with open(CLIENT_SECRET_PATH, "r", encoding="utf-8") as f:
                cid = json.load(f).get("installed", {}).get("client_id", "")
            if cid and not cid.startswith("YOUR_"):
                return CLIENT_SECRET_PATH
        except (OSError, ValueError):
            pass
    else:
        os.makedirs(APP_DATA_PATH, exist_ok=True)
        with open(CLIENT_SECRET_PATH, "w", encoding="utf-8") as f:
            json.dump(_client_config("YOUR_CLIENT_ID", "YOUR_CLIENT_SECRET"), f, indent=2)

    raise FileNotFoundError(
        f"Google sign-in isn't configured. Put your OAuth client ID and secret in {CLIENT_SECRET_PATH} "
        "(or set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)."
    )


def authenticate() -> bool:
    ''' Opens the browser for Google sign-in. Blocks until the user finishes or closes the flow '''
    # Not using google_auth_oauthlib: its flow module imports wsgiref at import time,
    # which the packaged macOS Python runtime lacks
    import webbrowser
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from requests_oauthlib import OAuth2Session

    with open(ensure_client_secret_file(), "r", encoding="utf-8") as f:
        client = json.load(f)
        client = client.get("installed") or client["web"]

    captured: dict[str, str] = {}

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captured["path"] = self.path
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><body>Sign-in complete. You can close this tab and return to StoryBoard.</body></html>")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    try:
        redirect_uri = f"http://127.0.0.1:{server.server_port}/"
        session = OAuth2Session(client["client_id"], scope=SCOPES, redirect_uri=redirect_uri)
        auth_url, _ = session.authorization_url(client["auth_uri"], access_type="offline", prompt="consent")
        webbrowser.open(auth_url)
        server.handle_request()
    finally:
        server.server_close()

    # Loopback redirect is plain http; oauthlib refuses that unless told otherwise
    os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")
    token = session.fetch_token(
        client["token_uri"],
        authorization_response=redirect_uri.rstrip("/") + captured.get("path", ""),
        client_secret=client["client_secret"],
    )
    if not token.get("refresh_token"):
        raise RuntimeError("Google did not provide a refresh token. Please reconnect to Google Drive.")
    expiry = datetime.fromtimestamp(token["expires_at"], timezone.utc).replace(tzinfo=None) if token.get("expires_at") else None
    creds = Credentials(
        token=token["access_token"],
        refresh_token=token.get("refresh_token"),
        token_uri=client["token_uri"],
        client_id=client["client_id"],
        client_secret=client["client_secret"],
        scopes=SCOPES,
        expiry=expiry,
    )
    _save_credentials(creds, allow_key_creation=True)
    return True


def _service():
    creds = _load_credentials()
    if creds is None:
        raise PermissionError("Not authenticated with Google")
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _list_all(service) -> dict[str, list[dict]]:
    ''' Every non-trashed item this app can see, grouped by parent folder id '''
    children: dict[str, list[dict]] = {}
    token = None
    while True:
        res = service.files().list(
            q="trashed = false", fields="nextPageToken, files(id, name, mimeType, parents, webViewLink)",
            pageSize=1000, pageToken=token,
        ).execute()
        for item in res.get("files", []):
            for parent in item.get("parents", []):
                children.setdefault(parent, []).append(item)
        token = res.get("nextPageToken")
        if not token:
            return children


def _find_root(service) -> str | None:
    q = f"name = '{DRIVE_FOLDER_NAME}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    files = service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", [])
    return files[0]["id"] if files else None


def _create_folder(service, name: str, parent_id: str | None) -> str:
    body = {"name": name, "mimeType": FOLDER_MIME}
    if parent_id:
        body["parents"] = [parent_id]
    return service.files().create(body=body, fields="id").execute()["id"]


def _trash(service, item_id: str) -> None:
    service.files().update(fileId=item_id, body={"trashed": True}).execute()


def _push_dir(service, children: dict, local_dir: str, folder_id: str, is_root: bool) -> int:
    count = 0
    remote = {}
    duplicates = {}
    for item in children.get(folder_id, []):
        if item["mimeType"] == FOLDER_MIME:
            remote.setdefault(item["name"], item)
        elif not _is_json_file(item):
            continue
        elif item["name"] in remote and remote[item["name"]]["mimeType"] != FOLDER_MIME:
            duplicates.setdefault(item["name"], []).append(item)
        else:
            remote.setdefault(item["name"], item)

    local_names = set()
    for entry in os.scandir(local_dir):
        if (is_root and entry.name in EXCLUDED_FILES) or entry.name.endswith(".tmp"):
            continue
        if entry.is_dir():
            local_names.add(entry.name)
            existing = remote.get(entry.name)
            if existing is not None and existing["mimeType"] != FOLDER_MIME:
                raise FileExistsError(f"A cloud JSON file conflicts with the folder {entry.path}")
            sub_id = existing["id"] if existing else _create_folder(service, entry.name, folder_id)
            count += _push_dir(service, children, entry.path, sub_id, False)
        elif entry.is_file() and entry.name.lower().endswith(".json"):
            local_names.add(entry.name)
            with open(entry.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("tag") == "google_doc":
                duplicates.pop(entry.name, None)
                continue
            existing = remote.get(entry.name)
            if existing is not None and existing["mimeType"] == FOLDER_MIME:
                raise FileExistsError(f"A cloud folder conflicts with the JSON file {entry.path}")
            media = MediaFileUpload(entry.path, resumable=False)
            if existing is not None:
                service.files().update(fileId=existing["id"], media_body=media).execute()
            else:
                service.files().create(body={"name": entry.name, "parents": [folder_id]}, media_body=media, fields="id").execute()
            count += 1

    for name, item in remote.items():
        if name not in local_names:
            if item["mimeType"] == FOLDER_MIME:
                _remove_remote_json(service, children, item["id"])
            else:
                _trash(service, item["id"])
    for items in duplicates.values():
        for item in items:
            _trash(service, item["id"])
    return count


def _is_json_file(item: dict) -> bool:
    return (item["name"].lower().endswith(".json")
            and not item["mimeType"].startswith("application/vnd.google-apps."))


def _remove_remote_json(service, children: dict, folder_id: str) -> None:
    for item in children.get(folder_id, []):
        if item["mimeType"] == FOLDER_MIME:
            _remove_remote_json(service, children, item["id"])
        elif _is_json_file(item):
            _trash(service, item["id"])


def _ensure_folder(service, children: dict, parent_id: str, name: str) -> str:
    for item in children.get(parent_id, []):
        if item["name"] == name and item["mimeType"] == FOLDER_MIME:
            return item["id"]
    folder_id = _create_folder(service, name, parent_id)
    children.setdefault(parent_id, []).append({"id": folder_id, "name": name, "mimeType": FOLDER_MIME})
    return folder_id


def _settings_with_templates(settings_data: dict) -> dict:
    data = settings_data.copy()
    for widget_type in TEMPLATE_DEFAULTS:
        get_template(data, widget_type)
    return data


def _upload_settings(service, children: dict, root_id: str, settings_data: dict) -> None:
    ''' Uploads settings.json to the Drive root, leaving out the device specific 'page' settings '''
    data = {k: v for k, v in _settings_with_templates(settings_data).items() if k != "page"}
    media = MediaIoBaseUpload(io.BytesIO(json.dumps(data, indent=4).encode("utf-8")), mimetype="application/json", resumable=False)
    existing = [i for i in children.get(root_id, []) if i["name"] == SETTINGS_FILE_NAME and i["mimeType"] != FOLDER_MIME]
    if existing:
        service.files().update(fileId=existing[0]["id"], media_body=media).execute()
        for duplicate in existing[1:]:
            _trash(service, duplicate["id"])
    else:
        service.files().create(body={"name": SETTINGS_FILE_NAME, "parents": [root_id]}, media_body=media, fields="id").execute()


def push_settings(settings_data: dict) -> int:
    ''' Uploads all settings except 'page'. Returns the number of files uploaded '''
    service = _service()
    children = _list_all(service)
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    _upload_settings(service, children, root_id, settings_data)
    return 1


def push_story(story_dir: str) -> int:
    ''' Mirrors story JSON files to the cloud, excluding Google Doc widgets. '''
    service = _service()
    children = _list_all(service)
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    stories_id = _ensure_folder(service, children, root_id, STORIES_FOLDER_NAME)
    story_id = _ensure_folder(service, children, stories_id, os.path.basename(os.path.normpath(story_dir)))
    return _push_dir(service, children, story_dir, story_id, False)


def create_doc(story_dir: str, title: str) -> dict:
    ''' Creates a blank Google Doc in the story's cloud-only docs folder. '''
    if not isinstance(story_dir, str) or not story_dir.strip():
        raise ValueError("The story has no directory path.")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("The document must have a title.")
    if title in (".", "..") or "/" in title or "\\" in title:
        raise ValueError("The document title cannot be a path or contain slashes.")

    service = _service()
    children = _list_all(service)
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    stories_id = _ensure_folder(service, children, root_id, STORIES_FOLDER_NAME)
    story_id = _ensure_folder(service, children, stories_id, os.path.basename(os.path.normpath(story_dir)))
    docs_id = _ensure_folder(service, children, story_id, "docs")

    return service.files().create(
        body={"name": title, "parents": [docs_id], "mimeType": GOOGLE_DOC_MIME},
        fields="id, webViewLink",
    ).execute()


def rename_doc(file_id: str, title: str) -> None:
    ''' Renames a Google Doc in the cloud. '''
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("The document file ID is missing.")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("The document must have a title.")
    if title in (".", "..") or "/" in title or "\\" in title:
        raise ValueError("The document title cannot be a path or contain slashes.")

    service = _service()
    service.files().update(fileId=file_id, body={"name": title}).execute()


def delete_doc(file_id: str) -> None:
    ''' Deletes (trashes) a Google Doc in the cloud. '''
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("The document file ID is missing.")

    service = _service()
    _trash(service, file_id)


def push_all(settings_data: dict, story_dir: str | None = None) -> int:
    ''' Pushes settings (minus 'page') and, if given, the current story '''
    service = _service()
    children = _list_all(service)
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    _upload_settings(service, children, root_id, settings_data)
    count = 1
    if story_dir and os.path.isdir(story_dir):
        stories_id = _ensure_folder(service, children, root_id, STORIES_FOLDER_NAME)
        story_id = _ensure_folder(service, children, stories_id, os.path.basename(os.path.normpath(story_dir)))
        count += _push_dir(service, children, story_dir, story_id, False)
    return count


async def push_cloud(app) -> int:
    ''' Pushes all settings (except 'page') and the active story to Google Drive. Raises on failure '''
    story_dir = app.settings.story.data.get('directory_path') if app.settings.story else None
    if app.settings.story:
        await app.settings.story.save_file()
    await app.settings.save_file()
    return await asyncio.to_thread(push_all, app.settings.data, story_dir)


async def pull_cloud(app) -> int:
    ''' Pulls settings (keeping this device's 'page' settings) and stories from Google Drive. Raises on failure '''
    cloud_settings, count = await asyncio.to_thread(pull_all)
    if cloud_settings is not None:
        cloud_settings['page'] = app.settings.data.get('page', {})
        app.settings.data = cloud_settings
        await app.settings.save_file()
    return count


def _collect_remote(service, children: dict, folder_id: str, rel: str, files: dict, dirs: set, documents: list) -> None:
    for item in children.get(folder_id, []):
        if (item["mimeType"] not in (FOLDER_MIME, GOOGLE_DOC_MIME) and not _is_json_file(item)
                and not item["name"].lower().endswith(".docx")):
            continue
        if item["name"] in ("", ".", "..") or "/" in item["name"] or "\\" in item["name"]:
            raise ValueError(f"Invalid cloud item name: {item['name']!r}")
        item_rel = os.path.join(rel, item["name"]) if rel else item["name"]
        if item["mimeType"] == FOLDER_MIME:
            dirs.add(item_rel)
            _collect_remote(service, children, item["id"], item_rel, files, dirs, documents)
        elif _is_json_file(item):
            if item_rel in files:
                raise ValueError(f"Duplicate cloud JSON file: {item_rel}")
            data = service.files().get_media(fileId=item["id"]).execute()
            parsed = json.loads(data.decode("utf-8"))
            if not isinstance(parsed, dict) or parsed.get("tag") != "google_doc":
                files[item_rel] = data
        elif item["mimeType"] == GOOGLE_DOC_MIME or item["name"].lower().endswith(".docx"):
            documents.append((rel, item))


def _write_story_files(story_dir: str, files: dict, dirs: set, documents: list) -> int:
    for rel, item in documents:
        folder = rel if rel == "content" or rel.startswith("content" + os.sep) else os.path.join("content", rel)
        title = item["name"] if item["mimeType"] == GOOGLE_DOC_MIME else item["name"][:-5]
        widget_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "google-drive:" + item["id"]))
        safe_title = return_safe_name(title)[:150].rstrip(" .") or "untitled"
        filename = f"{safe_title}_google_doc_{widget_id}.json"
        path = os.path.join(folder, filename)
        if path in files:
            raise FileExistsError(f"A cloud JSON file conflicts with the Google Doc widget: {path}")
        data = {
            "id": widget_id,
            "title": title,
            "tag": "google_doc",
            "directory_path": os.path.join(story_dir, folder),
            "visible": False,
            "color": "primary",
            "link": item.get("webViewLink") or f"https://drive.google.com/file/d/{item['id']}/view",
        }
        files[path] = json.dumps(data, indent=4).encode("utf-8")

    for rel, data in files.items():
        parsed = json.loads(data.decode("utf-8"))
        if isinstance(parsed, dict) and parsed.get("tag"):
            parsed["directory_path"] = os.path.join(story_dir, os.path.dirname(rel))
            if parsed["tag"] == "story":
                parsed["content_directory_path"] = os.path.join(story_dir, "content")
            files[rel] = json.dumps(parsed, indent=4).encode("utf-8")

    os.makedirs(story_dir, exist_ok=True)
    for root, _, names in os.walk(story_dir):
        for name in names:
            if name.lower().endswith(".json"):
                os.remove(os.path.join(root, name))
    for rel in dirs:
        os.makedirs(os.path.join(story_dir, rel), exist_ok=True)
    for rel, data in files.items():
        path = os.path.join(story_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    return len(files)


def pull_all() -> tuple[dict | None, int]:
    '''
    Downloads cloud settings and story JSON files; local-only stories and non-JSON files are kept.
    Returns (cloud settings or None, number of story files written). Nothing local changes if a download fails.
    '''
    service = _service()
    root_id = _find_root(service)
    if root_id is None:
        raise FileNotFoundError("No 'StoryBoard' folder was found in your Google Drive. Push to the cloud first.")

    children = _list_all(service)
    settings_data = _get_settings(service, children, root_id)
    stories_id = None
    for item in children.get(root_id, []):
        if item["name"] == STORIES_FOLDER_NAME and item["mimeType"] == FOLDER_MIME:
            stories_id = item["id"]

    stories = []
    for item in children.get(stories_id, []):
        if item["mimeType"] != FOLDER_MIME:
            continue
        name = item["name"]
        if name in ("", ".", "..") or "/" in name or "\\" in name:
            raise ValueError(f"Invalid cloud story name: {name!r}")
        files, dirs, documents = {}, set(), []
        _collect_remote(service, children, item["id"], "", files, dirs, documents)
        stories.append((os.path.join(STORIES_DIRECTORY_PATH, name), files, dirs, documents))
    count = sum(_write_story_files(*story) for story in stories)
    return settings_data, count


def _get_settings(service, children: dict, root_id: str) -> dict | None:
    for item in children.get(root_id, []):
        if item["name"] == SETTINGS_FILE_NAME and item["mimeType"] != FOLDER_MIME:
            data = json.loads(service.files().get_media(fileId=item["id"]).execute().decode("utf-8"))
            return _settings_with_templates(data)
    return None


def pull_settings() -> dict:
    ''' Downloads the cloud settings. Raises FileNotFoundError if none were pushed yet '''
    service = _service()
    root_id = _find_root(service)
    settings_data = _get_settings(service, _list_all(service), root_id) if root_id else None
    if settings_data is None:
        raise FileNotFoundError("No settings were found in your Google Drive. Push your settings first.")
    return settings_data


def pull_story(story_dir: str) -> int:
    ''' Replaces local story JSON files and rebuilds widgets from cloud documents. '''
    service = _service()
    root_id = _find_root(service)
    story_name = os.path.basename(os.path.normpath(story_dir))
    children = _list_all(service)
    stories_id = next((i["id"] for i in children.get(root_id, []) if i["name"] == STORIES_FOLDER_NAME and i["mimeType"] == FOLDER_MIME), None) if root_id else None
    story_id = next((i["id"] for i in children.get(stories_id, []) if i["name"] == story_name and i["mimeType"] == FOLDER_MIME), None) if stories_id else None
    if story_id is None:
        raise FileNotFoundError("This story was not found in your Google Drive. Push it first.")

    files: dict[str, bytes] = {}
    dirs: set[str] = set()
    documents: list = []
    _collect_remote(service, children, story_id, "", files, dirs, documents)
    return _write_story_files(story_dir, files, dirs, documents)


async def push_story_cloud(app, story) -> int:
    ''' Pushes only the given story to Google Drive. Raises on failure '''
    if story is None:
        raise ValueError("No story is open.")
    await story.save_file()
    return await asyncio.to_thread(push_story, story.data.get('directory_path'))


async def pull_story_cloud(app, story_id: str):
    ''' Pulls only the story with this id from Google Drive, replacing the local copy, and registers it. Raises on failure '''
    existing = app.stories.get(story_id)
    story_dir = existing.data.get('directory_path') if existing else os.path.join(STORIES_DIRECTORY_PATH, story_id)
    await asyncio.to_thread(pull_story, story_dir)

    story_file = next((f for f in os.listdir(story_dir) if f.endswith(".json")), None)
    if story_file is None:
        raise FileNotFoundError("The cloud copy of this story has no story file.")
    with open(os.path.join(story_dir, story_file), "r", encoding='utf-8') as f:
        data = json.load(f)

    # Paths saved on another device are not valid here
    data['id'] = data.get('id', story_id)
    data['directory_path'] = story_dir
    data['content_directory_path'] = os.path.join(story_dir, "content")

    from models.views.story import Story
    story = Story(data.get('title', story_id), data)
    app.stories[data['id']] = story
    return story


def list_cloud_stories() -> list[dict]:
    '''
    Returns [{'id', 'title'}] for every story in the cloud, reading only each story's metadata file (stories/<id>/<id>_metadata.json).
    Falls back to <id>.json, which is the story file the app writes. Stories with unreadable metadata are skipped.
    '''
    service = _service()
    root_id = _find_root(service)
    if root_id is None:
        return []
    stories_id = next(iter(service.files().list(
        q=f"'{root_id}' in parents and name = '{STORIES_FOLDER_NAME}' and mimeType = '{FOLDER_MIME}' and trashed = false",
        fields="files(id)", pageSize=1).execute().get("files", [])), {}).get("id")
    if stories_id is None:
        return []

    folders = []
    token = None
    while True:
        res = service.files().list(
            q=f"'{stories_id}' in parents and mimeType = '{FOLDER_MIME}' and trashed = false",
            fields="nextPageToken, files(id, name)", pageSize=1000, pageToken=token).execute()
        folders.extend(res.get("files", []))
        token = res.get("nextPageToken")
        if not token:
            break

    stories = []
    for folder in folders:
        name = folder["name"]
        if "'" in name:
            continue
        candidates = [f"{name}_metadata.json", f"{name}.json"]
        q = f"'{folder['id']}' in parents and mimeType != '{FOLDER_MIME}' and trashed = false and (name = '{candidates[0]}' or name = '{candidates[1]}')"
        files = service.files().list(q=q, fields="files(id, name)", pageSize=10).execute().get("files", [])
        files.sort(key=lambda f: candidates.index(f["name"]))
        if not files:
            continue
        try:
            data = json.loads(service.files().get_media(fileId=files[0]["id"]).execute().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        stories.append({"id": name, "title": data.get("title") or name})
    return stories


def _find_story_folder(service, story_id: str) -> str | None:
    ''' Id of this story's folder in the cloud, or None. Uses targeted queries instead of listing everything '''
    if "'" in story_id:
        return None
    root_id = _find_root(service)
    if root_id is None:
        return None
    def first(parent: str, name: str) -> str | None:
        q = f"'{parent}' in parents and name = '{name}' and mimeType = '{FOLDER_MIME}' and trashed = false"
        files = service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", [])
        return files[0]["id"] if files else None
    stories_id = first(root_id, STORIES_FOLDER_NAME)
    return first(stories_id, story_id) if stories_id else None


def push_story_if_in_cloud(story_dir: str) -> bool:
    ''' Re-pushes a story only if it already exists in the cloud (used after renames). Returns True if pushed '''
    service = _service()
    if _find_story_folder(service, os.path.basename(os.path.normpath(story_dir))) is None:
        return False
    push_story(story_dir)
    return True


def delete_story(story_id: str) -> bool:
    ''' Trashes the story's cloud folder if it exists. Returns True if something was deleted '''
    service = _service()
    folder_id = _find_story_folder(service, story_id)
    if folder_id is None:
        return False
    _trash(service, folder_id)
    return True


def disconnect() -> None:
    ''' Forgets the saved Google credentials on this device '''
    if os.path.exists(TOKEN_PATH):
        os.remove(TOKEN_PATH)
    try:
        store = _keyring()
        if store.get_password("StoryBoard Google Drive", _key_name()) is not None:
            store.delete_password("StoryBoard Google Drive", _key_name())
    except (keyring.errors.KeyringError, NativeStorageError, OSError, RuntimeError) as e:
        if isinstance(e, SecureStorageError):
            raise
        raise SecureStorageError("The OS credential store is unavailable. Unlock or configure it and try again.") from e


def describe_error(ex: Exception) -> str:
    ''' Turns a cloud failure into a message the user can act on '''
    if isinstance(ex, (ConnectionError, TimeoutError, socket.gaierror, socket.timeout, httplib2.ServerNotFoundError, TransportError)):
        return "No internet connection. Check your connection and try again."
    if isinstance(ex, RefreshError):
        return "Your Google connection expired. Please reconnect to Google Drive."
    if isinstance(ex, PermissionError):
        return "Not connected to Google Drive."
    if isinstance(ex, FileNotFoundError):
        return str(ex)
    if isinstance(ex, HttpError):
        status = getattr(ex.resp, "status", None)
        if status in (401, 403):
            return "Google Drive denied access (or the quota was exceeded). Try reconnecting."
        return f"Google Drive error ({status})."
    if isinstance(ex, OSError) and ex.errno is None and "getaddrinfo" in str(ex):
        return "No internet connection. Check your connection and try again."
    return f"Google Drive error: {ex}"
