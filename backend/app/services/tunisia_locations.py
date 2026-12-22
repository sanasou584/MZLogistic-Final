import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _location_index() -> dict[str, dict[str, frozenset[str]]]:
    app_data = Path(__file__).resolve().parents[1] / "data" / "tunisia-locations.json"
    workspace_data = Path(__file__).resolve().parents[3] / "docs" / "tunisia-locations.json"
    source = next((path for path in (app_data, workspace_data) if path.exists()), None)
    if source is None:
        raise RuntimeError("Le référentiel des localités tunisiennes est introuvable")

    with source.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    return {
        governorate["name"]: {
            delegation["name"]: frozenset(delegation["localities"])
            for delegation in governorate["delegations"]
        }
        for governorate in payload["governorates"]
    }


def is_canonical_location(
    gouvernorat: str | None,
    delegation: str | None,
    localite: str | None,
) -> bool:
    governorate_name = str(gouvernorat or "").strip()
    delegation_name = str(delegation or "").strip()
    locality_name = str(localite or "").strip()
    if not governorate_name or not delegation_name or not locality_name:
        return False

    delegations = _location_index().get(governorate_name)
    return locality_name in (delegations or {}).get(delegation_name, ())
