"""Base parser interface for all ArchMind workspace parsers."""

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class ParseResult(BaseModel):
    """Result of parsing a single file or artifact.

    Contains discovered nodes and edges to be written to Neo4j.
    """

    nodes: list[dict] = Field(default_factory=list)
    edges: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

    def merge(self, other: "ParseResult") -> "ParseResult":
        """Merge another ParseResult into this one."""
        return ParseResult(
            nodes=self.nodes + other.nodes,
            edges=self.edges + other.edges,
            errors=self.errors + other.errors,
        )


class BaseParser(ABC):
    """Abstract base class for all workspace file parsers.

    Each parser is responsible for:
    1. Determining if it can parse a given file (via can_parse)
    2. Parsing the file content and extracting nodes/edges (via parse)
    """

    @abstractmethod
    def can_parse(self, file_path: str) -> bool:
        """Check if this parser can handle the given file.

        Args:
            file_path: Absolute path to the file.

        Returns:
            True if this parser can handle the file.
        """
        ...

    @abstractmethod
    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a file and extract knowledge graph nodes and edges.

        Args:
            file_path: Absolute path to the file.
            content: Raw file content as bytes.

        Returns:
            ParseResult with discovered nodes and edges.
        """
        ...

    def _generate_id(self, *parts: str) -> str:
        """Generate a deterministic ID from parts.

        This ensures the same entity always gets the same ID,
        enabling MERGE (upsert) in Neo4j.
        """
        import hashlib

        combined = ":".join(str(p) for p in parts)
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
