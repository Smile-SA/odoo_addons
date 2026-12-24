from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

from odoo.modules.registry import Registry
from odoo.tests.common import BaseCase
from odoo.tests.result import OdooTestResult
from odoo.tools import config

from odoo.addons.smile_upgrade.models import registry as registry_module


class FakeUpgradeManager:
    def __init__(self, db_in_creation=False, upgrades=True):
        self.db_in_creation = db_in_creation
        self.upgrades = upgrades
        self.modules_to_upgrade = ["module_a"]
        self.modules_to_install_at_creation = ["module_b"]
        self.code_version = "test"

    def _get_upgrades(self):
        return True

    def pre_load(self):
        pass

    def post_load(self):
        pass

    def reload_translations(self):
        pass

    def set_db_version(self):
        pass


class TestRegistryNew(BaseCase):
    @contextmanager
    def _patched(self, db_in_creation, upgrades=True):
        manager = FakeUpgradeManager(db_in_creation, upgrades)
        calls = []

        def fake_native_new(db_name, **kwargs):
            # Snapshot the arguments: dicts may be modified afterwards
            calls.append({
                "install_modules": dict(kwargs["install_modules"]),
                "upgrade_modules": dict(kwargs["upgrade_modules"]),
                "reinit_modules": dict(kwargs.get("reinit_modules", ())),
            })
            report = OdooTestResult()
            report.testsRun = 1
            return SimpleNamespace(
                updated_modules=list(kwargs["upgrade_modules"]),
                _assertion_report=report,
            )

        saved = {k: config[k] for k in ("init", "update")}
        config["init"], config["update"] = {"base": True}, {}
        try:
            with mock.patch.object(
                registry_module, "native_new", fake_native_new
            ), mock.patch.object(
                registry_module, "_is_db_initialization", return_value=True
            ), mock.patch.object(
                registry_module, "UpgradeManager"
            ) as manager_cls:
                manager_cls.return_value.__enter__.return_value = manager
                yield calls
        finally:
            config["init"], config["update"] = saved["init"], saved["update"]

    def _new(self):
        # Same call as odoo.service.server.preload_registries: the config
        # dicts themselves are passed as arguments. Odoo forbids Registry.new
        # during the tests: call the function of the module directly.
        return registry_module.new.__func__(
            Registry,
            "db",
            update_module=True,
            install_modules=config["init"],
            upgrade_modules=config["update"],
        )

    def test_upgrade_existing_db(self):
        with self._patched(db_in_creation=False) as calls:
            self._new()
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["upgrade_modules"], {"module_a": True})
        self.assertEqual(calls[1]["upgrade_modules"], {})
        self.assertEqual(calls[1]["install_modules"], {})

    def test_upgrade_with_modules_updated_from_command_line(self):
        with self._patched(db_in_creation=False) as calls:
            config["update"]["module_c"] = True
            registry = registry_module.new.__func__(
                Registry,
                "db",
                update_module=True,
                install_modules=config["init"],
                upgrade_modules=config["update"],
                reinit_modules={"module_d": True},
            )
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            calls[0]["upgrade_modules"], {"module_a": True, "module_c": True})
        self.assertEqual(calls[0]["reinit_modules"], {"module_d": True})
        self.assertEqual(calls[1]["upgrade_modules"], {})
        self.assertEqual(calls[1]["reinit_modules"], {})
        # Otherwise Odoo would skip the tests of the updated modules
        self.assertCountEqual(
            registry.updated_modules, ["module_a", "module_c"])
        self.assertEqual(registry._assertion_report.testsRun, 2)

    def test_upgrade_db_creation(self):
        with self._patched(db_in_creation=True) as calls:
            self._new()
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            calls[0]["install_modules"], {"base": True, "module_b": True})
        self.assertEqual(calls[1]["install_modules"], {})
        self.assertEqual(calls[1]["upgrade_modules"], {})

    def test_db_creation_without_upgrade(self):
        with self._patched(db_in_creation=True, upgrades=False) as calls:
            self._new()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["install_modules"], {"base": True})

    def test_upgrade_db_creation_from_database_manager(self):
        # odoo.modules.db._initialize_db passes neither install_modules
        # nor upgrade_modules
        with self._patched(db_in_creation=True) as calls:
            registry_module.new.__func__(Registry, "db", update_module=True)
        self.assertEqual(len(calls), 2)
        self.assertIn("module_b", calls[0]["install_modules"])
        self.assertEqual(calls[1]["install_modules"], {})
