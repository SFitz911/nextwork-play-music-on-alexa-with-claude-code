"""A private track library: every file request needs a signature and an expiry, like a presigned object-store URL.
GET /t/<file>?exp=<unix>&sig=<hmac>  -> 200 audio, 403 if unsigned, tampered or expired. Signing key comes from LIB_KEY (never in the repo)."""
import hashlib, hmac, os, time
from flask import Flask, request, send_from_directory, abort
KEY = os.environ.get("LIB_KEY", "").encode()
def sign(file, ttl=300, now=None):
    exp = int((now or time.time()) + ttl)
    sig = hmac.new(KEY, f"{file}:{exp}".encode(), hashlib.sha256).hexdigest()
    return f"/t/{file}?exp={exp}&sig={sig}"
def valid(file, exp, sig):
    if not KEY or not exp or not sig or not exp.isdigit() or int(exp) < time.time(): return False
    return hmac.compare_digest(sig, hmac.new(KEY, f"{file}:{exp}".encode(), hashlib.sha256).hexdigest())
app = Flask(__name__)
@app.get("/t/<path:file>")
def track(file):
    if not valid(file, request.args.get("exp", ""), request.args.get("sig", "")): abort(403)
    return send_from_directory("library", file)
if __name__ == "__main__":
    import sys; app.run(host="127.0.0.1", port=int(sys.argv[1]) if len(sys.argv) > 1 else 5190)
