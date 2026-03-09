import os
import logging
from dataclasses import dataclass

logger = logging.getLogger("purchase-mcp-server")


@dataclass
class Config:
    company_name: str = ""
    # QA Database
    qa_mongo_uri: str = ""
    qa_db_name: str = ""
    # Group Details / Company Database
    group_details_mongo_uri: str = ""
    group_details_db_name: str = ""
    # Users Database
    users_mongo_uri: str = ""
    users_db_name: str = ""
    # Fleet Distribution Database
    fleet_distribution_mongo_uri: str = ""
    fleet_distribution_db_name: str = ""
    # Typesense
    typesense_host: str = ""
    typesense_port: int = 443
    typesense_protocol: str = "https"
    typesense_api_key: str = ""
    # API
    snapshot_url: str = ""
    jwt_token: str = ""


def load_config() -> Config:
    """Load configuration from environment variables."""
    return Config(
        company_name=os.environ.get("COMPANY_NAME", "Synergy"),
        qa_mongo_uri=os.environ.get("QA_MONGO_URI", ""),
        qa_db_name=os.environ.get("QA_DB_NAME", ""),
        group_details_mongo_uri=os.environ.get(
            "GROUP_DETAILS_MONGO_URI",
            os.environ.get("FLEET_DISTRIBUTION_MONGO_URI", os.environ.get("COMPANY_DB_URI", ""))
        ),
        group_details_db_name=os.environ.get(
            "GROUP_DETAILS_DB_NAME",
            os.environ.get("FLEET_DISTRIBUTION_DB_NAME", os.environ.get("COMPANY_DB_NAME", ""))
        ),
        users_mongo_uri=os.environ.get("USERS_MONGO_URI", ""),
        users_db_name=os.environ.get("USERS_DB_NAME", ""),
        fleet_distribution_mongo_uri=os.environ.get("FLEET_DISTRIBUTION_MONGO_URI", ""),
        fleet_distribution_db_name=os.environ.get("FLEET_DISTRIBUTION_DB_NAME", ""),
        typesense_host=os.environ.get("TYPESENSE_HOST", ""),
        typesense_port=int(os.environ.get("TYPESENSE_PORT", "443")),
        typesense_protocol=os.environ.get("TYPESENSE_PROTOCOL", "https"),
        typesense_api_key=os.environ.get("TYPESENSE_API_KEY", ""),
        snapshot_url=os.environ.get("SNAPSHOT_URL", ""),
        jwt_token=os.environ.get("JWT_TOKEN", ""),
    )


# Module-level singleton
config = load_config()
