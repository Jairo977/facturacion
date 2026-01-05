import requests
import json

# Probar crear cliente
url = 'http://127.0.0.1:8000/api/v1/clientes/'
data = {
    'nombres': 'Juan',
    'apellidos': 'Pérez',
    'documento': '1234567890',
    'email': 'juan.perez@example.com',
    'telefono': '0987654321',
    'direccion': 'Calle Falsa 123'
}

try:
    response = requests.post(url, json=data, headers={'Content-Type': 'application/json'})
    print(f'Status: {response.status_code}')
    print(f'Response: {response.text}')
except Exception as e:
    print(f'Error: {e}')