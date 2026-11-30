{
    "name": "Smile Assets Version",
    "version": "19.0.1.0.0",
    "sequence": 100,
    "category": "Tools",
    "author": "Smile",
    "license": "AGPL-3",
    "website": "http://www.smile.fr",
    "summary": "Assets version based on the code version of smile_upgrade",
    "description": """
This module replaces the checksum of the assets bundles by a checksum based on
the code version of smile_upgrade when server_environment is preprod or prod.

WARNING: in these environments the assets are no longer regenerated unless
code.version changes. Any deployment that modifies assets (module installed or
updated, ir.asset, custom JS/SCSS...) MUST include an upgrade (smile_upgrade)
that increases code.version, otherwise users keep getting the old assets.
    """,
    "depends": ["smile_upgrade"],
    "data": [],
    "installable": True,
    "auto_install": False,
    "application": False,
}
