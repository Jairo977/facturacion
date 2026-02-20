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
            'almacenamiento': forms.Select(attrs={'class': 'form-select'}),
            'ram': forms.Select(attrs={'class': 'form-select'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'sku': forms.TextInput(attrs={'class': 'form-control'}),
        }


class NotaVentaForm(forms.ModelForm):
    # Campos adicionales para cliente
    cliente_nombres = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres'}))
    cliente_apellidos = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}))
    cliente_documento = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Documento'}))
    cliente_email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}))
    cliente_telefono = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono'}))
    cliente_direccion = forms.CharField(max_length=200, required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Dirección'}))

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
        # Hacer el campo cliente no requerido
        self.fields['cliente'].required = False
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

    def clean(self):
        cleaned_data = super().clean()
        cliente = cleaned_data.get('cliente')
        cliente_nombres = cleaned_data.get('cliente_nombres')

        if not cliente and not cliente_nombres:
            pass
        elif not cliente and cliente_nombres:
            required_fields = ['cliente_nombres', 'cliente_apellidos', 'cliente_documento']
            for field in required_fields:
                if not cleaned_data.get(field):
                    self.add_error(field, f"Este campo es requerido.")
        
        return cleaned_data

    def save(self, commit=True):
        nota = super().save(commit=False)
        cliente = self.cleaned_data.get('cliente')
        cliente_nombres = self.cleaned_data.get('cliente_nombres')
        
        if not cliente and cliente_nombres:
            documento = self.cleaned_data.get('cliente_documento')
            cliente, created = Cliente.objects.get_or_create(
                documento=documento,
                defaults={
                    'nombres': cliente_nombres,
                    'apellidos': self.cleaned_data.get('cliente_apellidos'),
                    'email': self.cleaned_data.get('cliente_email'),
                    'telefono': self.cleaned_data.get('cliente_telefono'),
                    'direccion': self.cleaned_data.get('cliente_direccion'),
                }
            )
            if not created:
                cliente.nombres = cliente_nombres
                cliente.apellidos = self.cleaned_data.get('cliente_apellidos')
                cliente.email = self.cleaned_data.get('cliente_email')
                cliente.telefono = self.cleaned_data.get('cliente_telefono')
                cliente.direccion = self.cleaned_data.get('cliente_direccion')
                cliente.save()
            
            nota.cliente = cliente
        
        if commit:
            nota.save()
        return nota



class NotaItemForm(forms.ModelForm):
    class Meta:
        model = NotaItem
        fields = ('codigo', 'descripcion', 'categoria', 'almacenamiento', 'ram', 'cantidad', 'precio_unitario', 'descuento')
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control producto-codigo'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control producto-descripcion', 'rows': 2}),
            'categoria': forms.TextInput(attrs={'class': 'form-control producto-categoria', 'readonly': True}),
            'almacenamiento': forms.TextInput(attrs={'class': 'form-control producto-almacenamiento', 'readonly': True}),
            'ram': forms.TextInput(attrs={'class': 'form-control producto-ram', 'readonly': True}),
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
    extra=1,  # Mostrar solo 1 formulario vacío (menos confuso)
    can_delete=True,
    min_num=0,  # Permitir 0 items inicialmente
    validate_min=False
)
