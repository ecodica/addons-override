# Part of Odoo. See LICENSE file for full copyright and licensing details.

# Override upstream post_init_hook: do not auto-install Odoo standard 'ai' because Openworx AI (ow_ai) is used instead.
def _auto_install_ai(env):
    return
