import os
import yaml

_config = None


def load_config() -> dict:
    global _config
    if _config is not None:
        return _config
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path) as f:
        _config = yaml.safe_load(f)
    for model in _config.get("models", []):
        env_key = f"{model['id'].upper().replace('-', '_')}_API_KEY"
        env_val = os.environ.get(env_key)
        if env_val:
            model["api_key"] = env_val
    return _config


def get_models() -> list[dict]:
    return load_config().get("models", [])


def get_model_by_id(model_id: str) -> dict | None:
    for m in get_models():
        if m["id"] == model_id:
            return m
    return None


def get_defaults() -> dict:
    return load_config().get("defaults", {})
