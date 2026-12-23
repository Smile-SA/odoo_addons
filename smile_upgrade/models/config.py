import logging
import os
import sys

from odoo.tools import config, str2bool
from odoo.tools.safe_eval import safe_eval

from configparser import (
    ConfigParser, Error as ConfigParserError, NoSectionError, RawConfigParser)

_logger = logging.getLogger(__package__)

# Section of the Odoo configuration file holding the smile_upgrade options
SECTION = "smile_upgrade"


def _read_section_options():
    parser = RawConfigParser()
    if config["config"]:
        parser.read(config["config"])
    return dict(parser.items(SECTION)) if parser.has_section(SECTION) else {}


_section_options = _read_section_options()


def get_odoo_option(key, default=None):
    """Return a smile_upgrade option of the Odoo configuration file.

    Since Odoo 19, each unknown key of the [options] section logs "unknown
    option" as a WARNING, before any addon can declare it, and is stored as a
    raw string. The options are read from the [smile_upgrade] section, which
    Odoo ignores; the [options] section is still read for compatibility.
    """
    return _section_options.get(key, config.get(key, default))


def get_odoo_bool_option(key):
    return str2bool(get_odoo_option(key, False), default=False)


def get_upgrade_files(upgrades_path):
    """Return the path of the __upgrade__.py of each upgrade.

    An unreadable file raises an OSError: skipping it would lose the upgrade,
    as the database would still get the version of the code.
    """
    file_paths = []
    for dirname in os.listdir(upgrades_path):
        file_path = os.path.join(upgrades_path, dirname, "__upgrade__.py")
        try:
            open(file_path).close()
        except NotADirectoryError:
            continue
        except FileNotFoundError:
            _logger.warning("%s doesn't exist", file_path)
            continue
        file_paths.append(file_path)
    return file_paths


def _stop_if_unreadable(upgrades_path, config_file):
    """Stop Odoo when the upgrades cannot be read.

    Otherwise the new code would run on a database that is not upgraded.
    Odoo only logs the exceptions raised by a server-wide module and starts
    without it: SystemExit is the one that stops the server.
    """
    try:
        get_upgrade_files(upgrades_path)
        parser = ConfigParser()
        with open(config_file) as upgrade_conf:
            parser.read_file(upgrade_conf)
        parser.get("options", "version")
    except (OSError, ConfigParserError) as error:
        _logger.critical(
            "Stopping Odoo server: the `upgrades_path` option is set to %r "
            "(%s), but the upgrades cannot be read: %s",
            upgrades_path, os.path.abspath(upgrades_path), error)
        sys.exit(1)


class ConfigManager(object):
    """Configuration Manager"""

    def __init__(self):
        self.options = {}
        self._get_default_options()
        self.load()

    def get(self, key, default=None):
        return self.options.get(key, default)

    def _get_default_options(self):
        upgrade_path = get_odoo_option("upgrades_path", "")
        if not upgrade_path:
            _logger.warning("Unspecified `upgrades_path` option "
                            "in Odoo configuration file")
            return
        config_file = os.path.join(upgrade_path, "upgrade.conf")
        _stop_if_unreadable(upgrade_path, config_file)
        self.options["upgrades_path"] = upgrade_path
        self.options["config_file"] = config_file
        self.options["force_reload_upgrade"] = get_odoo_bool_option(
            "force_reload_upgrade"
        )

    def load(self):
        config_file = self.options.get("config_file")
        if not config_file:
            return
        config = ConfigParser()
        try:
            config.read_file(open(config_file))
            self._check_config_file(config)
            for (key, value) in config.items("options"):
                if value in ("True", "False"):
                    value = safe_eval(value)
                self.options[key] = value
        except (IOError, NoSectionError):
            return

    def _check_config_file(self, config):
        for section in config.sections():
            if section != "options":
                _logger.warning("Only options section is taken into "
                                "account in upgrades configuration")


configuration = ConfigManager()
