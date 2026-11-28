#!/usr/bin/env python3
"""Register a brand kit's remote assets in the fal Assets library (stdlib only).

Usage: register.py outputs/<slug>/brandkit [--dry-run] [--no-collection]

Reads brand.json `assets` (each {"id", "type": image|video, "url", ...}), copies each external `url` to fal storage (the API rejects non-fal URLs) and POSTs it to https://api.fal.ai/v1/assets/uploads, and writes the returned fal asset id and fal-hosted URL back to
brand.json (`fal_asset_id`, `fal_url`) and to _evidence/fal-assets.json. Entries that already have a
`fal_asset_id` are skipped, so it is safe to re-run. Entries with only a local `file` (inline SVG
logos) have no URL and are skipped. Needs FAL_KEY (env or the repo's .env).
Docs: https://fal.ai/docs/documentation/assets/api.md
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request

BASE = "https://api.fal.ai/v1/assets"


def load_key():
    if os.environ.get("FAL_KEY"): return os.environ["FAL_KEY"]
    d = os.getcwd()
    while True:
        p = os.path.join(d, ".env")
        if os.path.exists(p):
            for ln in open(p):
                if ln.strip().startswith("FAL_KEY="): return ln.split("=", 1)[1].strip().strip("'\"")
        if os.path.dirname(d) == d: return None
        d = os.path.dirname(d)


def post(path, key, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Authorization": f"Key {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")


def asset_id(body):
    """Responses nest the object: {"asset": {"asset_id": ...}} / {"collection": {"id": ...}}."""
    for k in ("asset", "collection"):
        o = body.get(k)
        if isinstance(o, dict): return o.get("asset_id") or o.get("id")
    return body.get("asset_id") or body.get("id")


def to_fal_storage(url, key):
    """The uploads endpoint only accepts fal-hosted URLs: copy external media to fal storage (in memory, nothing on disk)."""
    if "fal.media" in url or "fal.run" in url: return url
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data, ctype = r.read(), r.headers.get_content_type()
    name = os.path.basename(urllib.parse.urlparse(url).path) or "asset"
    init = urllib.request.Request(
        "https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3",
        data=json.dumps({"content_type": ctype, "file_name": name}).encode(), method="POST",
        headers={"Authorization": f"Key {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(init, timeout=60) as r: meta = json.load(r)
    put = urllib.request.Request(meta["upload_url"], data=data, method="PUT", headers={"Content-Type": ctype})
    urllib.request.urlopen(put, timeout=300).read()
    return meta["file_url"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("kit")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--no-collection", action="store_true")
    args = ap.parse_args()
    bp = os.path.join(args.kit, "brand.json"); b = json.load(open(bp))
    todo = [a for a in b.get("assets", []) if a.get("url") and not a.get("fal_asset_id")]
    print(f"{len(todo)} asset(s) to register")
    if args.dry_run:
        for a in todo: print(f"  would register {a.get('type', 'image')}: {a['url']}")
        return
    key = load_key()
    if not key: sys.exit("FAL_KEY not set (env or .env)")
    slug = os.path.basename(os.path.dirname(os.path.abspath(args.kit)))  # outputs/<slug>/brandkit
    coll = b.get("fal_collection_id")
    if not coll and not args.no_collection and todo:
        try:
            coll = asset_id(post("/collections", key, {"name": slug, "description": f"Brand kit for {b['name']} ({b['sourceUrl']})"}))
            b["fal_collection_id"] = coll
        except RuntimeError as e: print(f"collection failed, registering without: {e}", file=sys.stderr)
    log, failed = [], 0
    for a in todo:
        payload = {"url": to_fal_storage(a["url"], key), "type": a.get("type", "image")}
        if a.get("caption"): payload["prompt"] = a["caption"]
        if coll: payload["collection_id"] = coll
        try:
            body = post("/uploads", key, payload); a["fal_asset_id"] = asset_id(body)
            a["fal_url"] = (body.get("asset") or {}).get("url") or payload["url"]
            log.append({"id": a["id"], "url": a["url"], "response": body}); print(f"  ok   {a['id']} -> {a['fal_asset_id']}")
        except Exception as e:
            failed += 1; a["register_error"] = str(e)[:300]; print(f"  FAIL {a['id']}: {e}", file=sys.stderr)
    json.dump(b, open(bp, "w"), indent=2, ensure_ascii=False)
    os.makedirs(os.path.join(args.kit, "_evidence"), exist_ok=True)
    json.dump(log, open(os.path.join(args.kit, "_evidence", "fal-assets.json"), "w"), indent=2)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
