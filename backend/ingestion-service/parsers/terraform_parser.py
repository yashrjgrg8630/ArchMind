"""Terraform (.tf) file parser.

Detects:
- resource blocks → InfraResource nodes
- Extracts provider, resource_type, region where present
- Confidence score: 0.95
"""

import logging
import re
from datetime import datetime, timezone

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.terraform")


class TerraformParser(BaseParser):
    """Parses Terraform .tf files for infrastructure resource definitions."""

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a Terraform file."""
        return file_path.endswith(".tf")

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a Terraform file and extract InfraResource nodes."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")

        # Match resource "type" "name" { ... } blocks
        resource_pattern = re.compile(
            r'resource\s+"([^"]+)"\s+"([^"]+)"\s*\{([^}]*(?:\{[^}]*\}[^}]*)*)\}',
            re.DOTALL,
        )

        for match in resource_pattern.finditer(text):
            resource_type = match.group(1)  # e.g., "aws_instance"
            resource_name = match.group(2)  # e.g., "web_server"
            resource_body = match.group(3)

            # Extract provider from resource type prefix
            provider = resource_type.split("_")[0] if "_" in resource_type else "unknown"

            # Map common provider prefixes
            provider_map = {
                "aws": "aws",
                "azurerm": "azure",
                "google": "gcp",
                "digitalocean": "digitalocean",
                "kubernetes": "kubernetes",
                "helm": "kubernetes",
                "docker": "docker",
                "local": "local",
                "null": "local",
                "random": "local",
                "tls": "local",
            }
            provider = provider_map.get(provider, provider)

            # Try to extract region
            region = None
            region_match = re.search(
                r'(?:region|location|zone)\s*=\s*"([^"]+)"', resource_body
            )
            if region_match:
                region = region_match.group(1)

            res_id = self._generate_id("infra", resource_type, resource_name)
            result.nodes.append({
                "label": "InfraResource",
                "id": res_id,
                "name": resource_name,
                "provider": provider,
                "resource_type": resource_type,
                "region": region,
            })

        return result
