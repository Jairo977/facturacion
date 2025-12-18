from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.cache import cache_page
from .models import NotaVenta, Cliente, Producto, NotaItem
from .forms import ClienteForm, NotaVentaForm, NotaItemFormSet, ProductoForm


# Funciones auxiliares para PDFs y emails
def generar_pdf_nota(nota):
    """Genera PDF de la nota de venta usando xhtml2pdf"""
    try:
        from xhtml2pdf import pisa
        from django.template.loader import render_to_string
        from django.conf import settings
        import os
        import base64
        from PIL import Image
        import io
        import qrcode
        
        context = {
            'nota': nota,
            'empresa': settings.COMPANY,
        }

        # Cargar logo si existe
        logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo12.png')
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'RGBA':
                        background.paste(img, mask=img.split()[-1])
                    img = background
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                buffer.seek(0)
                context['logo_base64'] = base64.b64encode(buffer.getvalue()).decode('utf-8')
            except Exception:
                context['logo_base64'] = None
        else:
            context['logo_base64'] = None

        # Generar QR
        qr_data = f"""Nota de Venta: {nota.numero}
Cliente: {nota.cliente.nombres} {nota.cliente.apellidos}
Total: ${nota.total}
Fecha: {nota.fecha.strftime('%d/%m/%Y')}
Empresa: {settings.COMPANY['NAME']}"""
        
        qr = qrcode.QRCode(version=1, box_size=4, border=2)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img_qr = qr.make_image(fill_color="black", back_color="white")
        buffer_qr = io.BytesIO()
        img_qr.save(buffer_qr, format='PNG')
        buffer_qr.seek(0)
        context['qr_base64'] = base64.b64encode(buffer_qr.getvalue()).decode('utf-8')

        html_string = render_to_string('ventas/nota_pdf.html', context)
        buffer = io.BytesIO()
        pisa.CreatePDF(html_string, dest=buffer)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
        
    except Exception as e:
        # Fallback simple si hay error
        return f"Error generando PDF: {str(e)}".encode('utf-8')


def enviar_pdf_email(nota, pdf_bytes):
    """Envía el PDF de la nota por email al cliente"""
    if not nota.cliente.email:
        return False

    try:
        from django.core.mail import EmailMessage
        from django.conf import settings
        
        subject = f'Nota de Venta {nota.numero} - {settings.COMPANY["NAME"]}'
        body = f"""
Estimado {nota.cliente.nombres},

Adjunto encontrará la nota de venta {nota.numero} correspondiente a su compra.

Total: ${nota.total}
Fecha: {nota.fecha.strftime('%d/%m/%Y %H:%M')}

Gracias por su preferencia.

Atentamente,
{settings.COMPANY["NAME"]}
{settings.COMPANY["PHONE"]}
        """.strip()

        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[nota.cliente.email],
        )
        email.charset = 'utf-8'
        email.attach(f'nota_{nota.numero}.pdf', pdf_bytes, 'application/pdf')
        email.send()
        return True
    except Exception as e:
        return False


def home(request):
    # Obtener estadísticas para el dashboard
    from django.db.models import Count, Sum
    from .models import NotaVenta, Cliente, Producto

    context = {
        'notas_count': NotaVenta.objects.count(),
        'clientes_count': Cliente.objects.count(),
        'productos_count': Producto.objects.count(),
        'total_ventas': NotaVenta.objects.filter(estado='emitida').aggregate(total=Sum('total'))['total'] or 0,
        'empresa': settings.COMPANY,
    }

    from django.shortcuts import render
    return render(request, 'ventas/dashboard.html', context)


def cliente_list(request):
    query = request.GET.get('q', '')
    clientes = Cliente.objects.all()
    if query:
        clientes = clientes.filter(
            Q(nombres__icontains=query) |
            Q(apellidos__icontains=query) |
            Q(documento__icontains=query) |
            Q(email__icontains=query)
        )
    paginator = Paginator(clientes, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'ventas/cliente_list.html', {'page_obj': page_obj, 'query': query, 'empresa': settings.COMPANY})


def cliente_delete(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        cliente.delete()
        messages.success(request, 'Cliente eliminado')
        return redirect('cliente_list')
    return render(request, 'ventas/cliente_confirm_delete.html', {'cliente': cliente, 'empresa': settings.COMPANY})


def cliente_nuevo(request, pk=None):
    instance = None
    if pk:
        instance = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f'Cliente {"actualizado" if instance else "creado"}')
            return redirect('cliente_list')
    else:
        form = ClienteForm(instance=instance)
    return render(request, 'ventas/cliente_form.html', {'form': form, 'empresa': settings.COMPANY, 'cliente': instance})


def nota_list(request):
    query = request.GET.get('q', '')
    notas = NotaVenta.objects.select_related('cliente').all()
    if query:
        notas = notas.filter(
            Q(numero__icontains=query) |
            Q(cliente__nombres__icontains=query) |
            Q(cliente__apellidos__icontains=query) |
            Q(cliente__documento__icontains=query)
        )
    paginator = Paginator(notas, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    # Pasar lista de vendedores desde las choices del modelo
    vendedores = NotaVenta.VENDEDOR_CHOICES
    return render(request, 'ventas/nota_list.html', {'page_obj': page_obj, 'query': query, 'empresa': settings.COMPANY, 'vendedores': vendedores})


def nota_create(request, pk=None):
    """Crear nueva nota de venta con items"""
    instance = None
    if pk:
        instance = get_object_or_404(NotaVenta, pk=pk)

    if request.method == 'POST':
        form = NotaVentaForm(request.POST, instance=instance)
        formset = NotaItemFormSet(request.POST, queryset=NotaItem.objects.none() if not instance else instance.items.all())

        # Validar el formset primero
        formset_valid = formset.is_valid()

        # Validar que al menos un item tenga datos válidos
        valid_items = []
        for item_form in formset.forms:
            # Solo procesar formularios que no estén marcados para eliminación
            if not item_form.cleaned_data.get('DELETE', False):
                # Verificar que tenga descripción y precio_unitario
                descripcion = item_form.cleaned_data.get('descripcion', '').strip()
                precio_unitario = item_form.cleaned_data.get('precio_unitario')

                if descripcion and precio_unitario and precio_unitario > 0:
                    valid_items.append(item_form)

        if form.is_valid() and formset_valid and len(valid_items) > 0:
            # Verificar si necesitamos crear un nuevo cliente
            cliente = form.cleaned_data.get('cliente')
            if not cliente and form.cleaned_data.get('cliente_nombres'):
                # Crear nuevo cliente
                cliente = Cliente.objects.create(
                    nombres=form.cleaned_data['cliente_nombres'],
                    apellidos=form.cleaned_data['cliente_apellidos'],
                    documento=form.cleaned_data['cliente_documento'],
                    email=form.cleaned_data.get('cliente_email', ''),
                    telefono=form.cleaned_data.get('cliente_telefono', ''),
                    direccion=form.cleaned_data.get('cliente_direccion', '')
                )
                # Asignar el cliente creado
                form.instance.cliente = cliente

            # Guardar la nota
            nota = form.save()

            # Procesar los items válidos
            items = []
            for item_form in valid_items:
                item = item_form.save(commit=False)
                item.nota = nota
                item.save()
                items.append(item)

            # Recalcular totales después de guardar todos los items
            nota.calcular_totales()
            nota.save(update_fields=['subtotal', 'impuesto_valor', 'total'])

            messages.success(request, f'Nota {"actualizada" if instance else "creada"} exitosamente')
            return redirect('nota_detail', pk=nota.pk)
        elif len(valid_items) == 0:
            messages.warning(request, '⚠️ Debe agregar al menos un artículo a la nota de venta. Complete los campos de Descripción y Precio Unitario.')
        else:
            # Mostrar errores del formset si existen
            if not formset_valid:
                messages.error(request, 'Hay errores en los artículos. Verifique los datos ingresados.')
    else:
        form = NotaVentaForm(instance=instance)
        if instance:
            formset = NotaItemFormSet(queryset=instance.items.all())
        else:
            formset = NotaItemFormSet(queryset=NotaItem.objects.none())

    return render(request, 'ventas/nota_form.html', {
        'form': form,
        'formset': formset,
        'nota': instance,
        'empresa': settings.COMPANY
    })


def nota_detail(request, pk):
    nota = get_object_or_404(NotaVenta.objects.select_related('cliente').prefetch_related('items'), pk=pk)
    return render(request, 'ventas/nota_detalle.html', {'nota': nota, 'empresa': settings.COMPANY})


def nota_pdf(request, pk):
    nota = get_object_or_404(NotaVenta.objects.select_related('cliente').prefetch_related('items'), pk=pk)
    pdf_bytes = generar_pdf_nota(nota)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="NotaVenta_{nota.numero}.pdf"'
    return response


def nota_enviar_email(request, pk):
    nota = get_object_or_404(NotaVenta, pk=pk)
    if not nota.cliente.email:
        messages.error(request, 'El cliente no tiene email configurado')
        return redirect('nota_detail', pk=pk)
    
    pdf_bytes = generar_pdf_nota(nota)
    enviar_pdf_email(nota, pdf_bytes)
    messages.success(request, 'Correo enviado')
    return redirect('nota_detail', pk=pk)


def nota_delete(request, pk):
    nota = get_object_or_404(NotaVenta, pk=pk)
    if request.method == 'POST':
        nota.delete()
        messages.success(request, 'Nota eliminada')
        return redirect('nota_list')
    return render(request, 'ventas/nota_confirm_delete.html', {'nota': nota, 'empresa': settings.COMPANY})


def producto_list(request):
    query = request.GET.get('q', '')
    productos = Producto.objects.all()
    if query:
        productos = productos.filter(
            Q(nombre__icontains=query) |
            Q(codigo__icontains=query) |
            Q(sku__icontains=query)
        )
    paginator = Paginator(productos, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'ventas/producto_list.html', {'page_obj': page_obj, 'query': query, 'empresa': settings.COMPANY})


def producto_create(request, pk=None):
    instance = None
    if pk:
        instance = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        form = ProductoForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f'Producto {"actualizado" if instance else "creado"}')
            return redirect('producto_list')
    else:
        form = ProductoForm(instance=instance)
    return render(request, 'ventas/producto_form.html', {'form': form, 'empresa': settings.COMPANY, 'producto': instance})


def producto_delete(request, pk=None):
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        producto.delete()
        messages.success(request, 'Producto eliminado')
        return redirect('producto_list')
    return render(request, 'ventas/producto_confirm_delete.html', {'producto': producto, 'empresa': settings.COMPANY})


def buscar_cliente(request):
    documento = request.GET.get('documento', '')
    if documento:
        try:
            cliente = Cliente.objects.get(documento=documento)
            data = {
                'encontrado': True,
                'nombres': cliente.nombres,
                'apellidos': cliente.apellidos,
                'email': cliente.email,
                'telefono': cliente.telefono,
                'direccion': cliente.direccion,
                'id': cliente.id
            }
        except Cliente.DoesNotExist:
            data = {'encontrado': False}
    else:
        data = {'encontrado': False}
    return JsonResponse(data)


def buscar_productos(request):
    query = request.GET.get('q', '').strip()
    if len(query) >= 2:  # Buscar solo si hay al menos 2 caracteres
        productos = Producto.objects.filter(
            Q(codigo__icontains=query) |
            Q(nombre__icontains=query) |
            Q(sku__icontains=query)
        )  # Optimizado con índices en campos de búsqueda
        data = [{
            'id': p.id,
            'codigo': p.codigo,
            'nombre': p.nombre,
            'precio': str(p.precio),
            'sku': p.sku,
            'categoria': p.categoria,
            'almacenamiento': p.almacenamiento,
            'ram': p.ram
        } for p in productos]
    else:
        data = []
    return JsonResponse({'productos': data})
