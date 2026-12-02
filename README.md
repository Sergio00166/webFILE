# webFILE

### Lightweight self-hosted remote file access

A lightweight Python-based web server designed for remote access to files over the internet.

Unlike full cloud platforms, webFILE focuses on simplicity, low resource usage, and direct filesystem access. It provides a minimalist web interface for browsing, streaming, uploading, downloading, and managing files without requiring a database or complex infrastructure.

Features include multimedia playback, ACL-based permissions, uploads, file management, and plugin support.

---

## Table of Contents

- [Why webFILE?](#why-webfile)
- [Features](#features)
  - [Overview](#overview)
  - [Multimedia Streaming](#multimedia-streaming)
  - [ACL & User Management](#acl--user-management)
- [Setup](#setup)
  - [Requirements](#requirements)
  - [Configuration](#configuration)
  - [Running the Server](#running-the-server)
- [Usage](#usage)
  - [Endpoints](#endpoints)
    - [Authentication](#authentication)
    - [File Access](#file-access)
    - [Video Access](#video-access)
    - [Directory Listings as JSON](#directory-listings-as-json)
  - [Other HTTP Methods](#other-http-methods)
  - [HTML vs .web Extensions](#html-vs-web-extensions)
  - [Official Plugins](#official-plugins)
- [License](#license)

---

## Why webFILE?

- Lightweight and resource-efficient.
- Direct filesystem access.
- No database required.
- Multimedia streaming support.
- Fine-grained ACL permissions.
- Plugin-based customization.
- Designed for self-hosting.
- Minimalist interface focused on file access.

---

## Features

### Overview

webFILE anscoding.
- User and ACL-based access control.
- Fast client-side explorer rendering.
- Intelligent directory listing caching.
- Automatic mount-point detection.
- Optional recursive directory size calculation.

### Multimedia Streaming

- Streams media using browser-native codecs.
- Metadata and subtitle caching minimizes `ffmpeg` invocations.
- Switch audio tracks directly in the browser (requires Experimental Web Platform Features).
- SSA/ASS subtitle support through `JASSUB`.
- On-demand SSA/ASS → WebVTT conversion when JASSUB is unavailable.
- Extracts embedded subtitles and chapter data from `.mkv`, `.mp4`, and similar formats.
- Automatically discovers matching external `.mks` subtitle files.
- Custom video, audio, and photo viewers.

### ACL & User Management

- Managed through `aclmgr.py` in the `scripts/` directory.
- Also accessible from the web console at `/srv/console`.
- ACLs support per-user and per-path permissions:
  - Read-only
  - Read and write
  - Deny access
- User accounts are stored in JSON files configured through `USERS_FILE`.
- ACL definitions are stored in JSON files configured through `ACL_FILE`.
- ACLs and user data are loaded into memory for fast access.
- The default unauthenticated user is `DEFAULT`.
- See the scripts/aclmgr.md.

---

## Setup

### Requirements

#### Server-side

```bash
pip install -r requirements.txt
```

Additional requirements:

- `ffmpeg` must be installed system-wide for multimedia support.
- A `Redis` server is required for session storage and caching.

#### Client-side

- A modern browser released in 2021 or later is recommended.
- Older browsers may experience rendering or compatibility issues.

### Configuration

Configure webFILE through environment variables:

| Variable | Required | Default | Description |
|-----------|----------|----------|-------------|
| SERVE_PATH | Yes | - | Directory to serve |
| ERRLOG_FILE | No | data/error.log | Error log file |
| ACL_FILE | No | data/acl.json | ACL configuration |
| USERS_FILE | No | data/users.json | User database |
| SHOW_DIRSIZE | No | False | Display directory sizes |
| REDIS_PORT | No | 6379 | Redis port |
| REDIS_ADDR | No | 127.0.0.1 | Redis host |
| REDIS_UNIX_SOCK | No | - | Redis Unix socket path |
| SECRET_KEY | No | Auto-generated | Session signing key |

### Running the Server

For development and testing:

```bash
python3 app.py
```

For production deployments, use a WSGI server such as Gunicorn or Granian:

```bash
gunicorn -b 127.0.0.1:8000 app:app -w $(nproc) -t 900
```

### Frontend Compression

The `scripts/compress.py` utility can:

- Minify frontend assets.
- Compress static files.

For Brotli compression support, install the `brotli` command-line tool system-wide.

### Important

> [!WARNING]
> For multi-worker deployments, always set `SECRET_KEY` explicitly.
>
> Large uploads, downloads, and archive generation may require timeouts between 30 minutes and 2 hours depending on file size.
>
> When using NGINX as a reverse proxy, disable request buffering/post-buffering and increase `proxy_read_timeout` to avoid interruptions during long-running operations.

---

## Usage

### Endpoints

webFILE follows a path-based design rather than a traditional REST API. Most operations are performed directly on filesystem paths using query modifiers.

The `/srv/` namespace is reserved for internal server functionality and cannot be used as a directory name inside the served filesystem.

Static assets are available under `/srv/static`.

### Authentication

- `GET /srv/login?redirect=encoded_url`
  - Return the login page.
  - Redirect after successful login or cancellation.

- `POST /srv/login`
  - Authenticate using `username` and `password`.

- `GET /srv/logout`
  - End the current session.

Response codes useful for API consumers:

- `200` → Login successful or logout acknowledged.
- `401` → Invalid credentials or authentication required.

### File Access

#### Download or retrieve content

```text
GET /path?get=file
```

Always returns the file representation:

- Regular files are sent directly.
- Directories are returned as a TAR archive.
- Useful for bypassing the multimedia player pages.

#### Static file mode

```text
GET /path?get=static
```

- Available only for files.
- Disables custom MIME handling.
- Uses the same caching policy as `/srv/static`.
- Primarily intended for plugins.

### Video Access

#### Media information

```text
GET /videopath?get=info
```

Returns:

- Chapter information.
- Subtitle track metadata.
- Previous and next media files.

#### Subtitle extraction

```text
GET /videopath?get=subs_ssa&id=x
```

Returns subtitle track `x` in SSA format.

```text
GET /videopath?get=subs_vtt&id=x
```

Returns subtitle track `x` in WebVTT format.

### Directory Listings as JSON

```text
GET /directory?get=json
```

Returns a JSON directory listing.

- Available only for directories.
- Used by the main explorer and plugins.

Behavior:

- Results follow the server's default sorting order.
- Valid built-in types are:
  - `disk`
  - `directory`
  - `text`
  - `file`
- Additional types can be defined in `app/file_types.json`.

Example response:

```json
[
  {
    "name": "media",
    "type": "directory",
    "mtime": 1750592302.2184954,
    "size": 0
  },
  {
    "name": "something.txt",
    "type": "text",
    "mtime": 1750589251.4473305,
    "size": 9823
  },
  {
    "name": "STORAGE",
    "type": "disk",
    "capacity": 2147483648000,
    "size": 509872014832
  }
]
```

### Other HTTP Methods

webFILE internally uses a subset of WebDAV methods for file and directory operations.

> [!NOTE]
> This is not a full WebDAV implementation.
>
> The `Destination` header must be URL-encoded to support UTF-8 paths.

| Method | Action |
|----------|----------|
| DELETE | Delete a file or directory |
| MKCOL | Create a directory |
| MOVE | Move or rename an item |
| COPY | Copy a file or directory |
| PUT | Upload a file |

### HTML vs .web Extensions

- `.html` files are treated as plain text.
- `.web` files are treated as HTML pages.
- `index.web` automatically replaces the default directory listing.
- `.web` files are served as static files without server-side processing.
- Use `?get=default` to bypass `index.web` and display the normal file listing.

### Official Plugins

Plugins allow custom pages and interface extensions by placing `.web` files inside served directories.

Repository:

https://github.com/Sergio00166/webFILE-plugins

---

## License

Distributed under the GPLv3 License.

See the `LICENSE` file for details.
