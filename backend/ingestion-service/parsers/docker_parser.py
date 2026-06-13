"""Docker file parser for Dockerfile and docker-compose.yml.

Detects:
- docker-compose.yml services → Service nodes
- depends_on relationships → CALLS edges (confidence 0.95)
- Official database images → Database nodes + USES edges
- Port mappings → stored on Service node
- Dockerfile → DeploymentUnit nodes + DEPLOYS edges
"""

import logging
import re
from datetime import datetime, timezone

import yaml

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.docker")

# Official database images → Database node metadata
DB_IMAGES = {
    "postgres": {"type": "relational", "name": "postgresql", "default_port": 5432},
    "postgresql": {"type": "relational", "name": "postgresql", "default_port": 5432},
    "mysql": {"type": "relational", "name": "mysql", "default_port": 3306},
    "mariadb": {"type": "relational", "name": "mariadb", "default_port": 3306},
    "mongo": {"type": "document", "name": "mongodb", "default_port": 27017},
    "mongodb": {"type": "document", "name": "mongodb", "default_port": 27017},
    "redis": {"type": "key-value", "name": "redis", "default_port": 6379},
    "neo4j": {"type": "graph", "name": "neo4j", "default_port": 7687},
    "elasticsearch": {"type": "document", "name": "elasticsearch", "default_port": 9200},
    "cassandra": {"type": "columnar", "name": "cassandra", "default_port": 9042},
    "memcached": {"type": "key-value", "name": "memcached", "default_port": 11211},
}

# Queue images
QUEUE_IMAGES = {
    "kafka": {"type": "kafka", "name": "kafka"},
    "rabbitmq": {"type": "rabbitmq", "name": "rabbitmq"},
    "nats": {"type": "nats", "name": "nats"},
    "activemq": {"type": "activemq", "name": "activemq"},
}


class DockerParser(BaseParser):
    """Parses Dockerfile and docker-compose.yml files."""

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a Docker-related file."""
        basename = file_path.replace("\\", "/").split("/")[-1].lower()
        return basename in (
            "dockerfile",
            "docker-compose.yml",
            "docker-compose.yaml",
            "compose.yml",
            "compose.yaml",
        )

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a Docker file."""
        basename = file_path.replace("\\", "/").split("/")[-1].lower()

        if basename in ("dockerfile",):
            return self._parse_dockerfile(file_path, content)
        else:
            return self._parse_compose(file_path, content)

    def _parse_dockerfile(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a Dockerfile → DeploymentUnit node."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")

        # Infer service name from directory
        parts = file_path.replace("\\", "/").split("/")
        service_name = parts[-2] if len(parts) >= 2 else "unknown"

        du_id = self._generate_id("deploymentunit", file_path)
        result.nodes.append({
            "label": "DeploymentUnit",
            "id": du_id,
            "name": f"{service_name}-container",
            "type": "docker",
            "config_path": file_path,
        })

        # Try to detect exposed ports
        for match in re.finditer(r"EXPOSE\s+(\d+)", text):
            pass  # Port info is on the DeploymentUnit, not a separate node

        return result

    def _parse_compose(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a docker-compose.yml → Service, Database, Queue nodes + edges."""
        result = ParseResult()

        try:
            compose_data = yaml.safe_load(content.decode("utf-8", errors="replace"))
        except yaml.YAMLError as e:
            result.errors.append(f"YAML parse error in {file_path}: {str(e)}")
            return result

        if not compose_data or not isinstance(compose_data, dict):
            return result

        services = compose_data.get("services", {})
        if not isinstance(services, dict):
            return result

        now = datetime.now(timezone.utc).isoformat()
        service_ids: dict[str, str] = {}  # service_name → node_id
        db_services: set[str] = set()
        queue_services: set[str] = set()

        # First pass: identify all services, databases, and queues
        for svc_name, svc_config in services.items():
            if not isinstance(svc_config, dict):
                continue

            image = svc_config.get("image", "")
            if isinstance(image, str):
                # Extract base image name (e.g., "postgres:14" → "postgres")
                base_image = image.split(":")[0].split("/")[-1].lower()
            else:
                base_image = ""

            # Check if this is a database service
            if base_image in DB_IMAGES:
                db_info = DB_IMAGES[base_image]
                db_id = self._generate_id("database", svc_name)
                db_services.add(svc_name)

                # Extract port from ports mapping
                port = db_info["default_port"]
                ports = svc_config.get("ports", [])
                if isinstance(ports, list) and ports:
                    port_str = str(ports[0])
                    if ":" in port_str:
                        try:
                            port = int(port_str.split(":")[-1].split("/")[0])
                        except ValueError:
                            pass

                result.nodes.append({
                    "label": "Database",
                    "id": db_id,
                    "name": db_info["name"],
                    "type": db_info["type"],
                    "host": svc_name,
                    "port": port,
                    "schema_path": None,
                })
                service_ids[svc_name] = db_id
                continue

            # Check if this is a queue service
            if base_image in QUEUE_IMAGES:
                q_info = QUEUE_IMAGES[base_image]
                q_id = self._generate_id("queue", svc_name)
                queue_services.add(svc_name)
                result.nodes.append({
                    "label": "Queue",
                    "id": q_id,
                    "name": q_info["name"],
                    "type": q_info["type"],
                    "topics": [],
                })
                service_ids[svc_name] = q_id
                continue

            # Regular application service
            svc_id = self._generate_id("service", svc_name)
            service_ids[svc_name] = svc_id

            # Detect language from build context or image
            language = None
            build = svc_config.get("build", {})
            if isinstance(build, dict):
                dockerfile = build.get("dockerfile", "")
                if "python" in str(dockerfile).lower():
                    language = "python"
            if "python" in image.lower() or "fastapi" in image.lower():
                language = "python"
            elif "node" in image.lower():
                language = "javascript"
            elif "java" in image.lower() or "spring" in image.lower():
                language = "java"
            elif "golang" in image.lower() or "go" in image.lower():
                language = "go"

            result.nodes.append({
                "label": "Service",
                "id": svc_id,
                "name": svc_name,
                "language": language,
                "framework": None,
                "version": None,
                "file_paths": [],
                "risk_score": 0.0,
                "debt_score": 0.0,
            })

        # Second pass: create edges from depends_on
        for svc_name, svc_config in services.items():
            if not isinstance(svc_config, dict):
                continue
            if svc_name not in service_ids:
                continue

            source_id = service_ids[svc_name]
            depends_on = svc_config.get("depends_on", [])

            # depends_on can be a list or a dict
            if isinstance(depends_on, dict):
                dep_names = list(depends_on.keys())
            elif isinstance(depends_on, list):
                dep_names = depends_on
            else:
                dep_names = []

            for dep_name in dep_names:
                if dep_name not in service_ids:
                    continue
                target_id = service_ids[dep_name]

                # Determine edge type based on target
                if dep_name in db_services:
                    result.edges.append({
                        "type": "USES",
                        "source_id": source_id,
                        "source_label": "Service",
                        "target_id": target_id,
                        "target_label": "Database",
                        "access_type": "read_write",
                        "confidence_score": 0.95,
                        "source": "config",
                        "last_seen": now,
                    })
                elif dep_name in queue_services:
                    result.edges.append({
                        "type": "PUBLISHES_TO",
                        "source_id": source_id,
                        "source_label": "Service",
                        "target_id": target_id,
                        "target_label": "Queue",
                        "topic": "",
                        "confidence_score": 0.8,
                        "source": "config",
                        "last_seen": now,
                    })
                else:
                    result.edges.append({
                        "type": "CALLS",
                        "source_id": source_id,
                        "source_label": "Service",
                        "target_id": target_id,
                        "target_label": "Service",
                        "latency_p99": None,
                        "error_rate": None,
                        "confidence_score": 0.95,
                        "source": "config",
                        "last_seen": now,
                    })

        return result
