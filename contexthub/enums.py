from enum import Enum


class SourceType(str, Enum):
    LOCAL_DIR = "local_dir"
    URL_DOCS = "url_docs"
    GIT_REPO = "github_repo"


class ResourceType(str, Enum):
    LOCAL_CODE = "local_code"
    DEPENDENCY_DOCS = "dependency_docs"
    DEPENDENCY_SOURCE = "dependency_source"
    API_REFERENCE = "api_reference"
    DESIGN_DOCS = "design_docs"


class SourceStatus(str, Enum):
    PENDING = "pending"
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"
    STALE = "stale"
    REMOVED = "removed"


class IngestionTrigger(str, Enum):
    INIT = "init"
    ADD = "add"
    SCAN = "scan"
    UPDATE = "update"
    REINDEX = "reindex"
