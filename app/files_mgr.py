# Code by Sergio00166

from functions import validate_acl, safe_path, printerr, _TO_POSIX
from os.path import exists, isdir, relpath, dirname
from shutil import move as sh_move, copy as sh_copy
from os import sep, remove, walk, mkdir as os_mkdir
from shutil import rmtree, copytree, copyfileobj
from urllib.parse import unquote as urldecode
from os import access, R_OK, W_OK
from flask import request

def log(text, code, e, error_file):
    printerr(e, error_file)
    return text, code


def check_recursive(path, ACL, root, user, write=False):
    mode = W_OK if write else R_OK
    for fullpath, _, files in walk(path):
        for item in files:
            item_path = f"{fullpath}{sep}{item}"

            if access(item_path, mode):
                item_path = item_path[len(root):].translate(_TO_POSIX)
                if not validate_acl(item_path, ACL, user, write):
                    raise PermissionError
            else:   raise PermissionError


def check_rec_chg_parent(path, ACL, root, user, new_parent):
    parent = len(path.split("/"))
    new_parent = new_parent.split("/")

    for fullpath, _, files in walk(path):
        for item in files:
            item_path = f"{fullpath}{sep}{item}"
            item_path = item_path[len(root):].translate(_TO_POSIX)

            rel_path = item_path.split("/")[parent:]
            item_path = "/".join(new_parent + rel_path)

            if not validate_acl(item_path, ACL, user, True):
                raise PermissionError


def move(path, ACL, root, user, error_file):
    destination = request.headers.get('Destination')
    if not destination: return "", 400
    destination = urldecode(destination)
    return mvcp_worker(path, destination, ACL, root, user, error_file, True)

def copy(path, ACL, root, user, error_file):
    destination = request.headers.get('Destination')
    if not destination: return "", 400
    destination = urldecode(destination)
    return mvcp_worker(path, destination, ACL, root, user, error_file, False)


def handle_upload(path, ACL, root, user, error_file):
    try:
        path = safe_path(path, root, True)
        rel_path = path[len(root):].translate(_TO_POSIX)
        if not validate_acl(rel_path, ACL, user, True):
            raise PermissionError

        if not exists(dirname(path)): raise FileNotFoundError
        if exists(path): raise FileExistsError

        with open(path, "wb") as f:
            copyfileobj(request.stream, f, length=131072)

    except PermissionError:   return "",     403
    except FileNotFoundError: return "",     404
    except FileExistsError:   return "",     409
    except OSError as e:
        if e.errno == 28:     return "",     507
        else:                 return log("", 500, e, error_file)
    except Exception as e:    return log("", 500, e, error_file)
    else:                     return "",     201


def mkdir(path, ACL, root, user, error_file):
    try:
        full_path = safe_path(path, root, True)
        parent_dir = dirname(full_path)

        rel_path = full_path[len(root):].translate(_TO_POSIX)
        if not validate_acl(rel_path, ACL, user, True):
            raise PermissionError

        if not exists(parent_dir): raise FileNotFoundError
        elif   exists(full_path):  raise FileExistsError
        else:  os_mkdir(full_path)

    except PermissionError:   return "",     403
    except FileNotFoundError: return "",     404
    except FileExistsError:   return "",     409
    except OSError as e:
        if e.errno == 28:     return "",     507
        else:                 return log("", 500, e, error_file)
    except Exception as e:    return log("", 500, e, error_file)
    else:                     return "",     201


def delfile(path, ACL, root, user, error_file):
    try:
        path = safe_path(path, root)
        rel_path = path[len(root):].translate(_TO_POSIX)
        if not validate_acl(rel_path, ACL, user, True):
            raise PermissionError

        if isdir(path):
            check_recursive(path, ACL, root, user, True)
            rmtree(path)
        else:
            remove(path)

    except FileNotFoundError: return "",     404
    except PermissionError:   return "",     403
    except Exception as e:    return log("", 500, e, error_file)
    else:                     return "",     200


def mvcp_worker(path, destination, ACL, root, user, error_file, mv):
    try:
        path = safe_path(path, root)
        destination = safe_path(destination, root, True)

        rel_path = path[len(root):].translate(_TO_POSIX)
        if not validate_acl(rel_path, ACL, user, mv):
            raise PermissionError

        rel_dest = destination[len(root):].translate(_TO_POSIX)
        if not validate_acl(rel_dest, ACL, user, True):
            raise PermissionError

        if exists(destination): raise FileExistsError

        if isdir(path):
            check_recursive(path, ACL, root, user, mv)
            check_rec_chg_parent(path, ACL, root, user, rel_dest)

        if mv:             sh_move (path, destination)
        elif isdir(path):  copytree(path, destination)
        else:              sh_copy (path, destination)

    except PermissionError:   return "",     403
    except FileNotFoundError: return "",     404
    except FileExistsError:   return "",     409
    except OSError as e:
        if e.errno == 28:     return "",     507
        else:                 return log("", 500, e, error_file)
    except Exception as e:    return log("", 500, e, error_file)
    else:                     return "",     201

 