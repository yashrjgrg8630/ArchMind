"""TypeScript/JavaScript source code parser using tree-sitter.

Detects:
- Express/NestJS/Next.js framework patterns → Service node
- import / require() statements → ExternalDep nodes + DEPENDS_ON edges
- Route definitions (app.get, @Get, etc.) → Endpoint nodes + EXPOSES edges
- File metadata → File node + DEFINES edge
"""

import logging
import os
from datetime import datetime, timezone

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.typescript")

FRAMEWORK_PATTERNS = {
    "express": {"imports": ["express"], "framework": "express"},
    "nestjs": {"imports": ["@nestjs"], "framework": "nestjs"},
    "nextjs": {"imports": ["next"], "framework": "nextjs"},
    "koa": {"imports": ["koa"], "framework": "koa"},
    "hapi": {"imports": ["@hapi"], "framework": "hapi"},
    "fastify": {"imports": ["fastify"], "framework": "fastify"},
}

# Node built-in modules to exclude
NODE_BUILTINS = {
    "fs", "path", "os", "http", "https", "url", "util", "stream",
    "events", "buffer", "crypto", "child_process", "cluster",
    "net", "dns", "tls", "readline", "assert", "zlib",
    "querystring", "string_decoder", "timers", "vm", "worker_threads",
    "node:fs", "node:path", "node:os", "node:http", "node:https",
    "node:url", "node:util", "node:stream", "node:events",
    "node:crypto", "node:child_process", "node:net",
}


class TypeScriptParser(BaseParser):
    """Parses TypeScript and JavaScript source files."""

    def __init__(self) -> None:
        self._parser = None
        self._language = None

    def _ensure_parser(self) -> None:
        """Lazy-initialize the tree-sitter parser."""
        if self._parser is not None:
            return
        try:
            import tree_sitter_typescript as tstypescript
            from tree_sitter import Language, Parser

            self._language = Language(tstypescript.language_typescript())
            self._parser = Parser(self._language)
        except ImportError:
            logger.warning(
                "tree-sitter-typescript not available, falling back to regex"
            )

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a TypeScript or JavaScript file."""
        extensions = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
        return any(file_path.endswith(ext) for ext in extensions)

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a TypeScript/JavaScript file."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")
        lines = text.split("\n")
        rel_path = file_path

        # Determine language
        lang = "typescript" if file_path.endswith((".ts", ".tsx")) else "javascript"

        # Create File node
        file_id = self._generate_id("file", file_path)
        result.nodes.append({
            "label": "File",
            "id": file_id,
            "path": rel_path,
            "language": lang,
            "line_count": len(lines),
            "last_modified": datetime.now(timezone.utc).isoformat(),
        })

        # Extract imports via regex (reliable for both TS and JS)
        imports = self._extract_imports(text)
        framework = self._detect_framework(imports)
        endpoints = self._extract_endpoints(text)

        if framework:
            service_name = self._infer_service_name(file_path)
            service_id = self._generate_id("service", service_name)
            result.nodes.append({
                "label": "Service",
                "id": service_id,
                "name": service_name,
                "language": lang,
                "framework": framework,
                "version": None,
                "file_paths": [file_path],
                "risk_score": 0.0,
                "debt_score": 0.0,
            })
            result.edges.append({
                "type": "DEFINES",
                "source_id": file_id,
                "source_label": "File",
                "target_id": service_id,
                "target_label": "Service",
                "confidence_score": 0.9,
                "source": "static_analysis",
                "last_seen": datetime.now(timezone.utc).isoformat(),
            })

            # Create Endpoint nodes
            for ep in endpoints:
                ep_id = self._generate_id("endpoint", service_name, ep["method"], ep["path"])
                result.nodes.append({
                    "label": "Endpoint",
                    "id": ep_id,
                    "path": ep["path"],
                    "method": ep["method"],
                    "service_id": service_id,
                    "openapi_spec_path": None,
                })
                result.edges.append({
                    "type": "EXPOSES",
                    "source_id": service_id,
                    "source_label": "Service",
                    "target_id": ep_id,
                    "target_label": "Endpoint",
                    "confidence_score": 0.7,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

            # Create ExternalDep nodes for non-builtin imports
            for imp in imports:
                pkg_name = self._normalize_package_name(imp)
                if pkg_name in NODE_BUILTINS or pkg_name.startswith("."):
                    continue
                dep_id = self._generate_id("externaldep", "npm", pkg_name)
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": pkg_name,
                    "package_name": pkg_name,
                    "version": None,
                    "registry": "npm",
                })
                result.edges.append({
                    "type": "DEPENDS_ON",
                    "source_id": service_id,
                    "source_label": "Service",
                    "target_id": dep_id,
                    "target_label": "ExternalDep",
                    "version": None,
                    "is_dev_dep": False,
                    "confidence_score": 0.7,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

        return result

    def _extract_imports(self, text: str) -> list[str]:
        """Extract import module names from source text."""
        import re

        imports: list[str] = []

        # ES6 imports: import X from 'module'
        for match in re.finditer(
            r"""import\s+.*?\s+from\s+['"]([^'"]+)['"]""", text
        ):
            imports.append(match.group(1))

        # Side-effect imports: import 'module'
        for match in re.finditer(
            r"""import\s+['"]([^'"]+)['"]""", text
        ):
            imports.append(match.group(1))

        # CommonJS: require('module')
        for match in re.finditer(
            r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)""", text
        ):
            imports.append(match.group(1))

        return list(set(imports))

    def _detect_framework(self, imports: list[str]) -> str | None:
        """Detect web framework from import list."""
        for _key, pattern in FRAMEWORK_PATTERNS.items():
            for pattern_import in pattern["imports"]:
                if any(pattern_import in imp for imp in imports):
                    return pattern["framework"]
        return None

    def _extract_endpoints(self, text: str) -> list[dict]:
        """Extract route/endpoint definitions."""
        import re

        endpoints: list[dict] = []

        # Express-style: app.get('/path', ...) or router.get('/path', ...)
        for match in re.finditer(
            r"""(?:app|router)\.(get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)['"]""",
            text,
            re.IGNORECASE,
        ):
            endpoints.append({
                "method": match.group(1).upper(),
                "path": match.group(2),
            })

        # NestJS-style decorators: @Get('/path'), @Post('/path')
        for match in re.finditer(
            r"""@(Get|Post|Put|Delete|Patch)\s*\(\s*['"]([^'"]+)['"]""",
            text,
        ):
            endpoints.append({
                "method": match.group(1).upper(),
                "path": match.group(2),
            })

        return endpoints

    def _normalize_package_name(self, import_path: str) -> str:
        """Normalize an import path to a package name."""
        # Scoped packages: @scope/package/path → @scope/package
        if import_path.startswith("@"):
            parts = import_path.split("/")
            if len(parts) >= 2:
                return f"{parts[0]}/{parts[1]}"
            return import_path
        # Regular packages: package/path → package
        return import_path.split("/")[0]

    def _infer_service_name(self, file_path: str) -> str:
        """Infer a service name from the file path."""
        parts = file_path.replace("\\", "/").split("/")
        for i, part in enumerate(parts):
            if part in ("src", "app", "lib", "server") and i > 0:
                return parts[i - 1]
        if len(parts) >= 2:
            return parts[-2]
        return os.path.splitext(parts[-1])[0]
