from django.db import models
from django.utils import timezone


class Cliente(models.Model):
    nombres = models.CharField(max_length=200)
    apellidos = models.CharField(max_length=200, blank=True)
    documento = models.CharField(max_length=50, blank=True, verbose_name="N° cédula o identificación", db_index=True)
    email = models.EmailField(blank=True, db_index=True)
    telefono = models.CharField(max_length=50, blank=True)
    direccion = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['apellidos', 'nombres']
        indexes = [
            models.Index(fields=['documento']),
            models.Index(fields=['nombres', 'apellidos']),
        ]

    def __str__(self):
        return f"{self.nombres} {self.apellidos}".strip()

    def save(self, *args, **kwargs):
        # Convertir nombres y apellidos a mayúsculas antes de guardar
        if self.nombres:
            self.nombres = self.nombres.upper()
        if self.apellidos:
            self.apellidos = self.apellidos.upper()
        super().save(*args, **kwargs)


class Producto(models.Model):
    TIPO_CHOICES = [
        ("producto", "Producto"),
        ("servicio", "Servicio"),
        ("reparacion", "Reparación"),
    ]
    CATEGORIA_CHOICES = [
        ("laptop", "Laptop"),
        ("camaras", "Cámaras"),
        ("forros", "Forros"),
        ("baterias", "Baterías"),
        ("monitores", "Monitores"),
        ("teclados", "Teclados"),
        ("mouse", "Mouse"),
    ]
    ALMACENAMIENTO_CHOICES = [
        ("1000GB", "1000GB"),
        ("512GB", "512GB"),
        ("256GB", "256GB"),
        ("128GB", "128GB"),
    ]
    RAM_CHOICES = [
        ("32GB", "32GB"),
        ("16GB", "16GB"),
        ("12GB", "12GB"),
        ("8GB", "8GB"),
    ]
    codigo = models.CharField(max_length=50, blank=True)
    nombre = models.CharField(max_length=200)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default="producto")
    categoria = models.CharField(max_length=50, choices=CATEGORIA_CHOICES, blank=True, verbose_name="Categoría")
    almacenamiento = models.CharField(max_length=10, choices=ALMACENAMIENTO_CHOICES, blank=True, verbose_name="Almacenamiento")
    ram = models.CharField(max_length=10, choices=RAM_CHOICES, blank=True, verbose_name="RAM")
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    sku = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['categoria', 'nombre']
        indexes = [
            models.Index(fields=['categoria']),
            models.Index(fields=['nombre']),
            models.Index(fields=['tipo']),
            models.Index(fields=['sku']),
        ]

    def __str__(self):
        return f"{self.nombre}"

    def generar_codigo(self):
        from django.db import connection
        prefijos = {
            'laptop': 'lap',
            'camaras': 'cam',
            'forros': 'for',
            'baterias': 'bat',
            'monitores': 'mon',
            'teclados': 'tec',
            'mouse': 'mou',
        }
        prefijo = prefijos.get(self.categoria, 'prd').upper()

        # Usar SQL directo para mejor performance
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COALESCE(MAX(CAST(SUBSTR(codigo, %s) AS INTEGER)), 0) + 1
                FROM ventas_producto
                WHERE categoria = %s AND codigo LIKE %s
            """, [len(prefijo)+1, self.categoria, f"{prefijo}%"])
            result = cursor.fetchone()
            next_num = result[0] if result else 1

        return f"{prefijo}{next_num:03d}"

    def save(self, *args, **kwargs):
        if not self.codigo:
            self.codigo = self.generar_codigo()
        super().save(*args, **kwargs)


class NotaVenta(models.Model):
    ESTADO_CHOICES = [
        ("emitida", "Emitida"),
        ("anulada", "Anulada"),
    ]

    FORMA_PAGO_CHOICES = [
        ("efectivo", "Efectivo"),
        ("tarjeta_credito", "Tarjeta de Crédito"),
        ("transferencia", "Transferencia"),
    ]

    VENDEDOR_CHOICES = [
        ("adonis_ruiz", "Adonis Ruiz"),
        ("stalin_ruiz", "Stalin Ruiz"),
        ("jairo_ruiz", "Jairo Ruiz"),
    ]

    numero = models.CharField(max_length=50, unique=True, blank=True, db_index=True)
    serie = models.CharField(max_length=10, default='001')
    sucursal = models.CharField(max_length=10, default='001')
    fecha = models.DateTimeField(default=timezone.now)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name='notas')
    vendedor = models.CharField(max_length=100, choices=VENDEDOR_CHOICES, blank=True)
    canal = models.CharField(max_length=100, blank=True)
    forma_pago = models.CharField(max_length=50, choices=FORMA_PAGO_CHOICES, blank=True, verbose_name="Forma de pago")
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="emitida", db_index=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    impuesto_nombre = models.CharField(max_length=20, blank=True, default="IVA")
    impuesto_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    impuesto_valor = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        indexes = [
            models.Index(fields=['cliente']),
            models.Index(fields=['fecha']),
            models.Index(fields=['numero']),
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return f"{self.numero}"

    def calcular_totales(self):
        lineas = self.items.all()
        subtotal = sum([li.total_linea for li in lineas]) if lineas else 0
        impuesto_valor = round(float(subtotal) * float(self.impuesto_porcentaje) / 100.0, 2)
        total = float(subtotal) + float(impuesto_valor)
        self.subtotal = subtotal
        self.impuesto_valor = impuesto_valor
        self.total = total

    def generar_numero(self):
        if self.numero:
            return self.numero
        ultimo = (
            NotaVenta.objects.filter(serie=self.serie, sucursal=self.sucursal)
            .order_by("-id")
            .first()
        )
        correlativo = 1
        if ultimo:
            try:
                correlativo = int(ultimo.numero.split("-")[-1]) + 1
            except Exception:
                correlativo = ultimo.id + 1
        self.numero = f"{self.serie}-{self.sucursal}-{correlativo:09d}"
        return self.numero

    def save(self, *args, **kwargs):
        self.generar_numero()
        super().save(*args, **kwargs)
        # calcular totales después de tener id (para FK en items)
        self.calcular_totales()
        super().save(update_fields=["subtotal", "impuesto_valor", "total"])


class NotaItem(models.Model):
    nota = models.ForeignKey(NotaVenta, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True, blank=True, related_name="nota_items")
    codigo = models.CharField(max_length=50, blank=True)
    descripcion = models.CharField(max_length=255)
    categoria = models.CharField(max_length=50, blank=True)
    almacenamiento = models.CharField(max_length=10, blank=True)
    ram = models.CharField(max_length=10, blank=True)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    descuento = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_linea = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.descripcion}"

    def save(self, *args, **kwargs):
        total = (float(self.cantidad) * float(self.precio_unitario)) - float(self.descuento)
        self.total_linea = round(total, 2)
        super().save(*args, **kwargs)
