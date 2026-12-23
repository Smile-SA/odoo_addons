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
