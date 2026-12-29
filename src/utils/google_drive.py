'''
Google Drive sync: OAuth (installed-app flow) and manual settings and story JSON sync.
Blocking Drive operations should be called with asyncio.to_thread from the UI.
'''

import io
import asyncio
import hashlib
import json
import ntpath
import os
import posixpath
import socket
import sys
import tempfile
import threading
from datetime import datetime, timezone
from dataclasses import asdict, fields, is_dataclass
import flet as ft
import flet_shadcn_ui as shad
import httplib2
from cryptography.fernet import Fernet, InvalidToken
from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload
import keyring.errors
from contexts.constants import APP_DATA_PATH, STORIES_DIRECTORY_PATH
from models.data.templates import TEMPLATE_DEFAULTS, get_template
from utils.sanitize import sanitize
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError
import httplib2
import webbrowser
import asyncio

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
JSON_MIME = "application/json"
SETTINGS_FILE_NAME = "settings.json"
STORIES_FOLDER_NAME = "stories"
WARNING_FILE_NAME = "WARNING.txt"
WARNING_TEXT = (
    "Welcome to the StoryBoard Google Drive folder.\n\n"
    "Your Story files all exist in the 'stories' folder, followed by a sub folder for each story title.\n\n"
    "Your widgets are all inside the corresponding 'widgets' folder within each story's folder.\n\n"
    "Any associated Google Docs are inside the 'docs' folder within each story's folder.\n\n"

    "Dos and Do Nots:\n\n"
    " - DO NOT rename, move, or delete any files or folders in this 'StoryBoard' folder. It may cause StoryBoard to no longer see that data correctly, and cause corruption.\n\n"
    " ---------------------------------------------------------\n"
    " - Do open and edit your Docs at anytime - even from outside the StoryBoard app - just remember DO NOT move, rename, or delete them from outside the StoryBoard app.\n\n"

    "\n\n ---------------------------------------------------------\n\n"
    "StoryBoard does not want your data.\n\n"
    "StoryBoard ONLY reads and writes to folders and files inside the StoryBoard folder. If its not inside the StoryBoard folder, StoryBoard can't see it.\n\n"
    "This data is only ever written and stored on your device, or in your drive, so it never touches an external database or program.\n\n"
)

TOKEN_FILE_NAME = "google_token.json"
TOKEN_PATH = os.path.join(APP_DATA_PATH, TOKEN_FILE_NAME)
CLIENT_SECRET_FILE_NAME = "google_client_secret.json"
BUNDLED_CLIENT_SECRET_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", CLIENT_SECRET_FILE_NAME)
CLIENT_SECRET_PATH = os.path.join(APP_DATA_PATH, CLIENT_SECRET_FILE_NAME)

# Never uploaded, downloaded, or deleted
EXCLUDED_FILES = {TOKEN_FILE_NAME, CLIENT_SECRET_FILE_NAME}
GOOGLE_DOC_ACTION_TIMEOUT_SECONDS = 20


class SecureStorageError(RuntimeError):
    ''' Google credentials could not be protected or recovered. '''


class GoogleDocActionTimeoutError(TimeoutError):
    ''' A Google Doc action exceeded its UI time limit. '''


_key_lock = threading.Lock()
_credentials_lock = threading.RLock()


def widget_open_url(widget) -> str:
    if widget.tag == "google_doc":
        if not widget.drive_file_id:
            raise ValueError("The document file ID is missing.")
        return f"https://docs.google.com/document/d/{widget.drive_file_id}/edit"
    return widget.url


async def _run_google_doc_operation(function, *args):
    task = asyncio.create_task(asyncio.to_thread(function, *args))
    done, _ = await asyncio.wait(
        (task,),
        timeout=GOOGLE_DOC_ACTION_TIMEOUT_SECONDS,
    )
    if task not in done:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        raise GoogleDocActionTimeoutError(
            f"The Google Drive action did not finish within {GOOGLE_DOC_ACTION_TIMEOUT_SECONDS} seconds."
        )
    return task.result()


async def run_google_doc_action(
    widget,
    action: str,
    story,
    title: str = "",
    new_directory: str = "",
    
) -> tuple[bool, str]:
    '''Run a Google Drive action for this observable widget model.'''

    # Grab the directory path of the story
    story_dir = story.get_directory_path() if story is not None else ""

    try:
        match action:

            # Creates the google doc in the drive
            case "create":
                if not story_dir:
                    raise ValueError("The story has no directory path.")
                
                document = await _run_google_doc_operation(
                    create_doc,
                    story_dir,
                    title,
                    widget.directory_path,
                )
                link = document.get("webViewLink") or (
                    f"https://drive.google.com/file/d/{document['id']}/view"
                )
                widget.drive_file_id = document["id"]
                widget.url = link

            # Renames the google doc in the drive
            case "rename":
                await _run_google_doc_operation(
                    rename_doc,
                    widget.drive_file_id,
                    title,
                )

            # Deletes the google doc in the drive
            case "delete":
                await _run_google_doc_operation(
                    delete_doc,
                    widget.drive_file_id,
                )

            case _:
                return (False, "Invalid action")
    except GoogleDocActionTimeoutError as error:
        return (False, str(error))
    except (
        OSError,
        ValueError,
        SecureStorageError,
        RefreshError,
        TransportError,
        HttpError,
        httplib2.HttpLib2Error,
    ) as error:
        return (False, describe_error(error))
    return (True, "")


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
    with _credentials_lock:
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
    with _credentials_lock:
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
    with _credentials_lock:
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
    try:
        service = _service()
        _ensure_warning(service, _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None))
    except Exception as error:
        print(f"Connected, but could not prepare the StoryBoard folder: {error}")
    return True


def _service():
    creds = _load_credentials()
    if creds is None:
        raise PermissionError("StoryBoard is not connected to Google Drive")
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


def _list_children(service, folder_id: str) -> list[dict]:
    items = []
    token = None
    while True:
        result = service.files().list(
            q=f"'{folder_id}' in parents and trashed = false",
            fields="nextPageToken, files(id, name, mimeType, parents, webViewLink)",
            pageSize=1000, pageToken=token,
        ).execute()
        items.extend(result.get("files", []))
        token = result.get("nextPageToken")
        if not token:
            return items


def _list_content_tree(service, folder_id: str, children: dict) -> None:
    children[folder_id] = _list_children(service, folder_id)
    for item in children[folder_id]:
        if item["mimeType"] == FOLDER_MIME:
            _list_content_tree(service, item["id"], children)


def _find_root(service) -> str | None:
    q = f"name = '{DRIVE_FOLDER_NAME}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    files = service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", [])
    return files[0]["id"] if files else None


def _ensure_warning(service, root_id: str | None) -> None:
    ''' Makes sure WARNING.txt exists in the StoryBoard root. Never raises: a missing warning must not break a sync '''
    if not root_id:
        return
    try:
        q = (f"'{root_id}' in parents and name = '{WARNING_FILE_NAME}' "
             f"and mimeType != '{FOLDER_MIME}' and trashed = false")
        if service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", []):
            return
        media = MediaIoBaseUpload(io.BytesIO(WARNING_TEXT.encode("utf-8")), mimetype="text/plain", resumable=False)
        service.files().create(body={"name": WARNING_FILE_NAME, "parents": [root_id]}, media_body=media, fields="id").execute()
    except Exception as error:
        print(f"Could not create {WARNING_FILE_NAME}: {error}")


def _create_folder(service, name: str, parent_id: str | None) -> str:
    body = {"name": name, "mimeType": FOLDER_MIME}
    if parent_id:
        body["parents"] = [parent_id]
    return service.files().create(body=body, fields="id").execute()["id"]


def _trash(service, item_id: str) -> None:
    service.files().update(fileId=item_id, body={"trashed": True}).execute()


def _is_json_file(item: dict) -> bool:
    return (item["name"].lower().endswith(".json")
            and not item["mimeType"].startswith("application/vnd.google-apps."))


def _ensure_folder(service, children: dict, parent_id: str, name: str) -> str:
    matches = [item for item in children.get(parent_id, [])
               if item["name"] == name and item["mimeType"] == FOLDER_MIME]
    if len(matches) > 1:
        raise ValueError(f"Duplicate cloud folder: {name}")
    if matches:
        return matches[0]["id"]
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
    _ensure_warning(service, root_id)
    _upload_settings(service, children, root_id, settings_data)
    return 1


def _raise_walk_error(error: OSError) -> None:
    raise error


def _local_content(content_dir: str, validate_json: bool = True) -> tuple[dict, set]:
    if not os.path.isdir(content_dir) or os.path.islink(content_dir):
        raise FileNotFoundError(f"Story content folder not found or is a link: {content_dir}")
    files, dirs = {}, set()
    for root, subdirs, names in os.walk(content_dir, followlinks=False, onerror=_raise_walk_error):
        if any(os.path.islink(os.path.join(root, name)) for name in subdirs + names):
            raise ValueError("Story content cannot contain symbolic links.")
        rel = os.path.relpath(root, content_dir)
        if rel != ".":
            dirs.add(rel)
        for name in names:
            if name.lower().endswith(".json") and name not in EXCLUDED_FILES:
                path = os.path.join(root, name)
                if validate_json:
                    with open(path, encoding="utf-8") as f:
                        json.load(f)
                files[os.path.relpath(path, content_dir)] = path
    return files, dirs


def _pick_metadata(items: list, folder_name: str):
    ''' Chooses the story metadata among a folder's JSON files: metadata.json, else <folder>.json, else the single story_*.json '''
    named = [i for i in items if _is_json_file(i)]
    current = [i for i in named if i["name"] == "metadata.json"]
    if current:
        return current[0] if len(current) == 1 else None
    exact = [i for i in named if i["name"] == f"{folder_name}.json"]
    if exact:
        return exact[0] if len(exact) == 1 else None
    legacy = [i for i in named if i["name"].startswith("story_")]
    return legacy[0] if len(legacy) == 1 else None


def _story_metadata(story_dir: str, preferred: str | None = None) -> str:
    if preferred:
        path = os.path.join(story_dir, preferred)
        if os.path.isfile(path):
            return path
        raise FileNotFoundError(f"The story's metadata file was not found: {path}")
    matches = []
    for entry in os.scandir(story_dir):
        if entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(".json"):
            with open(entry.path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("tag") == "story":
                matches.append(entry.path)
    if len(matches) != 1:
        raise ValueError(f"Expected one story metadata JSON in {story_dir}, found {len(matches)}.")
    return matches[0]


def _content_path(story_dir: str, content_dir: str | None) -> str:
    content = os.path.abspath(content_dir or os.path.join(story_dir, "content"))
    docs = os.path.realpath(os.path.join(story_dir, "docs"))
    resolved = os.path.realpath(content)
    if (os.path.splitdrive(resolved)[0].lower() == os.path.splitdrive(docs)[0].lower()
            and os.path.commonpath([resolved, docs]) in (resolved, docs)):
        raise ValueError("The story content folder must not overlap the docs folder.")
    return content


def _relocate_docs(service, children: dict, files: dict, remote_dirs: dict) -> list[tuple[str, list[str]]]:
    ''' Keeps each Google Doc in the cloud folder matching its widget JSON, so folder renames/moves (and legacy docs/ folders) are healed '''
    moved = []
    for rel, path in files.items():
        try:
            with open(path, encoding="utf-8") as f:
                widget = json.load(f)
            if not isinstance(widget, dict) or widget.get("tag") != "google_doc":
                continue
            doc_id = widget.get("drive_file_id")
            if not isinstance(doc_id, str) or not doc_id:
                raise ValueError(f"The Google Doc widget {rel} has no Drive file ID.")
            folder_id = remote_dirs[os.path.dirname(rel)]
            old_parents = _move_file(service, doc_id, folder_id)
            if old_parents:
                moved.append((doc_id, old_parents))
            for old in old_parents:
                children[old] = [i for i in children.get(old, []) if i["id"] != doc_id]
        except Exception:
            _restore_doc_parents(service, moved)
            raise
    return moved


def _restore_doc_parents(service, moved: list[tuple[str, list[str]]]) -> None:
    for file_id, parents in reversed(moved):
        current = service.files().get(fileId=file_id, fields="parents").execute().get("parents", [])
        service.files().update(
            fileId=file_id,
            addParents=",".join(parents),
            removeParents=",".join(current),
            fields="id",
        ).execute()


def _push_content(service, children: dict, folder_id: str, files: dict, dirs: set) -> int:
    remote_dirs = {"": folder_id}
    old_json = []

    def collect(parent_id, rel):
        seen = set()
        for item in children.get(parent_id, []):
            name = item["name"]
            if item["mimeType"] == FOLDER_MIME:
                if name in seen:
                    raise ValueError(f"Duplicate cloud content folder: {name}")
                seen.add(name)
                sub = os.path.join(rel, name) if rel else name
                remote_dirs[sub] = item["id"]
                collect(item["id"], sub)
            elif _is_json_file(item) and name not in EXCLUDED_FILES:
                old_json.append(item["id"])

    collect(folder_id, "")
    conflicts = set(files) & set(remote_dirs)
    if conflicts:
        raise FileExistsError(f"A cloud folder conflicts with the JSON file {next(iter(conflicts))}")
    for rel in sorted(dirs, key=lambda p: p.count(os.sep)):
        if rel not in remote_dirs:
            parent, name = os.path.split(rel)
            remote_dirs[rel] = _create_folder(service, name, remote_dirs[parent])
    moved_docs = _relocate_docs(service, children, files, remote_dirs)
    uploaded = []
    try:
        for rel, path in files.items():
            parent, name = os.path.split(rel)
            result = service.files().create(
                body={"name": name, "parents": [remote_dirs[parent]]},
                media_body=MediaFileUpload(path, resumable=False), fields="id",
            ).execute()
            uploaded.append(result["id"])
    except Exception:
        for item_id in uploaded:
            _trash(service, item_id)
        _restore_doc_parents(service, moved_docs)
        raise
    for item_id in old_json:
        _trash(service, item_id)
    # Remove obsolete folders only when they contain no preserved files.
    for rel in sorted((p for p in remote_dirs if p and p not in dirs),
                      key=lambda p: p.count(os.sep), reverse=True):
        folder = remote_dirs[rel]
        if all(i["id"] in old_json or
               (i["mimeType"] == FOLDER_MIME and i["id"] not in remote_dirs.values())
               for i in children.get(folder, [])):
            _trash(service, folder)
            del remote_dirs[rel]
    return len(files)


def _push_metadata(service, children: dict, story_id: str, metadata: str) -> None:
    name = os.path.basename(metadata)
    matches = [i for i in children.get(story_id, []) if i["name"] == name and _is_json_file(i)]
    media = MediaFileUpload(metadata, resumable=False)
    if matches:
        service.files().update(fileId=matches[0]["id"], media_body=media).execute()
        for duplicate in matches[1:]:
            _trash(service, duplicate["id"])
    else:
        service.files().create(body={"name": name, "parents": [story_id]}, media_body=media, fields="id").execute()


def push_story(story_dir: str, content_dir: str | None = None, metadata_name: str | None = None) -> int:
    ''' Mirrors story metadata and content JSON to the cloud, preserving other files. '''
    metadata = _story_metadata(story_dir, metadata_name)
    files, dirs = _local_content(_content_path(story_dir, content_dir))
    service = _service()
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    _ensure_warning(service, root_id)
    children = {root_id: _list_children(service, root_id)}
    stories_id = _ensure_folder(service, children, root_id, STORIES_FOLDER_NAME)
    children[stories_id] = _list_children(service, stories_id)
    story_id = _ensure_folder(service, children, stories_id, os.path.basename(os.path.normpath(story_dir)))
    children[story_id] = _list_children(service, story_id)
    content_id = _ensure_folder(service, children, story_id, "content")
    _list_content_tree(service, content_id, children)
    count = _push_content(service, children, content_id, files, dirs)
    _push_metadata(service, children, story_id, metadata)
    return count + 1


def _child_folder(service, parent_id: str, name: str) -> str:
    matches = [i for i in _list_children(service, parent_id) if i["name"] == name and i["mimeType"] == FOLDER_MIME]
    if len(matches) > 1:
        raise ValueError(f"Duplicate cloud folder: {name}")
    return matches[0]["id"] if matches else _create_folder(service, name, parent_id)


def _ensure_path(service, story_dir: str, directory: str) -> str:
    ''' Id of the cloud folder mirroring a local directory inside the story, creating any missing folders '''
    relative = os.path.relpath(directory, story_dir)
    parts = [] if relative == "." else relative.split(os.sep)
    if os.path.isabs(relative) or ".." in parts:
        raise ValueError("The folder must be inside the story folder.")
    folder_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    for name in [STORIES_FOLDER_NAME, os.path.basename(os.path.normpath(story_dir)), *parts]:
        folder_id = _child_folder(service, folder_id, name)
    return folder_id


def _check_doc_title(title) -> None:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("The document must have a title.")
    if title in (".", "..") or "/" in title or "\\" in title:
        raise ValueError("The document title cannot be a path or contain slashes.")


def _move_file(service, file_id: str, folder_id: str) -> list[str]:
    ''' Makes folder_id the file's only parent. Returns the parents it was removed from '''
    document = service.files().get(fileId=file_id, fields="mimeType, parents, trashed").execute()
    if document.get("mimeType") != GOOGLE_DOC_MIME or document.get("trashed"):
        raise ValueError("The referenced file is not an active Google Doc.")
    parents = document.get("parents", [])
    old = [p for p in parents if p != folder_id]
    if old or folder_id not in parents:
        service.files().update(
            fileId=file_id, addParents=folder_id, removeParents=",".join(old), fields="id",
        ).execute()
    return old


def create_doc(story_dir: str, title: str, directory: str | None = None) -> dict:
    ''' Creates a blank Google Doc next to the widget's JSON (same folder, mirrored in the cloud) '''
    if not isinstance(story_dir, str) or not story_dir.strip():
        raise ValueError("The story has no directory path.")
    _check_doc_title(title)

    service = _service()
    folder_id = _ensure_path(service, story_dir, directory or os.path.join(story_dir, "content"))
    return service.files().create(
        body={"name": title, "parents": [folder_id], "mimeType": GOOGLE_DOC_MIME},
        fields="id, webViewLink",
    ).execute()


def move_doc(story_dir: str, file_id: str, new_directory: str) -> None:
    ''' Moves a Google Doc to the cloud folder mirroring new_directory '''
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("The document file ID is missing.")
    service = _service()
    _move_file(service, file_id, _ensure_path(service, story_dir, new_directory))


def rename_doc(file_id: str, title: str) -> None:
    ''' Renames a Google Doc in the cloud. '''
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("The document file ID is missing.")
    _check_doc_title(title)

    service = _service()
    service.files().update(fileId=file_id, body={"name": title}).execute()


def delete_doc(file_id: str) -> None:
    ''' Deletes (trashes) a Google Doc in the cloud. '''
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("The document file ID is missing.")

    service = _service()
    _trash(service, file_id)


def _collect_remote(service, children: dict, folder_id: str, rel: str, files: dict, dirs: set) -> None:
    for item in children.get(folder_id, []):
        if item["mimeType"] != FOLDER_MIME and (not _is_json_file(item) or item["name"] in EXCLUDED_FILES):
            continue
        if item["name"] in ("", ".", "..") or "/" in item["name"] or "\\" in item["name"]:
            raise ValueError(f"Invalid cloud item name: {item['name']!r}")
        item_rel = os.path.join(rel, item["name"]) if rel else item["name"]
        if item["mimeType"] == FOLDER_MIME:
            if item_rel in dirs or item_rel in files:
                raise ValueError(f"Duplicate cloud content path: {item_rel}")
            dirs.add(item_rel)
            _collect_remote(service, children, item["id"], item_rel, files, dirs)
        elif _is_json_file(item):
            if item_rel in files or item_rel in dirs:
                raise ValueError(f"Duplicate cloud content path: {item_rel}")
            data = service.files().get_media(fileId=item["id"]).execute()
            files[item_rel] = json.loads(data.decode("utf-8"))


def _validate_remote_docs(service, files: dict) -> None:
    for rel, data in files.items():
        if not isinstance(data, dict) or data.get("tag") != "google_doc":
            continue
        doc_id = data.get("drive_file_id")
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError(f"The Google Doc widget {rel} has no Drive file ID.")
        document = service.files().get(fileId=doc_id, fields="mimeType, trashed").execute()
        if document.get("mimeType") != GOOGLE_DOC_MIME or document.get("trashed"):
            raise ValueError(f"The Google Doc referenced by {rel} is not active in Google Drive.")


def _rebase_story_metadata(data: dict, story_dir: str, content_dir: str) -> None:
    old_content = data.get("content_directory_path")
    legacy_paths = "directory_path" in data or "content_directory_path" in data
    if not old_content and isinstance(data.get("folders"), dict):
        for folder_path in data["folders"]:
            paths = ntpath if ntpath.splitdrive(folder_path)[0] or "\\" in folder_path else posixpath
            parts = paths.normpath(folder_path).split(paths.sep)
            for index in range(len(parts) - 1):
                if parts[index] == sanitize(data.get("title", "")) and parts[index + 1] == "content":
                    old_content = paths.sep.join(parts[:index + 2])
                    break
            if old_content:
                break
        if data["folders"] and not old_content:
            raise ValueError("Cannot determine the cloud story's original content path.")
    if isinstance(old_content, str):
        paths = ntpath if ntpath.splitdrive(old_content)[0] or "\\" in old_content else posixpath
        folders = data.get("folders")
        if isinstance(folders, dict):
            rebased = {}
            for path, value in folders.items():
                relative = None
                if paths.isabs(path) and paths.splitdrive(path)[0].lower() == paths.splitdrive(old_content)[0].lower():
                    relative = paths.relpath(path, old_content)
                if relative is not None and relative != ".." and not relative.startswith(".." + paths.sep):
                    path = os.path.join(content_dir, *relative.split(paths.sep))
                rebased[path] = value
            data["folders"] = rebased
    if legacy_paths:
        data["directory_path"] = story_dir
        data["content_directory_path"] = content_dir


def _write_story_files(story_dir: str, content_dir: str, metadata_name: str,
                       metadata: dict, files: dict, dirs: set) -> int:
    content_dir = os.path.abspath(content_dir)
    if os.path.lexists(content_dir):
        _local_content(content_dir, validate_json=False)
    _rebase_story_metadata(metadata, story_dir, content_dir)
    metadata_folders = metadata.get("folders")
    if isinstance(metadata_folders, dict):
        for folder_path in metadata_folders:
            if not isinstance(folder_path, str) or not os.path.isabs(folder_path):
                continue
            normalized_folder = os.path.normcase(os.path.abspath(folder_path))
            normalized_content = os.path.normcase(content_dir)
            try:
                inside_content = os.path.commonpath(
                    [normalized_content, normalized_folder]
                ) == normalized_content
            except ValueError:
                inside_content = False
            if inside_content:
                relative = os.path.relpath(folder_path, content_dir)
                if relative != ".":
                    dirs.add(relative)
    for rel in dirs | set(files):
        path = os.path.join(content_dir, rel)
        if os.path.lexists(path) and ((rel in dirs and not os.path.isdir(path)) or
                                      (rel in files and not os.path.isfile(path))):
            raise FileExistsError(f"Local content conflicts with cloud path: {path}")
    for rel, data in files.items():
        if isinstance(data, dict) and data.get("tag"):
            data["directory_path"] = os.path.join(content_dir, os.path.dirname(rel))
    os.makedirs(content_dir, exist_ok=True)
    for root, subdirs, names in os.walk(content_dir, topdown=False, onerror=_raise_walk_error):
        for name in names:
            if name.lower().endswith(".json") and name not in EXCLUDED_FILES:
                os.remove(os.path.join(root, name))
        for name in subdirs:
            path = os.path.join(root, name)
            if not os.listdir(path):
                os.rmdir(path)
    for rel in dirs:
        os.makedirs(os.path.join(content_dir, rel), exist_ok=True)
    for rel, data in files.items():
        path = os.path.join(content_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    os.makedirs(story_dir, exist_ok=True)
    with open(os.path.join(story_dir, metadata_name), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4)
    return len(files) + 1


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
    _ensure_warning(service, root_id)
    settings_data = _get_settings(service, _list_all(service), root_id) if root_id else None
    if settings_data is None:
        raise FileNotFoundError("No settings were found in your Google Drive. Push your settings first.")
    return settings_data


def pull_story(story_dir: str, content_dir: str | None = None, *,
               expected_id: str | None = None) -> int:
    ''' Replaces local content JSON and story metadata, preserving other files. '''
    service = _service()
    root_id = _find_root(service)
    _ensure_warning(service, root_id)
    story_name = os.path.basename(os.path.normpath(story_dir))
    roots = _list_children(service, root_id) if root_id else []
    stories = [i for i in roots if i["name"] == STORIES_FOLDER_NAME and i["mimeType"] == FOLDER_MIME]
    if len(stories) > 1:
        raise ValueError("Duplicate cloud stories folders.")
    story_folders = _list_children(service, stories[0]["id"]) if stories else []
    matches = [i for i in story_folders if i["name"] == story_name and i["mimeType"] == FOLDER_MIME]
    if not matches:
        raise FileNotFoundError("This story was not found in your Google Drive. Push it first.")
    if len(matches) > 1:
        raise ValueError("Duplicate cloud story folders.")

    story_items = _list_children(service, matches[0]["id"])
    picked = _pick_metadata(story_items, story_name)
    metadata_items = [picked] if picked else []
    content_items = [i for i in story_items
                     if i["name"] == "content" and i["mimeType"] == FOLDER_MIME]
    if len(metadata_items) != 1 or len(content_items) != 1:
        raise ValueError("The cloud story must have one metadata file and one content folder.")
    metadata = json.loads(service.files().get_media(fileId=metadata_items[0]["id"]).execute().decode("utf-8"))
    if not isinstance(metadata, dict) or metadata.get("tag") != "story":
        raise ValueError("Invalid cloud story metadata.")
    if expected_id is not None and (
        metadata.get("id") != expected_id
        or os.path.normcase(sanitize(metadata.get("title", ""))) != os.path.normcase(story_name)
    ):
        raise ValueError("The cloud story's identity or title does not match the open story.")
    files: dict = {}
    dirs: set[str] = set()
    children: dict = {}
    _list_content_tree(service, content_items[0]["id"], children)
    _collect_remote(service, children, content_items[0]["id"], "", files, dirs)
    _validate_remote_docs(service, files)
    return _write_story_files(story_dir, _content_path(story_dir, content_dir),
                              metadata_items[0]["name"], metadata, files, dirs)


async def _push_active_story(story) -> int:
    for widget in story.widgets.values():
        if not await widget.save():
            raise OSError(f"Could not save widget: {widget.title}")
    await story.save()
    metadata_name = story.get_filename()
    story_dir = story.get_directory_path()
    content_dir = story.get_widgets_directory_path()
    with open(_story_metadata(story_dir, metadata_name), encoding="utf-8") as f:
        saved_data = json.load(f)
        expected = {f.name: getattr(story, f.name) for f in fields(story) if f.name != "widgets"}
        expected["folders"] = {path: asdict(folder) for path, folder in story.folders.items()}
        expected["app"] = None
        if saved_data != json.loads(json.dumps(expected)):
            raise OSError("Could not save story metadata before pushing.")
    return await asyncio.to_thread(push_story, story_dir, content_dir, metadata_name)


async def _sync_active_story(app, story_id: str, *, pull: bool):
    page = ft.context.page
    if app.cloud_syncing:
        page.show_dialog(shad.Toast("A cloud sync is already in progress.", variant=shad.ToastVariant.DESTRUCTIVE))
        return None
    story = app.get_active_story()
    if story is None or story.id != story_id:
        page.show_dialog(shad.Toast("The active story could not be found.", variant=shad.ToastVariant.DESTRUCTIVE))
        return None

    app.cloud_syncing = True
    paused = False
    try:
        page.show_dialog(
            shad.Dialog(
                title="Pulling changes from your google drive..." if pull
                else "Pushing changes to your google drive...",
                variant=shad.DialogVariant.ALERT,
                modal=True
            )
        )
        if pull:
            story._cloud_pull_in_progress = True
            story.stop_periodic_worker()
            paused = True
            loaded = await _load_cloud_story(app, story_id, expected_id=story.id)
            for story_field in fields(story):
                if story_field.name == "app":
                    continue
                setattr(story, story_field.name, getattr(loaded, story_field.name))
            result = story
            message = "Pulled story from Google Drive"
        else:
            result = await _push_active_story(story)
            message = f"Pushed story to Google Drive ({result} files)"
    except Exception as ex:
        if callable(getattr(page, "pop_dialog", None)):
            page.pop_dialog()
        page.show_dialog(shad.Toast(describe_error(ex), variant=shad.ToastVariant.DESTRUCTIVE))
        return None
    finally:
        try:
            if pull:
                story._cloud_pull_in_progress = False
                if paused and app.get_active_story() is story:
                    story.start_periodic_worker(page)
        finally:
            app.cloud_syncing = False
    if callable(getattr(page, "pop_dialog", None)):
        page.pop_dialog()
    page.show_dialog(shad.Toast(message))
    return result


async def push_story_cloud(app, story_id: str) -> int | None:
    ''' Saves and pushes the active story, showing progress and the result. '''
    return await _sync_active_story(app, story_id, pull=False)


async def pull_story_cloud(app, story_id: str):
    ''' Replaces the active story from Google Drive, showing progress and the result. '''
    return await _sync_active_story(app, story_id, pull=True)


async def import_story_cloud(app, story_id: str):
    ''' Pulls only the story with this id from Google Drive, replacing the local copy, and registers it. Raises on failure '''
    story = await _load_cloud_story(app, story_id)
    app.stories[story.id] = story
    return story


async def _load_cloud_story(app, story_id: str, *, expected_id: str | None = None):
    if not story_id or story_id in (".", "..") or "/" in story_id or "\\" in story_id:
        raise ValueError("Invalid story ID.")
    existing = app.stories.get(story_id) or next(
        (s for s in app.stories.values()
         if os.path.basename(os.path.normpath(s.get_directory_path() if not hasattr(s, "data")
                                               else s.data.get('directory_path'))) == story_id), None)
    modern = existing is not None and not hasattr(existing, "data")
    story_dir = (existing.get_directory_path() if modern else existing.data.get('directory_path')) if existing else os.path.join(STORIES_DIRECTORY_PATH, story_id)
    content_dir = (existing.get_widgets_directory_path() if modern else existing.data.get('content_directory_path')) if existing else None
    if expected_id is None:
        await asyncio.to_thread(pull_story, story_dir, content_dir)
    else:
        await asyncio.to_thread(pull_story, story_dir, content_dir, expected_id=expected_id)

    local_items = [{"name": n, "mimeType": JSON_MIME} for n in os.listdir(story_dir)]
    picked = _pick_metadata(local_items, os.path.basename(os.path.normpath(story_dir)))
    with open(_story_metadata(story_dir, picked["name"] if picked else None), "r", encoding='utf-8') as f:
        data = json.load(f)

    # Paths saved on another device are not valid here
    data['id'] = data.get('id', story_id)
    data['directory_path'] = story_dir
    data['content_directory_path'] = content_dir or os.path.join(story_dir, "content")

    from models.views.story import Story
    if is_dataclass(Story):
        data = {key: value for key, value in data.items() if key in {f.name for f in fields(Story)}}
        data["app"] = app
        story = Story(**data)
    else:
        story = Story(data.get('title', story_id), data)
    return story


def list_cloud_stories() -> list[dict]:
    '''
    Returns [{'id', 'title'}] for cloud stories, reading only their root metadata.
    Prefers <folder>.json and falls back to the legacy <folder>_metadata.json.
    '''
    service = _service()
    root_id = _find_root(service)
    _ensure_warning(service, root_id)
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
        files = service.files().list(
            q=f"'{folder['id']}' in parents and mimeType != '{FOLDER_MIME}' and trashed = false and name contains '.json'",
            fields="files(id, name, mimeType)", pageSize=100).execute().get("files", [])
        picked = _pick_metadata(files, name)
        if picked is None:
            continue
        try:
            data = json.loads(service.files().get_media(fileId=picked["id"]).execute().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        stories.append({"id": name, "title": data.get("title") or name})
    return stories


def _find_story_folder(service, story_id: str) -> str | None:
    ''' Id of this story's folder in the cloud, or None. Uses targeted queries instead of listing everything '''
    root_id = _find_root(service)
    if root_id is None:
        return None
    def first(parent: str, name: str) -> str | None:
        escaped = name.replace("\\", "\\\\").replace("'", "\\'")
        q = f"'{parent}' in parents and name = '{escaped}' and mimeType = '{FOLDER_MIME}' and trashed = false"
        files = service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", [])
        return files[0]["id"] if files else None
    stories_id = first(root_id, STORIES_FOLDER_NAME)
    return first(stories_id, story_id) if stories_id else None


def rename_story_folder(old_name: str, new_name: str) -> bool:
    ''' Renames a story's cloud folder in place (keeps its content and docs). False if it isn't in the cloud '''
    if old_name == new_name:
        return False
    service = _service()
    folder_id = _find_story_folder(service, old_name)
    if folder_id is None:
        return False
    if _find_story_folder(service, new_name) is not None and old_name.lower() != new_name.lower():
        raise FileExistsError(f"A story named '{new_name}' already exists in your Google Drive.")
    service.files().update(fileId=folder_id, body={"name": new_name}, fields="id").execute()
    return True


def push_story_if_in_cloud(story_dir: str) -> bool:
    ''' Updates metadata after a rename, without overwriting cloud content. '''
    service = _service()
    folder_id = _find_story_folder(service, os.path.basename(os.path.normpath(story_dir)))
    if folder_id is None:
        return False
    _push_metadata(service, {folder_id: _list_children(service, folder_id)}, folder_id, _story_metadata(story_dir))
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
    with _credentials_lock:
        try:
            if os.path.exists(TOKEN_PATH):
                os.remove(TOKEN_PATH)
        except OSError as e:
            raise SecureStorageError(f"Could not remove the saved Google credentials: {e}") from e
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
