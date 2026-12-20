from uuid import uuid4

from odoo.fields import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestAccessRolesMenuCache(TransactionCase):

    def test_load_menus_isolated_between_users_with_identical_groups(self):
        token = uuid4().hex[:6]
        groups = self.env.ref('base.group_user') | self.env.ref('base.group_partner_manager')
        role = self.env['access.role'].create({
            'name': f'Menu Cache Role {token}',
            'groups_ids': [Command.set(groups.ids)],
        })
        user_a = self.env['res.users'].create({
            'name': f'Role Cache A {token}',
            'login': f'role_cache_a_{token}',
            'group_ids': [Command.set(groups.ids)],
            'access_role_id': role.id,
        })
        user_b = self.env['res.users'].create({
            'name': f'Role Cache B {token}',
            'login': f'role_cache_b_{token}',
            'group_ids': [Command.set(groups.ids)],
        })
        self.assertEqual(set(user_a.group_ids.ids), set(user_b.group_ids.ids))

        admin_root = self.env.ref('access_roles.access_role_menu_root', raise_if_not_found=False)
        root_ids = [
            mid for mid in self.env['ir.ui.menu'].with_user(user_b).load_menus_root()['all_menu_ids']
            if not admin_root or mid != admin_root.id
        ]
        self.assertTrue(root_ids)
        target_menu_id = root_ids[0]

        mgmt = self.env['role.management'].create({
            'name': f'Mgmt Cache {token}',
            'role_ids': [Command.set(role.ids)],
            'menu_ids': [Command.set([target_menu_id])],
        })

        # Order 1: user_b warms cache first, user_a must still see restricted menus.
        menus_b = self.env['ir.ui.menu'].with_user(user_b).load_menus(False)
        menus_a = self.env['ir.ui.menu'].with_user(user_a).load_menus(False)
        self.assertIn(target_menu_id, menus_b)
        self.assertNotIn(target_menu_id, menus_a)
        self.assertIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_b).load_menus_root()['all_menu_ids'])
        self.assertNotIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_a).load_menus_root()['all_menu_ids'])

        # Order 2: restricted user_a warms cache first, user_b must still see target_menu_id.
        self.env.registry.clear_cache()
        self.assertNotIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_a).load_menus(False))
        self.assertIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_b).load_menus(False))
        self.assertNotIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_a).load_menus_root()['all_menu_ids'])
        self.assertIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_b).load_menus_root()['all_menu_ids'])

        # Clearing menu_ids on role.management invalidates menu cache automatically.
        mgmt.write({'menu_ids': [Command.clear()]})
        self.assertIn(target_menu_id, self.env['ir.ui.menu'].with_user(user_a).load_menus(False))
