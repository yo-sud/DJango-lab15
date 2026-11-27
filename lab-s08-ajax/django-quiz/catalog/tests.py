from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from .models import Category, Order, Product


@override_settings(SECRET_KEY='lab15-test-key-not-for-production')
class JWTStorePermissionsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(username='customer', password='safe-test-pass')
        self.other = User.objects.create_user(username='other', password='safe-test-pass')
        self.staff = User.objects.create_user(username='staff', password='safe-test-pass', is_staff=True)
        self.category = Category.objects.create(name='Testing')
        self.product = Product.objects.create(name='Test item', price='10.25', stock=5, category=self.category)
        self.client = APIClient()

    def token_pair(self, username='customer'):
        response = self.client.post('/api/token/', {'username': username, 'password': 'safe-test-pass'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('user', response.data)
        return response.data

    def test_public_catalog_but_staff_only_writes(self):
        self.assertEqual(self.client.get('/api/products/').status_code, 200)
        self.assertEqual(self.client.get('/api/categories/').status_code, 200)
        payload = {'name': 'New item', 'price': '4.00', 'stock': 3, 'category_id': self.category.pk}
        self.assertEqual(self.client.post('/api/products/', payload, format='json').status_code, 401)
        pair = self.token_pair()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {pair['access']}")
        self.assertEqual(self.client.post('/api/products/', payload, format='json').status_code, 403)
        staff_pair = self.token_pair('staff')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {staff_pair['access']}")
        self.assertEqual(self.client.post('/api/products/', payload, format='json').status_code, 201)

    def test_orders_require_jwt_and_return_only_owner(self):
        self.assertEqual(self.client.get('/api/orders/').status_code, 401)
        pair = self.token_pair()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {pair['access']}")
        created = self.client.post('/api/orders/', {'items_data': [{'product_id': self.product.pk, 'quantity': 2}], 'total': 0.01}, format='json')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['total'], 20.5)
        order = Order.objects.get(pk=created.data['id'])
        self.assertEqual(order.items.get().unit_price, Decimal('10.25'))
        other_pair = self.token_pair('other')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {other_pair['access']}")
        self.assertEqual(self.client.get(f"/api/orders/{order.pk}/").status_code, 404)
        self.assertEqual(self.client.get('/api/orders/').data, [])

    def test_refresh_endpoint_and_expired_access(self):
        pair = self.token_pair()
        refresh = self.client.post('/api/token/refresh/', {'refresh': pair['refresh']}, format='json')
        self.assertEqual(refresh.status_code, 200)
        expired = AccessToken.for_user(self.customer)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired}')
        self.assertEqual(self.client.get('/api/orders/').status_code, 401)
