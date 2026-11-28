"""Start the Organization Console on 127.0.0.1:8765."""

from console.data.guard import repository_root
from console.server import serve


def main() -> int:
    root = repository_root()
    try:
        server = serve(root, 8765)
    except OSError:
        print("Organization Console could not bind to 127.0.0.1:8765.", flush=True)
        return 1
    host, port = server.server_address[:2]
    print(f"Organization Console at http://{host}:{port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Organization Console stopped.", flush=True)
    finally:
        server.server_close()
    return 0
