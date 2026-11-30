import hashlib
from unittest.mock import patch

from odoo.tests.common import TransactionCase

from odoo.addons.smile_assets_version.models import ir_qweb

BUNDLE = "web.assets_backend"


class TestAssetsVersion(TransactionCase):
    def _bundle(self):
        return self.env["ir.qweb"]._get_asset_bundle(BUNDLE, css=True, js=True)

    def _set_code_version(self, version):
        self.env["ir.config_parameter"].sudo().set_param("code.version", version)

    def _patch_environment(self, value):
        return patch.object(ir_qweb, "get_odoo_option", return_value=value)

    def test_bundle_class(self):
        self.assertIsInstance(self._bundle(), ir_qweb.CustomAssetsBundle)

    def test_prod_uses_code_version(self):
        self._set_code_version("1.2.3")
        expected = hashlib.sha1(b"1.2.3").hexdigest()
        for environment in ir_qweb.SERVER_ENVIRONMENTS:
            with self._patch_environment(environment):
                bundle = self._bundle()
                for asset_type in ("css", "js"):
                    self.assertEqual(bundle.get_checksum(asset_type), expected)
                self.assertEqual(bundle.get_version("js"), expected[:7])

    def test_environment_is_normalized(self):
        self._set_code_version("1.2.3")
        expected = hashlib.sha1(b"1.2.3").hexdigest()
        for environment in ("Prod", "PROD", " prod ", "PreProd"):
            with self._patch_environment(environment):
                self.assertEqual(self._bundle().get_checksum("js"), expected)

    def test_new_code_version_changes_checksum(self):
        with self._patch_environment("prod"):
            self._set_code_version("1.0.0")
            before = self._bundle().get_checksum("js")
            self._set_code_version("1.0.1")
            self.assertNotEqual(self._bundle().get_checksum("js"), before)

    def test_other_environment_keeps_native_checksum(self):
        self._set_code_version("1.2.3")
        native = super(ir_qweb.CustomAssetsBundle, self._bundle()).get_checksum("js")
        with self._patch_environment("dev"):
            self.assertEqual(self._bundle().get_checksum("js"), native)

    def test_no_code_version_keeps_native_checksum(self):
        self._set_code_version(False)
        native = super(ir_qweb.CustomAssetsBundle, self._bundle()).get_checksum("js")
        with self._patch_environment("prod"):
            self.assertEqual(self._bundle().get_checksum("js"), native)
