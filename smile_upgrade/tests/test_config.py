import os
import tempfile
from configparser import RawConfigParser

from odoo.tests.common import BaseCase

from odoo.addons.smile_upgrade.models import config as config_module


class TestOdooOptions(BaseCase):
    def _load_odoo_config(self, content):
        """Read the content as Odoo does: it keeps the [options] section."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        config_path = os.path.join(directory.name, "odoo.conf")
        with open(config_path, "w") as config_file:
            config_file.write(content)
        parser = RawConfigParser()
        parser.read(config_path)
        self.patch(config_module, "config", {
            **parser["options"], "config": config_path})
        self.patch(config_module, "_section_options",
                   config_module._read_section_options())

    def test_option_in_smile_upgrade_section(self):
        self._load_odoo_config(
            "[options]\n[smile_upgrade]\nupgrades_path=upgrades\n")
        self.assertEqual(
            config_module.get_odoo_option("upgrades_path"), "upgrades")

    def test_option_in_options_section(self):
        self._load_odoo_config("[options]\nupgrades_path=upgrades\n")
        self.assertEqual(
            config_module.get_odoo_option("upgrades_path"), "upgrades")

    def test_smile_upgrade_section_has_priority(self):
        self._load_odoo_config(
            "[options]\nupgrades_path=old\n"
            "[smile_upgrade]\nupgrades_path=new\n")
        self.assertEqual(
            config_module.get_odoo_option("upgrades_path"), "new")

    def test_unset_option(self):
        self._load_odoo_config("[options]\n")
        self.assertEqual(
            config_module.get_odoo_option("upgrades_path", "default"),
            "default")
        self.assertIs(
            config_module.get_odoo_bool_option("stop_after_upgrades"), False)

    def _assert_boolean_option(self, content):
        for value, expected in (("True", True), ("False", False)):
            with self.subTest(value=value):
                self._load_odoo_config(content % value)
                self.assertIs(
                    config_module.get_odoo_bool_option("stop_after_upgrades"),
                    expected)

    def test_boolean_option_in_smile_upgrade_section(self):
        self._assert_boolean_option(
            "[options]\n[smile_upgrade]\nstop_after_upgrades=%s\n")

    def test_boolean_option_in_options_section(self):
        self._assert_boolean_option("[options]\nstop_after_upgrades=%s\n")


class TestUpgradesPath(BaseCase):
    def setUp(self):
        super().setUp()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.upgrades_path = directory.name
        self.config_file = os.path.join(self.upgrades_path, "upgrade.conf")

    def _create_config_manager(self, upgrades_path):
        options = {"upgrades_path": upgrades_path}
        self.patch(config_module, "get_odoo_option",
                   lambda key, default=None: options.get(key, default))
        return config_module.ConfigManager()

    def _write_config_file(self, content="[options]\nversion=1.2\n"):
        with open(self.config_file, "w") as config_file:
            config_file.write(content)

    def _write_upgrade_file(self, directory):
        path = os.path.join(self.upgrades_path, directory, "__upgrade__.py")
        os.makedirs(os.path.dirname(path))
        open(path, "w").close()
        return path

    def _assert_stopped(self, upgrades_path):
        with self.assertLogs(config_module._logger, "CRITICAL") as logs, \
                self.assertRaises(SystemExit) as stop:
            self._create_config_manager(upgrades_path)
        self.assertEqual(stop.exception.code, 1)
        self.assertIn(upgrades_path, logs.output[0])
        return logs.output[0]

    def test_valid_path(self):
        self._write_config_file()
        config_manager = self._create_config_manager(self.upgrades_path)
        self.assertEqual(config_manager.get("version"), "1.2")

    def test_unset_path_does_not_stop(self):
        with self.assertLogs(config_module._logger, "WARNING"):
            config_manager = self._create_config_manager("")
        self.assertIsNone(config_manager.get("upgrades_path"))

    def test_missing_directory_stops(self):
        self._assert_stopped(os.path.join(self.upgrades_path, "missing"))

    def test_file_instead_of_directory_stops(self):
        self._write_config_file()
        self._assert_stopped(self.config_file)

    def test_missing_config_file_stops(self):
        self._assert_stopped(self.upgrades_path)

    def test_config_file_without_version_stops(self):
        for content in ("", "[options]\n", "version=1.2\n"):
            with self.subTest(content=content):
                self._write_config_file(content)
                self._assert_stopped(self.upgrades_path)

    def test_unreadable_upgrade_stops(self):
        def deny_upgrade_files(path):
            if path.endswith("__upgrade__.py"):
                raise PermissionError("access denied")
            return open(path)

        self._write_config_file()
        self._write_upgrade_file("1.0.0")
        self.patch(config_module, "open", deny_upgrade_files)
        log = self._assert_stopped(self.upgrades_path)
        self.assertIn("access denied", log)

    def test_only_direct_directories_are_upgrades(self):
        self._write_config_file()
        direct_upgrade = self._write_upgrade_file("1.0.0")
        self._write_upgrade_file("old/0.9.0")
        with self.assertLogs(config_module._logger, "WARNING"):
            upgrade_files = config_module.get_upgrade_files(self.upgrades_path)
        self.assertEqual(upgrade_files, [direct_upgrade])
