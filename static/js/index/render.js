/* Code by Sergio00166 */

const path_text = document.getElementById("path-text");
let cache       = [null, null];
let sort_mode   = "np";

// ============================================================================
// ICON MAPPINGS
// ============================================================================

const icon_map = {
    'disk':         'hard-drive-solid.svg',
    'directory':    'folder-solid.svg',
    'source':       'file-code-solid.svg',
    'video':        'film-solid.svg',
    'audio':        'music-solid.svg',
    'text':         'file-lines-solid.svg',
    'pdf':          'file-pdf-solid.svg',
    'photo':        'image-solid.svg',
    'document':     'file-word-solid.svg',
    'database':     'database-solid.svg',
    'presentation': 'file-powerpoint-solid.svg',
    'virtualdisk':  'compact-disc-solid.svg',
    'compressed':   'file-zipper-solid.svg',
    'binary':       'square-binary-solid.svg',
    'webpage':      'globe-solid.svg',
};

// ============================================================================
// UTILS & HELPERS
// ============================================================================

const dateFormatter = new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",  month: "2-digit", year: "numeric"
});
const timeFormatter = new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit", minute: "2-digit", hour12: false
});

function getJSON() {
    // Server replies with a valid json or 
    // HTML error when running in a browser
    const headers = {"Accept": "text/html"};
    return fetch("?get=json", {headers: headers})
      .then(async res => {
          if (res.ok) return [await res.json(), false];
          else        return [await res.text(),  true];
      })
      .catch(() => [null, true]);
}

function escapeHTML(str) {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

// ============================================================================
// FOLDER RENDERING
// ============================================================================

function renderItem(item, list) {
    const svg = icon_map[item.type] || "file-solid.svg";
    const iconSrc = "/srv/static/svg/index/" + svg;
    let span1, span2, isdirAttr = "";

    if (item.type === "disk") {
        const size = readableSize(item.size);
        const capacity = readableSize(item.capacity);
        const percent = (item.size / item.capacity) * 100;

        span1 = `${size} / ${capacity}`;
        span2 = `(${percent.toFixed(2)}%)`;
        isdirAttr = " isdir=";
    } else {
        span1 = readableSize(item.size);
        span2 = readableDate(item.mtime);
        if (item.type === "directory") isdirAttr = " isdir";
    }
    list.push(
        "<button", isdirAttr, ">",
        '<img src="', iconSrc, '">',
        "<pre>", escapeHTML(item.name), "</pre>",
        "<span>", span1, "</span>",
        "<span>", span2, "</span>",
        "</button>"
    );
}

async function renderFolder(useCache = false) {
    listGroup.classList.remove("show");
    const path = window.location.pathname;
    selectedItems.clear();
    let data, html = [];

    if (useCache && cache[0] === path) {
        data = cache[1];
    } else {
        [data, err] = await getJSON();
        if (err) {
            // Server replies with a valid json or 
            // HTML error when running in a browser
            if (data) document.body.parentElement.innerHTML = data;
            else      alert("Failed to fetch directory listing");
            return; // Do not continue
        }
        cache[0] = path;
        cache[1] = data;
    }
    data = sortContents(data, sort_mode);
    const params = new URLSearchParams(window.location.search);
    const noautoload = params.get("get") !== "default";

    if (noautoload && data.some(item => item.name === autoload_webpage)) {
        location.reload(); return;
    }
    for (let i = 0; i < data.length; i++) renderItem(data[i], html);
    
    basePath = path;
    const pathStr = decodeURIComponent(path);
    path_text.textContent = `\u200E${pathStr}\u200E`;
    listGroup.innerHTML = html.join("");
    listGroup.classList.add("show");
}

// ============================================================================
// FORMATTERS
// ============================================================================

function readableDate(ts) {
    const d = new Date(ts * 1000);
    const dateStr = dateFormatter.format(d);
    const timeStr = timeFormatter.format(d);
    return dateStr + " " + timeStr;
}

const size_units = ["", "Ki", "Mi", "Gi", "Ti"];
function readableSize(num, suffix = "B") {
    if (num === null) return "---";
    let i = 0;

    while (i < size_units.length && num >= 1024) {
        num = num / 1024;  i++;
    }
    if (i < size_units.length)
        return `${num.toFixed(1)} ${size_units[i]}${suffix}`;

    return `${num.toFixed(1)} Yi${suffix}`;
}

// ============================================================================
// SORTING
// ============================================================================

const sort_keymap = {d: x => x.mtime || 0, s: x => x.size, n: x => x.name};

function sortContents(folderContent, sort) {
    const dirs = [], files = [];
    const key = sort_keymap[sort[0]];
    if (!key) return folderContent;

    for (const x of folderContent)
        ((x.type === "disk" || x.type === "directory") && dirs.push(x)) || files.push(x);

    const rev = (sort[1] === "d") * -2 + 1;
    const compare =
        (sort[0] === "n" && ((a, b) => key(a).localeCompare(key(b)) * rev)) ||
        ((a, b) => Math.sign(key(a) - key(b)) * rev);

    dirs.sort(compare);
    files.sort(compare);
    return dirs.concat(files);
}

// ============================================================================
// SORTING ACTIONS
// ============================================================================

const sort_mode_map = {
    name: { key: "n", el: sortByName, first: "p" },
    size: { key: "s", el: sortBySize, first: "d" },
    date: { key: "d", el: sortByDate, first: "d" }
};
function setSortingMode(mode) {
    sortByName.textContent = "◻️" + sortByName.textContent.slice(1);
    sortBySize.textContent = "◻️" + sortBySize.textContent.slice(1);
    sortByDate.textContent = "◻️" + sortByDate.textContent.slice(1);

    const target = sort_mode_map[mode];
    if (!target) return;

    const currentKey = sort_mode[0];
    const currentDir = sort_mode[1];
    let newDir = target.first;

    if (currentKey === target.key) {
        if (currentDir === "p") newDir = "d";
        else newDir = "p";
    }
    sort_mode = target.key + newDir;

    if (newDir === "p")
        target.el.textContent = "⬆️" + target.el.textContent.slice(1);
    else
        target.el.textContent = "⬇️" + target.el.textContent.slice(1);

    renderFolder(true);
}

// ============================================================================
// INITIALIZATION
// ============================================================================

window.addEventListener("pageshow", renderFolder);
window.addEventListener("popstate", renderFolder);

 