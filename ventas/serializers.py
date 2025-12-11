from rest_framework import serializers
from django.db import transaction
from .models import Cliente, Producto, NotaVenta, NotaItem


class ClienteSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Cliente con validaciones optimizadas"""
    
    nombre_completo = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = Cliente
        fields = [
            'id', 'nombres', 'apellidos', 'nombre_completo',
            'documento', 'email', 'telefono', 'direccion'
        ]
        read_only_fields = ['id', 'nombre_completo']
    
    def get_nombre_completo(self, obj):
        """Retornar nombre completo del cliente"""
        return str(obj)
    
    def validate_documento(self, value):
        """Validar formato del documento"""
        if value and len(value) < 5:
            raise serializers.ValidationError(
                "El documento debe tener al menos 5 caracteres"
            )
        return value
    
    def validate_email(self, value):
        """Validar unicidad del email"""
        if not value:
            return value
            
        queryset = Cliente.objects.filter(email=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
            
        if queryset.exists():
            raise serializers.ValidationError(
                "Este email ya está registrado por otro cliente"
            )
        return value


class ProductoSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Producto con validaciones de negocio"""
    
    categoria_display = serializers.CharField(
        source='get_categoria_display',
        read_only=True
    )
    tipo_display = serializers.CharField(
        source='get_tipo_display',
        read_only=True
    )
    
    class Meta:
        model = Producto
        fields = [
            'id', 'codigo', 'nombre', 'tipo', 'tipo_display', 
            'categoria', 'categoria_display', 'almacenamiento', 'ram', 
            'precio', 'sku'
        ]
        read_only_fields = ['id', 'codigo']
    
    def validate_precio(self, value):
        """Validar que el precio sea positivo"""
        if value <= 0:
            raise serializers.ValidationError(
                "El precio debe ser mayor a 0"
            )
        return value
    
    def validate(self, data):
        """Validaciones cruzadas para productos tipo laptop"""
        categoria = data.get('categoria', getattr(self.instance, 'categoria', None))
        
        if categoria == 'laptop':
            almacenamiento = data.get('almacenamiento')
            ram = data.get('ram')
            
            if not almacenamiento:
                raise serializers.ValidationError({
                    'almacenamiento': 'Las laptops requieren especificar almacenamiento'
                })
            if not ram:
                raise serializers.ValidationError({
                    'ram': 'Las laptops requieren especificar RAM'
                })
        
        return data


class ProductoSearchSerializer(serializers.ModelSerializer):
    """Serializer ligero para autocompletado de productos"""
    class Meta:
        model = Producto
        fields = ['id', 'codigo', 'nombre', 'precio', 'categoria', 'almacenamiento', 'ram']


class NotaItemSerializer(serializers.ModelSerializer):
    """Serializer para items de nota de venta"""
    
    subtotal = serializers.DecimalField(
        source='total_linea', 
        max_digits=12, 
        decimal_places=2, 
        read_only=True
    )
    
    class Meta:
        model = NotaItem
        fields = [
            'id', 'codigo', 'descripcion', 'cantidad', 
            'precio_unitario', 'descuento', 'subtotal'
        ]
        read_only_fields = ['id', 'subtotal']
    
    def validate_cantidad(self, value):
        """Validar que la cantidad sea positiva"""
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor a 0")
        return value
    
    def validate_precio_unitario(self, value):
        """Validar que el precio unitario sea positivo"""
        if value <= 0:
            raise serializers.ValidationError("El precio unitario debe ser mayor a 0")
        return value
    
    def validate_descuento(self, value):
        """Validar que el descuento no sea negativo"""
        if value < 0:
            raise serializers.ValidationError("El descuento no puede ser negativo")
        return value
    
    def validate(self, data):
        """Validar que el descuento no sea mayor al subtotal"""
        cantidad = data.get('cantidad', 1)
        precio = data.get('precio_unitario', 0)
        descuento = data.get('descuento', 0)
        
        subtotal = float(cantidad) * float(precio)
        if float(descuento) > subtotal:
            raise serializers.ValidationError({
                'descuento': 'El descuento no puede ser mayor al subtotal del item'
            })
        return data


class NotaVentaListSerializer(serializers.ModelSerializer):
    """Serializer simplificado para listar notas de venta"""
    
    cliente_nombre = serializers.CharField(source='cliente.__str__', read_only=True)
    vendedor_display = serializers.CharField(source='get_vendedor_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    forma_pago_display = serializers.CharField(source='get_forma_pago_display', read_only=True)
    cantidad_items = serializers.SerializerMethodField()
    
    class Meta:
        model = NotaVenta
        fields = [
            'id', 'numero', 'fecha', 'cliente', 'cliente_nombre',
            'vendedor', 'vendedor_display', 'forma_pago', 'forma_pago_display',
            'estado', 'estado_display', 'subtotal', 'impuesto_valor', 
            'total', 'cantidad_items'
        ]
        read_only_fields = ['id', 'numero', 'subtotal', 'impuesto_valor', 'total']
    
    def get_cantidad_items(self, obj):
        """Obtener la cantidad de items en la nota"""
        return obj.items.count()


class NotaVentaDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado para notas de venta con items anidados"""
    
    items = NotaItemSerializer(many=True)
    cliente_data = ClienteSerializer(source='cliente', read_only=True)
    vendedor_display = serializers.CharField(source='get_vendedor_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    forma_pago_display = serializers.CharField(source='get_forma_pago_display', read_only=True)
    
    class Meta:
        model = NotaVenta
        fields = [
            'id', 'numero', 'serie', 'sucursal', 'fecha', 
            'cliente', 'cliente_data', 'vendedor', 'vendedor_display',
            'canal', 'forma_pago', 'forma_pago_display', 'estado', 'estado_display',
            'subtotal', 'impuesto_nombre', 'impuesto_porcentaje', 
            'impuesto_valor', 'total', 'observaciones', 'items'
        ]
        read_only_fields = ['id', 'numero', 'subtotal', 'impuesto_valor', 'total']
    
    @transaction.atomic
    def create(self, validated_data):
        """Crear nota de venta con sus items en una transacción atómica"""
        items_data = validated_data.pop('items')
        
        if not items_data:
            raise serializers.ValidationError({
                'items': 'La nota debe tener al menos un item'
            })
        
        nota = NotaVenta.objects.create(**validated_data)
        
        for item_data in items_data:
            NotaItem.objects.create(nota=nota, **item_data)
        
        nota.calcular_totales()
        nota.save(update_fields=['subtotal', 'impuesto_valor', 'total'])
        
        return nota
    
    @transaction.atomic
    def update(self, instance, validated_data):
        """Actualizar nota de venta y sus items"""
        items_data = validated_data.pop('items', None)
        
        # Actualizar campos de la nota
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Si se proporcionan items, reemplazar todos
        if items_data is not None:
            instance.items.all().delete()
            
            if not items_data:
                raise serializers.ValidationError({
                    'items': 'La nota debe tener al menos un item'
                })
            
            for item_data in items_data:
                NotaItem.objects.create(nota=instance, **item_data)
            
            instance.calcular_totales()
            instance.save(update_fields=['subtotal', 'impuesto_valor', 'total'])
        
        return instance
    
    def validate_cliente(self, value):
        """Validar que el cliente exista y esté activo"""
        if not value:
            raise serializers.ValidationError("Debe seleccionar un cliente")
        return value
    
    def validate_items(self, value):
        """Validar que haya al menos un item"""
        if not value:
            raise serializers.ValidationError("La nota debe tener al menos un item")
        return value


class NotaVentaCreateSerializer(serializers.ModelSerializer):
    """Serializer optimizado para crear notas de venta"""
    
    items = NotaItemSerializer(many=True, write_only=True)
    
    class Meta:
        model = NotaVenta
        fields = [
            'id', 'numero', 'fecha', 'cliente', 'vendedor', 'canal', 'forma_pago', 
            'impuesto_porcentaje', 'observaciones', 'subtotal', 'impuesto_valor',
            'total', 'estado', 'items'
        ]
        read_only_fields = ['id', 'numero', 'fecha', 'subtotal', 'impuesto_valor', 'total', 'estado']
    
    @transaction.atomic
    def create(self, validated_data):
        """Crear nota de venta con sus items"""
        items_data = validated_data.pop('items')
        
        if not items_data:
            raise serializers.ValidationError({
                'items': 'La nota debe tener al menos un item'
            })
        
        nota = NotaVenta.objects.create(**validated_data)
        
        for item_data in items_data:
            NotaItem.objects.create(nota=nota, **item_data)
        
        nota.calcular_totales()
        nota.save(update_fields=['subtotal', 'impuesto_valor', 'total'])
        
        return nota
