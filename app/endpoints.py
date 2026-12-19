# Code by Sergio00166

from files_mgr import copy, delfile, handle_upload, mkdir, move
from functions import printerr, safe_path, validate_acl, isAdmin
from functions import get_file_type, autoload_webpage, _TO_POSIX
from flask import redirect, render_template, request, session
from send_file import send_dir, send_file
from aml_parser import acl_mgm_engine
from os.path import isfile
from hashlib import sha256
from os import sep
from views import *

file_map = {
    "video": video,
    "audio": audio,
    "photo": photo,
}
def path_handler(path, ACL, root, user, folder_size):
    path = safe_path(path, root)
    get_mode = request.args.get("get", "")

    # Check ACL for path but still allow root
    rel_path = path[len(root):].translate(_TO_POSIX)
    if rel_path and not validate_acl(rel_path, ACL, user):
        raise PermissionError

    if isfile(path):
        file_type = get_file_type(path)
        static = get_mode == "static"
        headers = {}

        if not (get_mode == "file" or static):
            if request.path.endswith("/"):
                query = request.query_string.decode()
                query = f"?{query}" if query else ""
                return redirect(request.path[:-1] + query)

            if file_type == "webpage":
                headers["Content-Type"] = "text/html; charset=utf8"

            elif file_type in ("text", "source"):
                headers["Content-Type"] = "text/plain; charset=utf8"

            elif file_type in file_map:
                return file_map[file_type](path, ACL, root, user, file_type)

        if static: headers.update({"Cache-Control": "public, max-age=36000"})
        return send_file(path, headers=headers)

    else:
        if get_mode == "file":
            return send_dir(path, ACL, root, user)

        if not (json_mode := get_mode == "json"):

            if get_mode != "default" and isfile(f"{path}{sep}{autoload_webpage}"):
                url_sep = "" if request.path.endswith("/") else "/"
                return redirect(f"{request.path}{url_sep}{autoload_webpage}")

            if not request.path.endswith("/"):
                query = request.query_string.decode()
                query = f"?{query}" if query else ""
                return redirect(f"{request.path}/{query}")

        return directory(path, ACL, root, user, folder_size, json_mode)
    

def login(USERS):
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        hashed_password = sha256(password.encode()).hexdigest()

        if not (user := USERS.get(username)): return "", 401
        if user["hash"] != hashed_password:   return "", 401
        session["user"] = username;           return "", 200

    if request.method != "GET": return "", 405
    return render_template("login.html")


def logout():
    if request.method != "GET": return "", 405
    if "user" not in session:   return "", 401
    session.clear();            return "", 200


# Its not efficient but needed to keep it
# atomic, thread-safe and shared across workers
def aml_endpoint(USERS, ACL, users_file, acl_file):
    if not isAdmin(USERS): raise PermissionError

    if request.method == "GET":
        return render_template("console.html")

    elif request.method == "POST":
        aml_engine = acl_mgm_engine(users_file, acl_file)
        aml_engine.ACL.update(session.get("ACL-scratchpad", ACL))
        aml_engine.USERS.update(session.get("USERS-scratchpad", USERS))

        cmd = request.get_data(as_text=True).split(";")
        result = "".join([aml_engine.run(x) for x in cmd])

        session["USERS-scratchpad"] = aml_engine.USERS
        session["ACL-scratchpad"]   = aml_engine.ACL
        return result
    
    else: return "", 405


error_map = {
    PermissionError: 403,
    FileNotFoundError: 404,
}
def error(e, error_file):
    accept = request.headers.get("Accept","")
    isBrowser = accept.startswith("text/html")

    code = error_map.get(type(e), 500)
    if code == 500: printerr(e, error_file)

    if not isBrowser: return "", code
    return render_template("error.html", code=code), code

 