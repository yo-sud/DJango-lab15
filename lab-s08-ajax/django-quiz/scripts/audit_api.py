"""Manual REST audit. Credentials are read from environment variables and never printed."""
import os
import requests

BASE = os.environ.get('LAB15_API_URL', '').rstrip('/')


def token(username_var, password_var):
    username, password = os.environ.get(username_var), os.environ.get(password_var)
    if not username or not password:
        raise SystemExit(f'Set {username_var} and {password_var} for this classroom audit.')
    response = requests.post(f'{BASE}/token/', json={'username': username, 'password': password}, timeout=10)
    print(f'POST /token/: {response.status_code}')
    response.raise_for_status()
    data = response.json()
    return data['access'], data['refresh']


def main():
    if not BASE:
        raise SystemExit('Set LAB15_API_URL (for example, from your local environment) before running this audit.')
    access, refresh = token('LAB15_USER', 'LAB15_PASSWORD')
    print('POST /token/refresh/:', requests.post(f'{BASE}/token/refresh/', json={'refresh': refresh}, timeout=10).status_code)
    print('GET /orders/ sin token:', requests.get(f'{BASE}/orders/', timeout=10).status_code)
    headers = {'Authorization': f'Bearer {access}'}
    orders = requests.get(f'{BASE}/orders/', headers=headers, timeout=10)
    print('GET /orders/ con Bearer:', orders.status_code)
    print('GET /products/ público:', requests.get(f'{BASE}/products/', timeout=10).status_code)

    product_id = int(os.environ['LAB15_PRODUCT_ID'])
    manipulated = requests.post(f'{BASE}/orders/', headers=headers, json={
        'items_data': [{'product_id': product_id, 'quantity': 1}], 'total': 0.01,
    }, timeout=10)
    print('POST /orders/ con total manipulado:', manipulated.status_code)
    if manipulated.ok:
        print('Total devuelto por API (calculado con DB):', manipulated.json()['total'])

    second_access, _ = token('LAB15_SECOND_USER', 'LAB15_SECOND_PASSWORD')
    if manipulated.ok:
        own_order_id = manipulated.json()['id']
        foreign = requests.get(f'{BASE}/orders/{own_order_id}/', headers={'Authorization': f'Bearer {second_access}'}, timeout=10)
        print('GET pedido ajeno:', foreign.status_code)


if __name__ == '__main__':
    main()
