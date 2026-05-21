import pytest
import yaml
from src.common.config import Config


class TestConfig:
    def test_load_config(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('{"app": {"name": "test", "port": 8080}}')
        config = Config(str(config_file))
        assert config.get("app.name") == "test"
        assert config.get("app.port") == 8080

    def test_load_yaml_config(self, tmp_path):
        config_data = {"app": {"name": "test-yaml", "port": 9090}}
        config_file = tmp_path / "config.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)
        config = Config(str(config_file))
        assert config.get("app.name") == "test-yaml"
        assert config.get("app.port") == 9090

    def test_load_yml_config(self, tmp_path):
        config_data = {"database": {"host": "localhost", "port": 5432}}
        config_file = tmp_path / "config.yml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)
        config = Config(str(config_file))
        assert config.get("database.host") == "localhost"
        assert config.get("database.port") == 5432

    def test_unsupported_extension(self, tmp_path):
        config_file = tmp_path / "config.toml"
        config_file.write_text("[test]\nkey = 'value'")
        with pytest.raises(ValueError, match="Unsupported config file format"):
            Config(str(config_file))

    def test_load_yaml_equivalent_to_json(self, tmp_path):
        data = {"server": {"host": "0.0.0.0", "port": 8000, "debug": True}}
        json_file = tmp_path / "config.json"
        json_file.write_text('{"server": {"host": "0.0.0.0", "port": 8000, "debug": true}}')
        yaml_file = tmp_path / "config.yaml"
        with open(yaml_file, "w") as f:
            yaml.dump(data, f)
        json_config = Config(str(json_file))
        yaml_config = Config(str(yaml_file))
        assert json_config.to_dict() == yaml_config.to_dict()

    def test_default_value(self):
        config = Config()
        assert config.get("nonexistent.key", "default") == "default"

    def test_set_value(self):
        config = Config()
        config.set("database.host", "localhost")
        assert config.get("database.host") == "localhost"

    def test_nested_set(self):
        config = Config()
        config.set("a.b.c.d", "value")
        assert config.get("a.b.c.d") == "value"

    def test_to_dict(self):
        config = Config()
        config.set("key1", "value1")
        config.set("key2", "value2")
        data = config.to_dict()
        assert data["key1"] == "value1"
        assert data["key2"] == "value2"
