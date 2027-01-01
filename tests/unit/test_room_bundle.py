from __future__ import annotations

import ast
from pathlib import Path

from middleman.desk.bundle import ROOM_FILES

SRC = Path(__file__).resolve().parents[2] / 'src'
FORBIDDEN = ('middleman.desk', 'middleman.adapters.box', 'middleman.adapters.sprites')


def _imports(path: Path, package: str) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split('.')[: len(package.split('.')) - node.level + 1]
                mod = '.'.join([*base, *(node.module.split('.') if node.module else [])])
            else:
                mod = node.module or ''
            if mod.startswith('middleman'):
                found.add(mod)
                found.update(f'{mod}.{a.name}' for a in node.names)
        elif isinstance(node, ast.Import):
            found.update(a.name for a in node.names if a.name.startswith('middleman'))
    return found


def _file_for(module: str) -> str | None:
    rel = module.replace('.', '/')
    for cand in (f'{rel}.py', f'{rel}/__init__.py'):
        if (SRC / cand).exists():
            return cand
    return None


def test_every_module_the_room_imports_is_shipped_to_the_sprite() -> None:
    todo = ['middleman.room.server']
    seen: set[str] = set()
    needed: set[str] = set()
    while todo:
        module = todo.pop()
        if module in seen:
            continue
        seen.add(module)
        rel = _file_for(module)
        if rel is None:
            continue
        needed.add(rel)
        package = module if rel.endswith('__init__.py') else module.rsplit('.', 1)[0]
        todo.extend(_imports(SRC / rel, package))
    missing = sorted(n for n in needed if n not in ROOM_FILES and not n.endswith('/__init__.py'))
    assert not missing, f'room Sprite would fail to import: {missing}'
    assert not [m for m in seen if m.startswith(FORBIDDEN)], 'room must not import desk code'
