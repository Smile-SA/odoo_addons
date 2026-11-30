import hashlib

from odoo import api, models
from odoo.addons.base.models.assetsbundle import AssetsBundle
from odoo.addons.smile_upgrade.models.config import get_odoo_option

SERVER_ENVIRONMENTS = ("preprod", "prod")


class CustomAssetsBundle(AssetsBundle):
    """Assets bundle versioned by the code version of smile_upgrade."""

    def get_checksum(self, asset_type):
        environment = (get_odoo_option("server_environment") or "").strip().lower()
        if environment in SERVER_ENVIRONMENTS:
            code_version = (
                self.env["ir.config_parameter"].sudo().get_param("code.version")
            )
            if code_version:
                return hashlib.sha1(code_version.encode()).hexdigest()
        return super().get_checksum(asset_type)


class IrQweb(models.AbstractModel):
    _inherit = "ir.qweb"

    @api.model
    def _get_asset_bundle(self, *args, **kwargs):
        # The bundle is built by super() so that its constructor arguments
        # (assets_params, autoprefix, ...) follow the Odoo version without being
        # duplicated here; only its class is replaced.
        bundle = super()._get_asset_bundle(*args, **kwargs)
        bundle.__class__ = CustomAssetsBundle
        return bundle
