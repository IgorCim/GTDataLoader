"""The new source API must check actual weather coverage without pymsis."""

from datetime import datetime, timezone
from pathlib import Path
import runpy

import pytest

from gtdataloader.errors import CacheError
from gtdataloader.services.source_requests import acquire_weather_source
from gtdataloader.storage.http import HTTPResult
from gtdataloader.storage.source_cache import SourceCache

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


class WeatherClient:
    allow_loopback_http = False

    def __init__(self, body):
        self.body = body
        self.urls = []

    def get(self, url, **kwargs):
        self.urls.append(url)
        return HTTPResult(self.body, url, url, None)


def body():
    return runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/check_products.py"))[
        "weather_fixture"
    ]()


def test_new_weather_source_checks_real_csv_and_hits_cache(tmp_path):
    client = WeatherClient(body())
    cache = SourceCache(tmp_path, client=client, clock=lambda: NOW)
    one = acquire_weather_source("2024-09-10", "2024-09-10T01:00", cache)
    two = acquire_weather_source("2024-09-10", "2024-09-10T01:00", cache)
    offline = acquire_weather_source("2024-09-10", "2024-09-10T01:00", cache, offline=True)
    assert (
        one.mode == "network" and two.mode == "validated_cache" and offline.mode == "offline_replay"
    )
    assert one.retrieved_at == two.retrieved_at == offline.retrieved_at
    assert len(client.urls) == 1 and client.urls[0].endswith("SW-Last5Years.csv")
    assert (
        one.coverage["required_ap_history_hours"] == 57
        and one.coverage["quality"] == "observed_only"
    )


@pytest.mark.parametrize("kind", ["predicted", "missing-history", "wrong-coverage"])
def test_weather_source_refuses_bad_content_and_coverage(tmp_path, kind):
    raw = body()
    if kind == "predicted":
        raw = raw.replace(b"OBS", b"PRD")
    elif kind == "missing-history":
        raw = b"\n".join(raw.splitlines()[:1] + raw.splitlines()[2:]) + b"\n"
    else:
        raw = raw.replace(b"2024-09-", b"2023-09-")
    client = WeatherClient(raw)
    cache = SourceCache(tmp_path, client=client, clock=lambda: NOW)
    with pytest.raises(CacheError):
        acquire_weather_source("2024-09-10", "2024-09-10T01:00", cache)
    assert len(client.urls) == 1 and not (tmp_path / "entries").exists()


@pytest.mark.parametrize(
    "start,end",
    [
        ("2024-09-10T00:01", "2024-09-11"),
        ("2024-09-11", "2024-09-10"),
        ("2020-01-01", "2024-01-01"),
    ],
)
def test_invalid_weather_request_before_io(tmp_path, start, end):
    client = WeatherClient(body())
    cache = SourceCache(tmp_path / "untouched", client=client, clock=lambda: NOW)
    with pytest.raises(ValueError):
        acquire_weather_source(start, end, cache)
    assert not client.urls and not (tmp_path / "untouched").exists()
