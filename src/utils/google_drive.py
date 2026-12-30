'''
Google Drive sync: OAuth (installed-app flow) and manual settings and story JSON sync.
Blocking Drive operations should be called with asyncio.to_thread from the UI.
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
from dataclasses import fields, is_dataclass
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
STORIES_FOLDER_NAME = "Stories"
WARNING_FILE_NAME = "WARNING.txt"
WARNING_TEXT = (
    "Welcome to the StoryBoard Google Drive folder.\n\n"
    "Your Story files all exist in the 'Stories' folder, followed by a sub folder for each story title.\n\n"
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
) -> tuple[bool, str]:
    '''Run a Google Drive action for this observable widget model.'''

    try:
        match action:

            # Creates the google doc in the drive
            case "create":
                document = await _run_google_doc_operation(
                    create_doc,
                    story,
                    title,
                )
                link = document.get("webViewLink") or (
                    f"https://drive.google.com/file/d/{document['id']}/view"
                )
                widget.drive_file_id = document["id"]
                widget.url = link
                await story.save()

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

            case "open_in_browser":
                await ft.UrlLauncher().launch_url(
                    widget_open_url(widget),
                    mode=ft.LaunchMode.EXTERNAL_APPLICATION,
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
        ft.FletException,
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
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    _ensure_warning(service, root_id)
    children = {root_id: _list_children(service, root_id)}
    _upload_settings(service, children, root_id, settings_data)
    return 1


def _story_metadata(story_dir: str) -> str:
    path = os.path.join(story_dir, "metadata.json")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"The story metadata file was not found: {path}")
    return path


def _local_widgets(story_dir: str) -> dict[str, str]:
    widgets_dir = os.path.join(story_dir, "widgets")
    if not os.path.isdir(widgets_dir):
        os.makedirs(widgets_dir)
    files = {}
    for entry in os.scandir(widgets_dir):
        if entry.is_symlink():
            raise ValueError("Story widgets cannot contain symbolic links.")
        if entry.is_file() and entry.name.lower().endswith(".json"):
            with open(entry.path, encoding="utf-8") as widget_file:
                data = json.load(widget_file)
            if not isinstance(data, dict) or not data.get("tag"):
                raise ValueError(f"Invalid widget file: {entry.name}")
            files[entry.name] = entry.path
    return files


def _story_ids(service) -> tuple[str, str]:
    root_id = _find_root(service) or _create_folder(service, DRIVE_FOLDER_NAME, None)
    _ensure_warning(service, root_id)
    root_items = _list_children(service, root_id)
    children = {root_id: root_items}
    return root_id, _ensure_folder(service, children, root_id, STORIES_FOLDER_NAME)


def _story_folder(
    service,
    stories_id: str,
    name: str,
    drive_file_id: str | None = None,
) -> str:
    if drive_file_id:
        item = service.files().get(
            fileId=drive_file_id,
            fields="id, name, mimeType, parents, trashed",
        ).execute()
        if (
            item.get("mimeType") != FOLDER_MIME
            or item.get("trashed")
            or stories_id not in item.get("parents", [])
        ):
            raise ValueError("The story's Google Drive folder is missing or invalid.")
        if item.get("name") != name:
            service.files().update(
                fileId=drive_file_id,
                body={"name": name},
                fields="id",
            ).execute()
        return drive_file_id
    children = {stories_id: _list_children(service, stories_id)}
    return _ensure_folder(service, children, stories_id, name)


def _push_metadata(service, story_id: str, metadata: str, existing: list[dict]) -> None:
    matches = [
        item for item in existing
        if item["name"] == "metadata.json" and _is_json_file(item)
    ]
    media = MediaFileUpload(metadata, resumable=False, mimetype=JSON_MIME)
    if matches:
        service.files().update(fileId=matches[0]["id"], media_body=media).execute()
        for duplicate in matches[1:]:
            _trash(service, duplicate["id"])
    else:
        service.files().create(
            body={"name": "metadata.json", "parents": [story_id]},
            media_body=media,
            fields="id",
        ).execute()


def _push_widgets(
    service,
    widgets_id: str,
    files: dict[str, str],
) -> tuple[list[str], list[str]]:
    remote = _list_children(service, widgets_id)
    old_json = [item["id"] for item in remote if _is_json_file(item)]
    uploaded = []
    try:
        for name, path in files.items():
            result = service.files().create(
                body={"name": name, "parents": [widgets_id]},
                media_body=MediaFileUpload(path, resumable=False, mimetype=JSON_MIME),
                fields="id",
            ).execute()
            uploaded.append(result["id"])
    except Exception:
        for item_id in uploaded:
            _trash(service, item_id)
        raise
    return uploaded, old_json


def _push_story(
    story_dir: str,
    content_dir: str | None = None,
    metadata_name: str | None = None,
    drive_file_id: str | None = None,
) -> tuple[int, str]:
    '''Pushes metadata and flat widget JSON, excluding the docs folder.'''
    del metadata_name
    if content_dir and os.path.normcase(os.path.abspath(content_dir)) != os.path.normcase(
        os.path.abspath(os.path.join(story_dir, "widgets"))
    ):
        raise ValueError("Story widgets must be stored in the widgets folder.")
    metadata_path = _story_metadata(story_dir)
    with open(metadata_path, encoding="utf-8") as metadata_file:
        metadata = json.load(metadata_file)
    if not isinstance(metadata, dict) or metadata.get("tag") != "story":
        raise ValueError("Invalid story metadata.")
    files = _local_widgets(story_dir)
    service = _service()
    _, stories_id = _story_ids(service)
    folder_name = sanitize(metadata.get("title", "")) or os.path.basename(
        os.path.normpath(story_dir)
    )
    story_id = _story_folder(service, stories_id, folder_name, drive_file_id)
    story_items = _list_children(service, story_id)
    children = {story_id: story_items}
    widgets_id = _ensure_folder(service, children, story_id, "widgets")
    _ensure_folder(service, children, story_id, "docs")
    metadata["drive_file_id"] = story_id
    with open(metadata_path, "w", encoding="utf-8") as metadata_file:
        json.dump(metadata, metadata_file, indent=4)
    uploaded, old_widget_ids = _push_widgets(service, widgets_id, files)
    try:
        _push_metadata(service, story_id, metadata_path, story_items)
    except Exception:
        for item_id in uploaded:
            _trash(service, item_id)
        raise
    for item_id in old_widget_ids:
        _trash(service, item_id)
    return len(files) + 1, story_id


def push_story(
    story_dir: str,
    content_dir: str | None = None,
    metadata_name: str | None = None,
    drive_file_id: str | None = None,
) -> int:
    '''Pushes metadata and widget JSON to the story's stable Drive folder.'''
    count, _ = _push_story(
        story_dir,
        content_dir,
        metadata_name,
        drive_file_id,
    )
    return count


def _check_doc_title(title) -> None:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("The document must have a title.")
    if title in (".", "..") or "/" in title or "\\" in title:
        raise ValueError("The document title cannot be a path or contain slashes.")


def create_doc(story, title: str) -> dict:
    '''Creates a Google Doc in the story's docs folder.'''
    _check_doc_title(title)
    service = _service()
    _, stories_id = _story_ids(service)
    folder_id = _story_folder(
        service,
        stories_id,
        sanitize(story.title),
        story.drive_file_id,
    )
    story.drive_file_id = folder_id
    children = {folder_id: _list_children(service, folder_id)}
    _ensure_folder(service, children, folder_id, "widgets")
    docs_id = _ensure_folder(service, children, folder_id, "docs")
    return service.files().create(
        body={"name": title, "parents": [docs_id], "mimeType": GOOGLE_DOC_MIME},
        fields="id, webViewLink",
    ).execute()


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


def _collect_remote_widgets(service, widgets_id: str) -> dict[str, dict]:
    files = {}
    names = set()
    for item in _list_children(service, widgets_id):
        if item["mimeType"] == FOLDER_MIME or not _is_json_file(item):
            continue
        name = item["name"]
        if name in names:
            raise ValueError(f"Duplicate cloud widget file: {name}")
        names.add(name)
        data = service.files().get_media(fileId=item["id"]).execute()
        widget = json.loads(data.decode("utf-8"))
        if not isinstance(widget, dict) or not widget.get("tag"):
            raise ValueError(f"Invalid cloud widget file: {name}")
        files[name] = widget
    return files


def _write_story_files(
    story_dir: str,
    metadata: dict,
    files: dict[str, dict],
) -> int:
    widgets_dir = os.path.join(story_dir, "widgets")
    os.makedirs(widgets_dir, exist_ok=True)
    local_names = {
        entry.name for entry in os.scandir(widgets_dir)
        if entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(".json")
    }
    for name in local_names - files.keys():
        os.remove(os.path.join(widgets_dir, name))
    for name, widget in files.items():
        widget["directory_path"] = widgets_dir
        with open(os.path.join(widgets_dir, name), "w", encoding="utf-8") as widget_file:
            json.dump(widget, widget_file, indent=4)
    os.makedirs(story_dir, exist_ok=True)
    with open(os.path.join(story_dir, "metadata.json"), "w", encoding="utf-8") as metadata_file:
        json.dump(metadata, metadata_file, indent=4)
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
    settings_data = (
        _get_settings(service, {root_id: _list_children(service, root_id)}, root_id)
        if root_id
        else None
    )
    if settings_data is None:
        raise FileNotFoundError("No settings were found in your Google Drive. Push your settings first.")
    return settings_data


def _pull_story(
    story_dir: str,
    content_dir: str | None = None,
    *,
    expected_id: str | None = None,
    drive_file_id: str | None = None,
) -> tuple[int, dict, str]:
    del content_dir
    service = _service()
    root_id = _find_root(service)
    if root_id is None:
        raise FileNotFoundError("The StoryBoard Google Drive folder was not found.")
    _ensure_warning(service, root_id)
    stories = [
        item for item in _list_children(service, root_id)
        if item["name"] == STORIES_FOLDER_NAME and item["mimeType"] == FOLDER_MIME
    ]
    if len(stories) != 1:
        raise ValueError("The cloud Stories folder is missing or duplicated.")
    stories_id = stories[0]["id"]
    story_name = os.path.basename(os.path.normpath(story_dir))
    if drive_file_id:
        story_id = _story_folder_id(service, stories_id, drive_file_id)
    else:
        matches = [
            item for item in _list_children(service, stories_id)
            if item["name"] == story_name and item["mimeType"] == FOLDER_MIME
        ]
        if len(matches) != 1:
            raise FileNotFoundError("This story was not found in your Google Drive. Push it first.")
        story_id = matches[0]["id"]

    story_items = _list_children(service, story_id)
    metadata_items = [
        item for item in story_items
        if item["name"] == "metadata.json" and _is_json_file(item)
    ]
    widget_folders = [
        item for item in story_items
        if item["name"] == "widgets" and item["mimeType"] == FOLDER_MIME
    ]
    if len(metadata_items) != 1 or len(widget_folders) != 1:
        raise ValueError("The cloud story must have one metadata file and one widgets folder.")
    metadata = json.loads(
        service.files().get_media(fileId=metadata_items[0]["id"]).execute().decode("utf-8")
    )
    if not isinstance(metadata, dict) or metadata.get("tag") != "story":
        raise ValueError("Invalid cloud story metadata.")
    if expected_id is not None and metadata.get("id") != expected_id:
        raise ValueError("The cloud story's identity does not match the open story.")
    metadata["drive_file_id"] = story_id
    files = _collect_remote_widgets(service, widget_folders[0]["id"])
    folder_name = sanitize(metadata.get("title", ""))
    if not folder_name:
        raise ValueError("The cloud story metadata has no valid title.")
    target_dir = os.path.join(os.path.dirname(os.path.abspath(story_dir)), folder_name)
    if os.path.normcase(target_dir) != os.path.normcase(os.path.abspath(story_dir)):
        if os.path.exists(target_dir):
            raise FileExistsError(f"A local story already exists at: {target_dir}")
        if os.path.exists(story_dir):
            os.replace(story_dir, target_dir)
    count = _write_story_files(target_dir, metadata, files)
    return count, metadata, target_dir


def _story_folder_id(service, stories_id: str, drive_file_id: str) -> str:
    item = service.files().get(
        fileId=drive_file_id,
        fields="id, mimeType, parents, trashed",
    ).execute()
    if (
        item.get("mimeType") != FOLDER_MIME
        or item.get("trashed")
        or stories_id not in item.get("parents", [])
    ):
        raise FileNotFoundError("The cloud story folder was not found.")
    return drive_file_id


def pull_story(
    story_dir: str,
    content_dir: str | None = None,
    *,
    expected_id: str | None = None,
    drive_file_id: str | None = None,
) -> int:
    '''Replaces local story metadata and widgets, ignoring the docs folder.'''
    count, _, _ = _pull_story(
        story_dir,
        content_dir,
        expected_id=expected_id,
        drive_file_id=drive_file_id,
    )
    return count


async def _push_active_story(story) -> int:
    for widget in story.widgets.values():
        if not await widget.save():
            raise OSError(f"Could not save widget: {widget.title}")
    await story.save()
    story_dir = story.get_directory_path()
    count, drive_file_id = await asyncio.to_thread(
        _push_story,
        story_dir,
        story.get_widgets_directory_path(),
        None,
        story.drive_file_id,
    )
    story.drive_file_id = drive_file_id
    await story.save()
    return count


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
            message = f"Pushed story to Google Drive"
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


async def import_story_cloud(app, story_id: str, drive_file_id: str | None = None):
    ''' Pulls only the story with this id from Google Drive, replacing the local copy, and registers it. Raises on failure '''
    story = await _load_cloud_story(
        app,
        story_id,
        drive_file_id=drive_file_id,
    )
    app.stories[story.id] = story
    return story


async def _load_cloud_story(
    app,
    story_id: str,
    *,
    expected_id: str | None = None,
    drive_file_id: str | None = None,
):
    if not story_id:
        raise ValueError("Invalid story ID.")
    existing = app.stories.get(story_id) or next(
        (
            story for story in app.stories.values()
            if getattr(story, "drive_file_id", None) == story_id
        ),
        None,
    )
    drive_file_id = drive_file_id or (
        getattr(existing, "drive_file_id", None)
        if existing is not None
        else None
    )
    story_dir = (
        existing.get_directory_path()
        if existing is not None
        else os.path.join(STORIES_DIRECTORY_PATH, story_id)
    )
    _, data, _ = await asyncio.to_thread(
        _pull_story,
        story_dir,
        None,
        expected_id=expected_id,
        drive_file_id=drive_file_id,
    )
    from models.views.story import Story
    if is_dataclass(Story):
        allowed = {field.name for field in fields(Story)}
        data = {key: value for key, value in data.items() if key in allowed}
        data["app"] = app
        story = Story(**data)
    else:
        story = Story(data.get('title', story_id), data)
    story.drive_file_id = data["drive_file_id"]
    return story


def list_cloud_stories() -> list[dict]:
    '''Lists cloud stories from metadata without scanning widgets or docs.'''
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

    folders = [
        item for item in _list_children(service, stories_id)
        if item["mimeType"] == FOLDER_MIME
    ]

    stories = []
    for folder in folders:
        metadata_files = [
            item for item in _list_children(service, folder["id"])
            if item["name"] == "metadata.json" and _is_json_file(item)
        ]
        if len(metadata_files) != 1:
            continue
        try:
            data = json.loads(
                service.files().get_media(fileId=metadata_files[0]["id"]).execute().decode("utf-8")
            )
        except (ValueError, UnicodeDecodeError):
            continue
        if not isinstance(data, dict) or not data.get("id"):
            continue
        stories.append({
            "id": data["id"],
            "title": data.get("title") or folder["name"],
            "drive_file_id": folder["id"],
        })
    return stories


def rename_story_folder(drive_file_id: str, new_name: str) -> bool:
    '''Renames a story folder by its stable Drive file ID.'''
    if not drive_file_id:
        return False
    service = _service()
    item = service.files().get(
        fileId=drive_file_id,
        fields="name, mimeType, trashed",
    ).execute()
    if item.get("mimeType") != FOLDER_MIME or item.get("trashed"):
        return False
    if item.get("name") == new_name:
        return False
    service.files().update(
        fileId=drive_file_id,
        body={"name": new_name},
        fields="id",
    ).execute()
    return True


def delete_story(drive_file_id: str) -> bool:
    '''Trashes a story folder by its stable Drive file ID.'''
    if not drive_file_id:
        return False
    service = _service()
    item = service.files().get(
        fileId=drive_file_id,
        fields="mimeType, trashed",
    ).execute()
    if item.get("mimeType") != FOLDER_MIME or item.get("trashed"):
        return False
    _trash(service, drive_file_id)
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
