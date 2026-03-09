import logging
import time
from typing import Optional

from .config import config
from .db import get_db

logger = logging.getLogger("purchase-mcp-server")

ADMIN_COMPANIES = {"admin", "administrator", "superadmin", "syia", "synergy"}
CACHE_TTL = 5 * 60  # 5 minutes


def should_bypass_imo_filtering(company_name: str) -> bool:
    lower = company_name.lower()
    return any(admin in lower for admin in ADMIN_COMPANIES)


class CompanyFilterManager:
    def __init__(self):
        self._imo_cache: dict[str, dict] = {}

    async def get_company_imo_set(
        self,
        company_name: str,
        db_name: str,
        mongo_uri: str,
        collection_name: str = "common_group_details",
    ) -> set[str]:
        cache_key = f"{company_name}:{db_name}"
        cached = self._imo_cache.get(cache_key)
        if cached and (time.time() - cached["timestamp"]) < CACHE_TTL:
            return cached["imos"]

        if not db_name or not mongo_uri or not company_name:
            return set()

        try:
            db = await get_db(mongo_uri, db_name)
            collection = db[collection_name]
            result = await collection.find_one(
                {"$or": [{"companyName": company_name}, {"groupName": company_name}]},
                {"imoList": 1, "imo": 1, "_id": 0},
            )
            imo_set: set[str] = set()
            if result:
                for imo in result.get("imoList", []):
                    imo_set.add(str(imo))
                if result.get("imo"):
                    imo_set.add(str(result["imo"]))

            self._imo_cache[cache_key] = {"imos": imo_set, "timestamp": time.time()}
            return imo_set
        except Exception as e:
            logger.error("Error fetching IMO numbers for company %s: %s", company_name, e)
            return set()

    async def is_valid_imo_for_company(
        self,
        imo: str | int,
        company_name: Optional[str] = None,
        db_name: Optional[str] = None,
        mongo_uri: Optional[str] = None,
    ) -> bool:
        final_company = company_name or config.company_name
        if not final_company:
            return True
        if should_bypass_imo_filtering(final_company):
            return True

        final_db = db_name or config.group_details_db_name
        final_uri = mongo_uri or config.group_details_mongo_uri
        if not final_db or not final_uri:
            return True

        try:
            imo_set = await self.get_company_imo_set(final_company, final_db, final_uri)
            return str(imo) in imo_set
        except Exception:
            return True

    async def update_typesense_filter_with_company_imos(
        self,
        filter_by: str,
        db_name: Optional[str] = None,
        mongo_uri: Optional[str] = None,
    ) -> str:
        company_name = config.company_name
        if not company_name:
            return filter_by
        if should_bypass_imo_filtering(company_name):
            return filter_by

        final_db = db_name or config.group_details_db_name
        final_uri = mongo_uri or config.group_details_mongo_uri
        if not final_db or not final_uri:
            return filter_by

        try:
            imo_set = await self.get_company_imo_set(company_name, final_db, final_uri)
            if not imo_set:
                return filter_by
            imo_filter = f"imo:[{','.join(imo_set)}]"
            if filter_by and filter_by.strip():
                return f"{filter_by} && {imo_filter}"
            return imo_filter
        except Exception:
            return filter_by

    async def filter_imo_list_for_company(
        self,
        imo_list: list[int],
        db_name: Optional[str] = None,
        mongo_uri: Optional[str] = None,
    ) -> list[int]:
        company_name = config.company_name
        if not company_name:
            return imo_list
        if should_bypass_imo_filtering(company_name):
            return imo_list

        final_db = db_name or config.group_details_db_name
        final_uri = mongo_uri or config.group_details_mongo_uri
        if not final_db or not final_uri:
            return imo_list

        imo_set = await self.get_company_imo_set(company_name, final_db, final_uri)
        if not imo_set:
            return []
        return [imo for imo in imo_list if str(imo) in imo_set]


company_filter = CompanyFilterManager()
