======================
Assets version
======================

.. |badge2| image:: https://img.shields.io/badge/licence-AGPL--3-blue.png
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3
.. |badge3| image:: https://img.shields.io/badge/github-Smile_SA%2Fodoo_addons-lightgray.png?logo=github
    :target: https://github.com/Smile-SA/odoo_addons/tree/19.0/smile_assets_version
    :alt: Smile-SA/odoo_addons

|badge2| |badge3|


This module modifies the hash generated in the assets links (ex: /web/assets/1a2b3c4/web.assets_backend.min.js).
Natively the hash is based on the modification date of the files in the filesystem. To prevent the assets from being
regenerated when the files are only touched (deployment, new container...), the hash is no longer based on the file date
but on the code version of smile_upgrade (ir_config_parameter: code.version).

It is only applied when the *server_environment* option is *preprod* or *prod*
(the value is case-insensitive and surrounding spaces are ignored: *Prod* and *PROD* are accepted).
The module only depends on *smile_upgrade* (and so on *base*/*web*): it does not need the *website* module.

**Important**

In *preprod* and *prod*, the hash only depends on the code version: the assets are regenerated
**only if code.version changes**. Any deployment that modifies assets (module installed or updated,
*ir.asset* created or changed, custom JS/SCSS...) **must include an upgrade** (smile_upgrade) that
increases the code version. Otherwise the URL of the bundles stays the same and users, and
the server, keep using the old assets.

**Table of contents**

.. contents::
   :local:

Requirements
============

This module depends on smile_upgrade module.

Configuration
=============

Set the environment in the *[smile_upgrade]* section of the Odoo configuration file
(the *[options]* section is still read, but Odoo 19 logs a warning for each unknown option)::

    [smile_upgrade]
    server_environment=prod

Bug Tracker
===========

Bugs are tracked on `GitHub Issues <https://github.com/Smile-SA/odoo_addons/issues>`_.
In case of trouble, please check there if your issue has already been reported.
If you spotted it first, help us smashing it by providing a detailed and welcomed
`feedback <https://github.com/Smile-SA/odoo_addons/issues/new?body=module:smile_assets_version%0Aversion:19.0%0A%0A**Steps%20to%20reproduce**%0A-%20...%0A%0A**Current%20behavior**%0A%0A**Expected%20behavior**>`_.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Authors
~~~~~~~

* Smile SA

Contributors
~~~~~~~~~~~~

* Julien DRECQ

Maintainers
~~~~~~~~~~~

This module is maintained by the Smile SA.

Since 1991 Smile has been a pioneer of technology and also the European expert in open source solutions.

.. image:: https://avatars0.githubusercontent.com/u/572339?s=200&v=4
   :alt: Smile SA
   :target: https://www.smile.eu

This module is part of the `odoo-addons <https://github.com/Smile-SA/odoo_addons>`_ project on GitHub.

You are welcome to contribute.
