"""
CraftConnect Verification Test Suite (Supabase Backend)
Verifies all public routes, authentication, role-based dashboards, cart, and live Supabase persistence.
"""

import unittest
from app import app
from supabase_client import sb


class CraftConnectTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

    def test_01_public_routes(self):
        endpoints = [
            '/', '/shop', '/product/1', '/artisans', '/artisan/2',
            '/about', '/contact', '/login', '/register', '/forgot-password', '/cart'
        ]
        for ep in endpoints:
            response = self.client.get(ep)
            self.assertEqual(
                response.status_code, 200,
                f"Endpoint {ep} returned status {response.status_code}"
            )
            print(f"✓ {ep} loads OK from Supabase (Status 200)")

    def test_02_contact_submission(self):
        test_email = 'rohan.verma.sbtest@example.com'
        response = self.client.post('/contact', data={
            'name': 'Rohan Verma',
            'email': test_email,
            'phone': '+91 98765 00000',
            'subject': 'Inquiry about Terracotta shipping',
            'message': 'Can terracotta pots be safely couriered to Leh Ladakh?'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'submitted', response.data.lower())

        msg = sb.select('contact_messages', 'id', filters={'email': f'eq.{test_email}'}, single=True)
        self.assertIsNotNone(msg)
        sb.delete('contact_messages', {'id': f"eq.{msg['id']}"})
        print("✓ Contact form submission & Supabase persistence verified")

    def test_03_customer_login_cart_and_checkout_flow(self):
        # 1. Login as customer (Arjun Patel)
        login_res = self.client.post('/login', data={
            'identifier': 'arjun@example.com',
            'password': 'customer123'
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b'Arjun Patel', login_res.data)

        # 2. Add product 1 to cart
        add_res = self.client.post('/cart/add/1', data={'quantity': '1'}, follow_redirects=True)
        self.assertEqual(add_res.status_code, 200)

        # 3. Apply coupon
        coupon_res = self.client.post('/cart/coupon', data={'coupon_code': 'CRAFT10'}, follow_redirects=True)
        self.assertEqual(coupon_res.status_code, 200)

        # 4. View Checkout
        checkout_view = self.client.get('/checkout')
        self.assertEqual(checkout_view.status_code, 200)

        # 5. Place order
        order_post = self.client.post('/checkout', data={
            'address_id': 1,
            'payment_method': 'UPI',
            'notes': 'Automated Supabase test order'
        }, follow_redirects=True)
        self.assertEqual(order_post.status_code, 200)
        self.assertIn(b'Order Confirmed', order_post.data)

        # Clean up test order & restore product 1 stock
        test_orders = sb.select(
            'orders', 'id', filters={'notes': 'eq.Automated Supabase test order'}
        )
        for o in test_orders:
            sb.delete('orders', {'id': f"eq.{o['id']}"})
        p1 = sb.select('products', 'stock', filters={'id': 'eq.1'}, single=True)
        if p1:
            sb.update('products', {'stock': int(p1['stock']) + 1}, {'id': 'eq.1'})
        print("✓ Customer login, cart, discount, checkout & Supabase order verified")

    def test_04_customer_dashboard_addresses(self):
        arjun = sb.select('users', 'id', filters={'email': 'eq.arjun@example.com'}, single=True)
        self.assertIsNotNone(arjun)

        with self.client.session_transaction() as sess:
            sess['user_id'] = arjun['id']
            sess['username'] = 'arjun_patel'
            sess['role'] = 'customer'
            sess['full_name'] = 'Arjun Patel'

        res = self.client.get('/customer/dashboard?tab=addresses')
        self.assertEqual(res.status_code, 200)

        add_addr = self.client.post('/customer/address/add', data={
            'full_name': 'Arjun Vacation Home SBTest',
            'phone': '+91 98450 12345',
            'address_line': 'Hilltop Cottage, Coorg',
            'city': 'Madikeri',
            'state': 'Karnataka',
            'pincode': '571201',
            'is_default': '0'
        }, follow_redirects=True)
        self.assertEqual(add_addr.status_code, 200)

        created = sb.select(
            'addresses', 'id', filters={'full_name': 'eq.Arjun Vacation Home SBTest'}, single=True
        )
        self.assertIsNotNone(created)
        sb.delete('addresses', {'id': f"eq.{created['id']}"})
        print("✓ Customer dashboard address management verified in Supabase")

    def test_05_artisan_dashboard_and_product_crud(self):
        mohan = sb.select('users', 'id', filters={'email': 'eq.mohan.pottery@craftconnect.in'}, single=True)
        self.assertIsNotNone(mohan)

        with self.client.session_transaction() as sess:
            sess['user_id'] = mohan['id']
            sess['username'] = 'mohan_pottery'
            sess['role'] = 'artisan'
            sess['full_name'] = 'Mohan Lal Kumhar'
            sess['approval_status'] = 'approved'

        res = self.client.get('/artisan/dashboard')
        self.assertEqual(res.status_code, 200)

        add_craft = self.client.post('/artisan/product/add', data={
            'title': 'Test Handcrafted Terracotta Plate SB',
            'category_id': 1,
            'price': '750',
            'stock': '8',
            'description': 'Hand-spun terracotta dinner plate with organic ochre motifs.',
            'material': 'Riverbed Clay',
            'dimensions': '10 inches',
            'care_instructions': 'Gentle hand wash',
            'model_3d': 'vase_terracotta',
            'image_url': 'https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=800&q=80'
        }, follow_redirects=True)
        self.assertEqual(add_craft.status_code, 200)

        p = sb.select(
            'products', 'id', filters={'title': 'eq.Test Handcrafted Terracotta Plate SB'}, single=True
        )
        self.assertIsNotNone(p)
        new_pid = p['id']

        edit_craft = self.client.post(f'/artisan/product/edit/{new_pid}', data={
            'title': 'Test Handcrafted Terracotta Plate SB (Updated)',
            'category_id': 1,
            'price': '850',
            'stock': '12',
            'description': 'Updated description.',
            'material': 'Riverbed Clay',
            'dimensions': '10 inches',
            'care_instructions': 'Gentle hand wash',
            'model_3d': 'vase_terracotta',
            'image_url': 'https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=800&q=80'
        }, follow_redirects=True)
        self.assertEqual(edit_craft.status_code, 200)

        p_updated = sb.select('products', 'price', filters={'id': f'eq.{new_pid}'}, single=True)
        self.assertEqual(float(p_updated['price']), 850.0)

        del_craft = self.client.post(f'/artisan/product/delete/{new_pid}', follow_redirects=True)
        self.assertEqual(del_craft.status_code, 200)
        p_deleted = sb.select('products', 'id', filters={'id': f'eq.{new_pid}'}, single=True)
        self.assertIsNone(p_deleted)
        print("✓ Artisan Product CRUD (Add, Edit, Price Update, Delete) verified in Supabase")

    def test_06_admin_dashboard_controls(self):
        admin = sb.select('users', 'id', filters={'email': 'eq.admin@craftconnect.in'}, single=True)
        govind = sb.select('users', 'id,approval_status', filters={'email': 'eq.govind@craftconnect.in'}, single=True)
        self.assertIsNotNone(admin)
        self.assertIsNotNone(govind)

        with self.client.session_transaction() as sess:
            sess['user_id'] = admin['id']
            sess['username'] = 'admin'
            sess['role'] = 'admin'
            sess['full_name'] = 'Rajeev Sharma'

        res = self.client.get('/admin/dashboard')
        self.assertEqual(res.status_code, 200)

        approve_res = self.client.post(f"/admin/artisan/approve/{govind['id']}", follow_redirects=True)
        self.assertEqual(approve_res.status_code, 200)

        user_govind = sb.select('users', 'approval_status', filters={'id': f"eq.{govind['id']}"}, single=True)
        self.assertEqual(user_govind['approval_status'], 'approved')

        # Restore original pending state for demo consistency
        sb.update('users', {'approval_status': govind['approval_status']}, {'id': f"eq.{govind['id']}"})
        print("✓ Admin Dashboard & Artisan Account Approval verified in Supabase")


if __name__ == '__main__':
    unittest.main()
