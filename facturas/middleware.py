"""Middleware personalizado para asegurar UTF-8 en todas las respuestas"""


class UTF8Middleware:
    """Asegura que todas las respuestas tengan charset UTF-8"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Asegura UTF-8 en application/json
        if 'application/json' in response.get('Content-Type', ''):
            content_type = response['Content-Type']
            if 'charset' not in content_type:
                response['Content-Type'] = f'{content_type}; charset=utf-8'
        
        # Asegura UTF-8 en text/html
        if 'text/html' in response.get('Content-Type', ''):
            content_type = response['Content-Type']
            if 'charset' not in content_type:
                response['Content-Type'] = f'{content_type}; charset=utf-8'
        
        return response
