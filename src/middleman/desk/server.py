from __future__ import annotations

import os
import threading
from collections.abc import Callable
from http.server import ThreadingHTTPServer

from middleman.adapters.base import PineconeAdapter
from middleman.adapters.factory import AdapterBundle, build_adapters
from middleman.adapters.pinecone import PineconeSeedError
from middleman.config import Config

from .repository import Repository
from .routes import DeskContext, make_handler
from .services import DeskService
from .steward import Steward


def build_context(config: Config, adapters: AdapterBundle | None = None) -> DeskContext:
    bundle = adapters if adapters is not None else build_adapters(config)
    repo = Repository(config.db_path)
    service = DeskService(config, bundle, repo)
    return DeskContext(config=config, adapters=bundle, service=service)


def make_server(
    context: DeskContext, host: str = '127.0.0.1', port: int = 8765
) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(context))


def seed_conditions(adapter: PineconeAdapter, *, log: Callable[[str], object] = print) -> None:
    try:
        adapter.seed()
    except PineconeSeedError as exc:
        log(f'Pinecone seed failed (status: {exc.status})')
    except Exception:
        log('Pinecone seed failed (status: unavailable)')


def main() -> None:
    config = Config.from_env()
    context = build_context(config)
    if config.mode == 'real':
        threading.Thread(
            target=seed_conditions, args=(context.adapters.pinecone,), daemon=True
        ).start()
    steward = Steward(context.service)
    steward.start()  # acts on its own, not only when someone visits
    server = make_server(context, '0.0.0.0', int(os.environ.get('PORT', '8765')))
    try:
        server.serve_forever()
    finally:
        steward.stop()


if __name__ == '__main__':
    main()
