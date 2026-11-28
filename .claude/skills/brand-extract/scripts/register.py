#!/usr/bin/env python3
"""Register a brand kit's remote assets in the fal Assets library (stdlib only).

Usage: register.py outputs/<slug>/brandkit [--dry-run] [--no-collection]

Reads brand.json `assets` (each {"id", "type": image|video, "url", ...}), POSTs every entry that has
a `url` to https://api.fal.ai/v1/assets/uploads, and writes the returned fal asset id back to
brand.json (`fal_asset_id`) and to _evidence/fal-assets.json. Entries that already have a
`fal_asset_id` are skipped, so it is safe to re-run. Entries with only a local `file` (inline SVG
logos) have no URL and are skipped. Needs FAL_KEY (env or the repo's .env).
Docs: https://fal.ai/docs/documentation/assets/api.md
"""
import argparse, json, os, sys, urllib.error, urllib.request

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
    return body.get("id") or (body.get("asset") or {}).get("id")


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
    coll = b.get("fal_collection_id")
    if not coll and not args.no_collection and todo:
        try:
            coll = asset_id(post("/collections", key, {"name": b.get("slug") or b["name"], "description": f"Brand kit for {b['name']} ({b['sourceUrl']})"}))
            b["fal_collection_id"] = coll
        except RuntimeError as e: print(f"collection failed, registering without: {e}", file=sys.stderr)
    log, failed = [], 0
    for a in todo:
        payload = {"url": a["url"], "type": a.get("type", "image")}
        if a.get("caption"): payload["prompt"] = a["caption"]
        if coll: payload["collection_id"] = coll
        try:
            body = post("/uploads", key, payload); a["fal_asset_id"] = asset_id(body)
            log.append({"id": a["id"], "url": a["url"], "response": body}); print(f"  ok   {a['id']} -> {a['fal_asset_id']}")
        except Exception as e:
            failed += 1; a["register_error"] = str(e)[:300]; print(f"  FAIL {a['id']}: {e}", file=sys.stderr)
    json.dump(b, open(bp, "w"), indent=2, ensure_ascii=False)
    os.makedirs(os.path.join(args.kit, "_evidence"), exist_ok=True)
    json.dump(log, open(os.path.join(args.kit, "_evidence", "fal-assets.json"), "w"), indent=2)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
