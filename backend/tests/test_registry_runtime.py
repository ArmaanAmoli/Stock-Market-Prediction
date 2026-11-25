from api.registry import ModelRegistry
from ml.config import STOCKS


def test_comparison_loads_without_model_inference():
    registry = ModelRegistry(cache_size=2)
    comparison = registry.comparison(STOCKS[0].ticker)
    assert len(comparison) == 6
    assert sum(row["selected_champion"] for row in comparison) == 1
    assert registry.health()["models_loaded"] == 0


def test_model_cache_is_bounded_and_latest_packages_load():
    registry = ModelRegistry(cache_size=2)
    for stock in STOCKS[:3]:
        package = registry.load_package(stock.ticker)
        assert package["ticker"] == stock.ticker
    assert registry.health()["models_loaded"] == 2
    assert len(registry._cache) == 2
    assert STOCKS[0].ticker not in registry._cache
