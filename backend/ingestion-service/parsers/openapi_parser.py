"""OpenAPI / Swagger specification parser.

Parses:
- openapi.yaml / openapi.json / swagger.yaml / swagger.json
- Each path + method → Endpoint node
- Links to parent service via EXPOSES edge
- Confidence score: 1.0 (spec is ground truth)
"""

import json
import logging
from datetime import datetime, timezone

import yaml

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.openapi")


class OpenAPIParser(BaseParser):
    """Parses OpenAPI/Swagger specification files."""

    def can_parse(self, file_path: str) -> bool:
        """Check if this is an OpenAPI/Swagger spec file."""
        basename = file_path.replace("\\", "/").split("/")[-1].lower()
        return basename in (
            "openapi.yaml",
            "openapi.yml",
            "openapi.json",
            "swagger.yaml",
            "swagger.yml",
            "swagger.json",
        )

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse an OpenAPI spec and extract Endpoint nodes."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")
        now = datetime.now(timezone.utc).isoformat()

        # Parse YAML or JSON
        try:
            if file_path.endswith(".json"):
                spec = json.loads(text)
            else:
                spec = yaml.safe_load(text)
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            result.errors.append(f"Parse error in {file_path}: {str(e)}")
            return result

        if not isinstance(spec, dict):
            return result

        # Extract service info from spec
        info = spec.get("info", {})
        service_title = info.get("title", "unknown-api")
        service_version = info.get("version")

        # Infer service name
        service_name = service_title.lower().replace(" ", "-")
        service_id = self._generate_id("service", service_name)
        result.nodes.append({
            "label": "Service",
            "id": service_id,
            "name": service_name,
            "language": None,
            "framework": None,
            "version": service_version,
            "file_paths": [file_path],
            "risk_score": 0.0,
            "debt_score": 0.0,
        })

        # Extract endpoints from paths
        paths = spec.get("paths", {})
        if not isinstance(paths, dict):
            return result

        http_methods = {"get", "post", "put", "delete", "patch", "head", "options"}

        for path, path_item in paths.items():
            if not isinstance(path_item, dict):
                continue

            for method in http_methods:
                if method in path_item:
                    ep_id = self._generate_id(
                        "endpoint", service_name, method.upper(), path
                    )
                    result.nodes.append({
                        "label": "Endpoint",
                        "id": ep_id,
                        "path": path,
                        "method": method.upper(),
                        "service_id": service_id,
                        "openapi_spec_path": file_path,
                    })
                    result.edges.append({
                        "type": "EXPOSES",
                        "source_id": service_id,
                        "source_label": "Service",
                        "target_id": ep_id,
                        "target_label": "Endpoint",
                        "confidence_score": 1.0,
                        "source": "config",
                        "last_seen": now,
                    })

        return result
