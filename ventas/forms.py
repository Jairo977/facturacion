# Forms legacy - La mayoría de la aplicación usa API REST en lugar de forms tradicionales
# Se mantienen para compatibilidad con la interfaz web legada
from django import forms
from django.forms import modelformset_factory
from .models import Cliente, NotaVenta, NotaItem, Producto


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ("nombres", "apellidos", "documento", "email", "telefono", "direccion")


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ('codigo', 'nombre', 'tipo', 'categoria', 'almacenamiento', 'ram', 'precio', 'sku')
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'almacenamiento': forms.TextInput(attrs={'class': 'form-control'}),
            'ram': forms.TextInput(attrs={'class': 'form-control'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'sku': forms.TextInput(attrs={'class': 'form-control'}),
        }


class NotaVentaForm(forms.ModelForm):
    class Meta:
        model = NotaVenta
        fields = ('cliente', 'vendedor', 'canal', 'forma_pago', 'observaciones', 'impuesto_porcentaje')
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-select'}),
            'vendedor': forms.Select(attrs={'class': 'form-select'}),
            'forma_pago': forms.Select(attrs={'class': 'form-select'}),
            'canal': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'impuesto_porcentaje': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'value': '0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Establecer valor por defecto para impuesto_porcentaje
        if not self.instance.pk:
            self.fields['impuesto_porcentaje'].initial = 0

        # Personalizar las opciones del campo cliente para incluir data attributes
        cliente_field = self.fields['cliente']
        choices = [('', '---------')]
        for cliente in cliente_field.queryset:
            choices.append((cliente.id, str(cliente)))

        cliente_field.choices = choices
        cliente_field.widget.attrs.update({'class': 'form-select'})


class NotaItemForm(forms.ModelForm):
    class Meta:
        model = NotaItem
        fields = ('codigo', 'descripcion', 'cantidad', 'precio_unitario', 'descuento')
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control producto-codigo'}),
            'descripcion': forms.TextInput(attrs={'class': 'form-control producto-descripcion', 'style': 'min-width: 300px;'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'value': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control producto-precio', 'step': '0.01'}),
            'descuento': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'value': '0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Establecer valores por defecto
        if not self.instance.pk:
            self.fields['cantidad'].initial = 1
            self.fields['descuento'].initial = 0


# Formset para los items de la nota
NotaItemFormSet = modelformset_factory(
    NotaItem,
    form=NotaItemForm,
    extra=3,  # Número de formularios vacíos adicionales
    can_delete=True,
    min_num=0,  # Permitir 0 items inicialmente
    validate_min=False
)
