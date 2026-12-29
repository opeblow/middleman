from __future__ import annotations

import os
from http.server import ThreadingHTTPServer

from middleman.adapters.factory import AdapterBundle, build_adapters
from middleman.config import Config

from .repository import Repository
from .routes import DeskContext, make_handler
from .services import DeskService


def build_context(config: Config, adapters: AdapterBundle | None = None) -> DeskContext:
    bundle = adapters if adapters is not None else build_adapters(config)
    repo = Repository(config.db_path)
    service = DeskService(config, bundle, repo)
    return DeskContext(config=config, adapters=bundle, service=service)


def make_server(
    context: DeskContext, host: str = '127.0.0.1', port: int = 8765
) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(context))


def main() -> None:
    config = Config.from_env()
    context = build_context(config)
    server = make_server(context, '0.0.0.0', int(os.environ.get('PORT', '8765')))
    server.serve_forever()


if __name__ == '__main__':
    main()
