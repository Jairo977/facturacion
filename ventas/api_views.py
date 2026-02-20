from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from io import BytesIO
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from django.conf import settings
import logging

# Try to import xhtml2pdf, fallback if not installed
try:
    from xhtml2pdf import pisa
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

from .models import Cliente, Producto, NotaVenta, NotaItem
from .serializers import (
    ClienteSerializer, ProductoSerializer, ProductoSearchSerializer,
    NotaVentaListSerializer, NotaVentaDetailSerializer,
    NotaVentaCreateSerializer, NotaItemSerializer
)


def util_generar_pdf_nota(nota):
    """Genera PDF de la nota de venta usando xhtml2pdf"""
    if not PDF_AVAILABLE:
        raise ImportError("xhtml2pdf no está instalado. Instala con: pip install xhtml2pdf")

    context = {
        'nota': nota,
        'empresa': settings.COMPANY,
    }

    # Cargar imágenes como base64 para el PDF
    import os
    import base64

    # Función helper para cargar imagen como base64
    def load_image_base64(image_path, is_background=False):
        if os.path.exists(image_path):
            from PIL import Image
            import io
            
            img = Image.open(image_path)
            
            if is_background:
                # Para fondo (watermark), mantener transparencia si existe
                if img.mode == 'RGBA':
                    # Mantener como PNG con transparencia
                    buffer = io.BytesIO()
                    img.save(buffer, format='PNG')
                    buffer.seek(0)
                    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
                    return image_base64
                else:
                    # Si no tiene transparencia, convertir a RGB
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    buffer = io.BytesIO()
                    img.save(buffer, format='PNG')
                    buffer.seek(0)
                    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
                    return image_base64
            else:
                # Para logo, convertir a RGB con fondo blanco
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'RGBA':
                        background.paste(img, mask=img.split()[-1])
                    else:
                        background.paste(img)
                    img = background
                
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                buffer = io.BytesIO()
                img.save(buffer, format='PNG')
                buffer.seek(0)
                image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
                return image_base64
        return None

    # Cargar logo
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo12.png')
    logo_base64 = load_image_base64(logo_path, is_background=False)
    if logo_base64:
        context['logo_base64'] = logo_base64

    # Cargar fondo
    fondo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'fondo1.png')
    fondo_base64 = load_image_base64(fondo_path, is_background=True)
    if fondo_base64:
        context['fondo_base64'] = fondo_base64

    # Generar código QR con información de la nota
    try:
        import qrcode
        
        qr_data = f"""Nota de Venta: {nota.numero}
Cliente: {nota.cliente.nombres} {nota.cliente.apellidos}
Total: ${nota.total}
Fecha: {nota.fecha.strftime('%d/%m/%Y')}
Empresa: {settings.COMPANY['NAME']}"""
        
        qr = qrcode.QRCode(version=1, box_size=4, border=2)
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        img_qr = qr.make_image(fill_color="black", back_color="white")
        
        buffer_qr = BytesIO()
        img_qr.save(buffer_qr, format='PNG')
        buffer_qr.seek(0)
        qr_base64 = base64.b64encode(buffer_qr.getvalue()).decode('utf-8')
        context['qr_base64'] = qr_base64
    except Exception as e:
        print(f"Error generando QR: {e}")
        context['qr_base64'] = None

    html_string = render_to_string('ventas/nota_pdf.html', context)

    buffer = BytesIO()
    pisa.CreatePDF(html_string, dest=buffer)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes


def util_enviar_pdf_email(nota, pdf_bytes):

    """Envía el PDF de la nota por email al cliente"""
    if not nota.cliente.email:
        logging.warning(f"No se puede enviar email: cliente {nota.cliente} no tiene email")
        return False

    try:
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
        logging.info(f"Email enviado a {nota.cliente.email} para nota {nota.numero}")
        return True
    except Exception as e:
        logging.error(f"Error enviando email para nota {nota.numero}: {e}")
        return False


class ClienteViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar clientes con operaciones CRUD optimizadas.
    
    Endpoints:
    - GET /api/v1/clientes/ - Listar todos los clientes
    - POST /api/v1/clientes/ - Crear nuevo cliente
    - GET /api/v1/clientes/{id}/ - Detalle de cliente
    - PUT /api/v1/clientes/{id}/ - Actualizar cliente
    - DELETE /api/v1/clientes/{id}/ - Eliminar cliente
    - GET /api/v1/clientes/buscar_por_documento/ - Buscar por documento
    - GET /api/v1/clientes/{id}/notas/ - Notas del cliente
    - GET /api/v1/clientes/{id}/estadisticas/ - Estadísticas del cliente
    """
    queryset = Cliente.objects.all().order_by('-id')
    serializer_class = ClienteSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['documento', 'email']
    search_fields = ['nombres', 'apellidos', 'documento', 'email', 'telefono']
    ordering_fields = ['nombres', 'apellidos', 'id']
    ordering = ['nombres']
    
    @action(detail=False, methods=['get'])
    def buscar_por_documento(self, request):
        """
        Buscar cliente por documento
        
        GET /api/v1/clientes/buscar_por_documento/?documento=12345678
        """
        documento = request.query_params.get('documento', '')
        
        if not documento:
            return Response(
                {'error': 'El parámetro documento es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            cliente = Cliente.objects.get(documento=documento)
            serializer = self.get_serializer(cliente)
            return Response({
                'encontrado': True,
                'cliente': serializer.data
            })
        except Cliente.DoesNotExist:
            return Response({
                'encontrado': False,
                'mensaje': 'Cliente no encontrado'
            })
    
    @action(detail=True, methods=['get'])
    def notas(self, request, pk=None):
        """
        Obtener todas las notas de venta de un cliente
        
        GET /api/v1/clientes/{id}/notas/
        """
        cliente = self.get_object()
        notas = cliente.notas.all().order_by('-fecha')
        
        page = self.paginate_queryset(notas)
        if page is not None:
            serializer = NotaVentaListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = NotaVentaListSerializer(notas, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def estadisticas(self, request, pk=None):
        """
        Obtener estadísticas de compras del cliente
        
        GET /api/v1/clientes/{id}/estadisticas/
        """
        cliente = self.get_object()
        notas = cliente.notas.filter(estado='emitida')
        
        stats = notas.aggregate(
            total=Sum('total'),
            cantidad=Count('id'),
            promedio=Avg('total')
        )
        
        return Response({
            'cliente': {
                'id': cliente.id,
                'nombre_completo': str(cliente),
                'documento': cliente.documento,
                'email': cliente.email
            },
            'estadisticas': {
                'total_compras': float(stats['total'] or 0),
                'cantidad_notas': stats['cantidad'] or 0,
                'promedio_compra': float(stats['promedio'] or 0),
                'ticket_promedio': float(stats['promedio'] or 0)
            }
        })


class ProductoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar productos con búsqueda optimizada.
    
    Endpoints:
    - GET /api/v1/productos/ - Listar productos
    - POST /api/v1/productos/ - Crear producto
    - GET /api/v1/productos/{id}/ - Detalle producto
    - PUT /api/v1/productos/{id}/ - Actualizar producto
    - DELETE /api/v1/productos/{id}/ - Eliminar producto
    - GET /api/v1/productos/buscar/ - Búsqueda avanzada
    - GET /api/v1/productos/por_categoria/ - Productos por categoría
    - GET /api/v1/productos/{id}/ventas/ - Historial de ventas
    """
    queryset = Producto.objects.all().order_by('-id')
    serializer_class = ProductoSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tipo', 'categoria', 'almacenamiento', 'ram']
    search_fields = ['codigo', 'nombre', 'sku']
    ordering_fields = ['nombre', 'precio', 'codigo', 'id']
    ordering = ['nombre']
    
    @action(detail=False, methods=['get'])
    def buscar(self, request):
        """
        Búsqueda avanzada de productos
        
        GET /api/v1/productos/buscar/?q=laptop&limit=20
        """
        query = request.query_params.get('q', '').strip()
        limit = int(request.query_params.get('limit', 10))
        
        if len(query) < 2:
            return Response({
                'productos': [],
                'mensaje': 'La búsqueda requiere al menos 2 caracteres',
                'total': 0
            })
        
        # Búsqueda optimizada con indexación
        productos = Producto.objects.filter(
            Q(codigo__icontains=query) |
            Q(nombre__icontains=query) |
            Q(sku__icontains=query) |
            Q(categoria__icontains=query)
        ).order_by('-id')[:min(limit, 100)]  # Máximo 100 resultados
        # Usar el serializer ligero para la búsqueda
        serializer = ProductoSearchSerializer(productos, many=True)
        return Response({
            'productos': serializer.data,
            'total': len(serializer.data),
            'query': query
        })
    
    @action(detail=False, methods=['get'])
    def por_categoria(self, request):
        """
        Listar productos agrupados por categoría
        
        GET /api/v1/productos/por_categoria/
        """
        categorias = Producto.CATEGORIA_CHOICES
        resultado = []
        
        for codigo, nombre in categorias:
            productos = Producto.objects.filter(categoria=codigo)
            if productos.exists():
                resultado.append({
                    'categoria': codigo,
                    'categoria_display': nombre,
                    'cantidad': productos.count(),
                    'productos': self.get_serializer(productos, many=True).data
                })
        
        return Response(resultado)
    
    @action(detail=True, methods=['get'])
    def ventas(self, request, pk=None):
        """
        Obtener historial de ventas del producto
        
        GET /api/v1/productos/{id}/ventas/
        """
        producto = self.get_object()
        items = NotaItem.objects.filter(
            codigo=producto.codigo
        ).select_related('nota').order_by('-nota__fecha')[:50]
        
        serializer = NotaItemSerializer(items, many=True)
        return Response({
            'producto': self.get_serializer(producto).data,
            'ventas': serializer.data
        })


class NotaVentaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar notas de venta con queries optimizadas.
    
    Endpoints:
    - GET /api/v1/notas/ - Listar notas
    - POST /api/v1/notas/ - Crear nota con items
    - GET /api/v1/notas/{id}/ - Detalle completo
    - PUT /api/v1/notas/{id}/ - Actualizar nota
    - DELETE /api/v1/notas/{id}/ - Eliminar nota
    - GET /api/v1/notas/estadisticas/ - Estadísticas generales
    - GET /api/v1/notas/ventas_hoy/ - Ventas del día
    - GET /api/v1/notas/ventas_mes/ - Ventas del mes
    - POST /api/v1/notas/{id}/anular/ - Anular nota
    """
    queryset = NotaVenta.objects.select_related('cliente').prefetch_related('items').order_by('-fecha', '-id')
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'vendedor', 'forma_pago', 'cliente']
    search_fields = ['numero', 'cliente__nombres', 'cliente__apellidos', 'cliente__documento']
    ordering_fields = ['fecha', 'total', 'numero']
    ordering = ['-fecha']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return NotaVentaCreateSerializer
        elif self.action in ['list']:
            return NotaVentaListSerializer
        elif self.action in ['retrieve']:
            return NotaVentaDetailSerializer
        return NotaVentaDetailSerializer
    
    def create(self, request, *args, **kwargs):
        """Crear nota de venta y enviar PDF por email si el cliente tiene email"""
        response = super().create(request, *args, **kwargs)
        
        if response.status_code == status.HTTP_201_CREATED:
            nota = NotaVenta.objects.get(id=response.data['id'])
            # Enviar PDF por email si el cliente tiene email
            if nota.cliente.email:
                try:
                    pdf_bytes = util_generar_pdf_nota(nota)
                    enviado = util_enviar_pdf_email(nota, pdf_bytes)
                    if enviado:
                        response.data['email_enviado'] = True
                        response.data['mensaje_email'] = 'PDF enviado exitosamente al cliente'
                    else:
                        response.data['email_enviado'] = False
                        response.data['mensaje_email'] = 'Error al enviar el email'
                except Exception as e:
                    logging.error(f"Error enviando email automático para nota {nota.numero}: {e}")
                    response.data['email_enviado'] = False
                    response.data['mensaje_email'] = f'Error al enviar el email: {str(e)}'

            else:
                response.data['email_enviado'] = False
                response.data['mensaje_email'] = 'Cliente sin email registrado'
        
        return response
    
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Obtener estadísticas generales de ventas
        
        GET /api/v1/notas/estadisticas/
        """
        # Filtros opcionales
        fecha_desde = request.query_params.get('fecha_desde', None)
        fecha_hasta = request.query_params.get('fecha_hasta', None)
        vendedor = request.query_params.get('vendedor', None)
        
        queryset = NotaVenta.objects.filter(estado='emitida')
        
        if fecha_desde:
            queryset = queryset.filter(fecha__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha__lte=fecha_hasta)
        if vendedor:
            queryset = queryset.filter(vendedor=vendedor)
        
        stats = queryset.aggregate(
            total_ventas=Sum('total'),
            cantidad_notas=Count('id'),
            total_subtotal=Sum('subtotal'),
            total_impuestos=Sum('impuesto_valor')
        )
        
        # Ventas por vendedor
        por_vendedor = queryset.values('vendedor').annotate(
            total=Sum('total'),
            cantidad=Count('id')
        ).order_by('-total')[:10]
        
        # Ventas por forma de pago
        por_forma_pago = queryset.values('forma_pago').annotate(
            total=Sum('total'),
            cantidad=Count('id')
        ).order_by('-total')
        
        # Calcular promedio manualmente
        promedio_venta = (
            float(stats['total_ventas'] or 0) / (stats['cantidad_notas'] or 1)
        )
        
        return Response({
            'resumen': {
                'total_ventas': float(stats['total_ventas'] or 0),
                'cantidad_notas': stats['cantidad_notas'] or 0,
                'promedio_venta': promedio_venta,
                'total_subtotal': float(stats['total_subtotal'] or 0),
                'total_impuestos': float(stats['total_impuestos'] or 0)
            },
            'por_vendedor': list(por_vendedor),
            'por_forma_pago': list(por_forma_pago)
        })
    
    @action(detail=False, methods=['get'])
    def ventas_hoy(self, request):
        """
        Obtener ventas del día actual
        
        GET /api/v1/notas/ventas_hoy/
        """
        hoy = timezone.now().date()
        notas = self.queryset.filter(
            fecha__date=hoy,
            estado='emitida'
        )
        
        serializer = NotaVentaListSerializer(notas, many=True)
        
        total_dia = notas.aggregate(total=Sum('total'))['total'] or 0
        
        return Response({
            'fecha': hoy,
            'cantidad_notas': notas.count(),
            'total_ventas': total_dia,
            'notas': serializer.data
        })

    @action(detail=False, methods=['get'])
    def export(self, request):
        """Exportar ventas filtradas a archivo Excel

        Parámetros opcionales: vendedor, fecha_desde (YYYY-MM-DD), fecha_hasta (YYYY-MM-DD)
        """
        vendedor = request.query_params.get('vendedor', None)
        fecha_desde = request.query_params.get('fecha_desde', None)
        fecha_hasta = request.query_params.get('fecha_hasta', None)

        qs = NotaVenta.objects.all().select_related('cliente').order_by('fecha')
        if vendedor:
            qs = qs.filter(vendedor=vendedor)
        if fecha_desde:
            try:
                fecha_d = timezone.datetime.fromisoformat(fecha_desde)
                qs = qs.filter(fecha__gte=fecha_d)
            except Exception:
                pass
        if fecha_hasta:
            try:
                fecha_h = timezone.datetime.fromisoformat(fecha_hasta)
                # include end of day
                fecha_h = fecha_h.replace(hour=23, minute=59, second=59)
                qs = qs.filter(fecha__lte=fecha_h)
            except Exception:
                pass

        # Check requested format
        # Use 'file_type' to avoid conflicts with DRF format negotiation
        file_type_param = (
            request.query_params.get('file_type') or
            (getattr(request, '_request', None) and request._request.GET.get('file_type')) or
            request.query_params.get('format') or
            (getattr(request, '_request', None) and request._request.GET.get('format')) or
            None
        )
        _format = (file_type_param or 'xlsx').lower()
        accept_header = request.META.get('HTTP_ACCEPT', '')
        if 'text/csv' in accept_header and _format != 'csv':
            _format = 'csv'
        # fallback to parsing get_full_path for file_type=csv (handle clients not passing parsed query params)
        try:
            if 'file_type=csv' in request.get_full_path():
                _format = 'csv'
        except Exception:
            pass
        wb = Workbook()
        # Main summary sheet
        ws_summary = wb.active
        ws_summary.title = 'Resumen'
        # Summary headers
        summary_headers = ['Métrica', 'Valor']
        ws_summary.append(summary_headers)

        # All sales sheet
        ws_all = wb.create_sheet(title='Todas')
        headers = [
            'Número', 'Fecha', 'Cliente', 'Documento', 'Vendedor', 'Canal', 'Forma de Pago',
            'Estado', 'Items', 'Subtotal', 'Impuesto', 'Total', 'Observaciones'
        ]
        ws_all.append(headers)
        # Style headers in all sheets
        bold_font = Font(bold=True)
        for cell in ws_all[1]:
            cell.font = bold_font
            cell.alignment = Alignment(horizontal='center')

        # Create sheets per vendor
        vendor_sheets = {}
        for v_value, v_label in NotaVenta.VENDEDOR_CHOICES:
            title = f'Ventas - {v_label}'
            vendor_sheets[v_value] = wb.create_sheet(title=title)
            vendor_sheets[v_value].append(headers)
            for cell in vendor_sheets[v_value][1]:
                cell.font = bold_font
                cell.alignment = Alignment(horizontal='center')

        # Fill data rows
        for nota in qs:
            row = [
                nota.numero,
                nota.fecha.strftime('%Y-%m-%d %H:%M:%S'),
                str(nota.cliente),
                nota.cliente.documento,
                nota.get_vendedor_display() if hasattr(nota, 'get_vendedor_display') else nota.vendedor,
                nota.canal,
                nota.get_forma_pago_display() if hasattr(nota, 'get_forma_pago_display') else nota.forma_pago,
                nota.get_estado_display() if hasattr(nota, 'get_estado_display') else nota.estado,
                nota.items.count(),
                float(nota.subtotal),
                float(nota.impuesto_valor),
                float(nota.total),
                nota.observaciones or ''
            ]
            ws_all.append(row)
            # Append to vendor-specific sheet
            if nota.vendedor in vendor_sheets:
                vendor_sheets[nota.vendedor].append(row)

        # Summary totals
        total_stats = qs.aggregate(
            total_ventas=Sum('total'),
            cantidad_notas=Count('id'),
            total_subtotal=Sum('subtotal'),
            total_impuestos=Sum('impuesto_valor')
        )
        ws_summary.append(['Total ventas', float(total_stats['total_ventas'] or 0)])
        ws_summary.append(['Cantidad notas', total_stats['cantidad_notas'] or 0])
        ws_summary.append(['Total subtotal', float(total_stats['total_subtotal'] or 0)])
        ws_summary.append(['Total impuestos', float(total_stats['total_impuestos'] or 0)])

        # Per vendor totals in summary
        ws_summary.append(['', ''])
        ws_summary.append(['Vendedor', 'Total ventas'])
        for v_value, v_label in NotaVenta.VENDEDOR_CHOICES:
            v_qs = qs.filter(vendedor=v_value)
            v_sum = v_qs.aggregate(total=Sum('total'), count=Count('id'))
            ws_summary.append([v_label, float(v_sum['total'] or 0)])

        # Add totals on Cada sheet (Todas and vendor sheets)
        def add_totals_to_sheet(sheet):
            # Find last row
            last_row = sheet.max_row
            col_total_index = headers.index('Total') + 1
            col_subtotal_index = headers.index('Subtotal') + 1
            col_impuesto_index = headers.index('Impuesto') + 1
            total_cell = f'{get_column_letter(col_total_index)}{last_row + 1}'
            subtotal_cell = f'{get_column_letter(col_subtotal_index)}{last_row + 1}'
            impuesto_cell = f'{get_column_letter(col_impuesto_index)}{last_row + 1}'
            # Sum ranges
            sheet[total_cell] = f"=SUM({get_column_letter(col_total_index)}2:{get_column_letter(col_total_index)}{last_row})"
            sheet[subtotal_cell] = f"=SUM({get_column_letter(col_subtotal_index)}2:{get_column_letter(col_subtotal_index)}{last_row})"
            sheet[impuesto_cell] = f"=SUM({get_column_letter(col_impuesto_index)}2:{get_column_letter(col_impuesto_index)}{last_row})"
            # Bold totals row
            for c in range(1, sheet.max_column + 1):
                sheet.cell(row=last_row + 1, column=c).font = bold_font

        add_totals_to_sheet(ws_all)
        for v_sheet in vendor_sheets.values():
            add_totals_to_sheet(v_sheet)

        # Save to in-memory buffer
        # If CSV requested
        if _format == 'csv':
            import csv
            # build CSV in-memory from ws_all or filtered qs
            import io
            si = io.StringIO()
            cw = csv.writer(si)
            cw.writerow(headers)
            for nota in qs:
                row = [
                    nota.numero,
                    nota.fecha.strftime('%Y-%m-%d %H:%M:%S'),
                    str(nota.cliente),
                    nota.cliente.documento,
                    nota.get_vendedor_display() if hasattr(nota, 'get_vendedor_display') else nota.vendedor,
                    nota.canal,
                    nota.get_forma_pago_display() if hasattr(nota, 'get_forma_pago_display') else nota.forma_pago,
                    nota.get_estado_display() if hasattr(nota, 'get_estado_display') else nota.estado,
                    nota.items.count(),
                    float(nota.subtotal),
                    float(nota.impuesto_valor),
                    float(nota.total),
                    nota.observaciones or ''
                ]
                cw.writerow(row)
            csv_bytes = si.getvalue().encode('utf-8')
            filename = 'ventas.csv'
            return HttpResponse(csv_bytes, content_type='text/csv; charset=utf-8', headers={'Content-Disposition': f'attachment; filename="{filename}"'})

        bio = BytesIO()
        wb.save(bio)
        bio.seek(0)

        filename = 'ventas.xlsx'
        response = HttpResponse(bio.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    
    @action(detail=False, methods=['get'])
    def ventas_mes(self, request):
        """
        Obtener ventas del mes actual
        
        GET /api/v1/notas/ventas_mes/
        """
        hoy = timezone.now()
        primer_dia = hoy.replace(day=1)
        
        notas = self.queryset.filter(
            fecha__gte=primer_dia,
            estado='emitida'
        )
        
        total_mes = notas.aggregate(total=Sum('total'))['total'] or 0
        
        return Response({
            'mes': hoy.month,
            'año': hoy.year,
            'cantidad_notas': notas.count(),
            'total_ventas': total_mes,
            'promedio_diario': float(total_mes) / hoy.day if hoy.day > 0 else 0
        })
    
    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """
        Anular una nota de venta
        
        POST /api/v1/notas/{id}/anular/
        """
        nota = self.get_object()
        
        if nota.estado == 'anulada':
            return Response(
                {'error': 'La nota ya está anulada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        nota.estado = 'anulada'
        nota.save(update_fields=['estado'])
        
        serializer = self.get_serializer(nota)
        return Response({
            'mensaje': 'Nota anulada exitosamente',
            'nota': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def enviar_pdf_email(self, request, pk=None):
        """
        Enviar PDF de la nota por email al cliente
        
        POST /api/v1/notas/{id}/enviar_pdf_email/
        """
        nota = self.get_object()
        
        if not nota.cliente.email:
            return Response(
                {'error': 'El cliente no tiene email registrado'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            pdf_bytes = util_generar_pdf_nota(nota)
            enviado = util_enviar_pdf_email(nota, pdf_bytes)
            
            if enviado:
                return Response({
                    'mensaje': 'PDF enviado exitosamente al email del cliente',
                    'email': nota.cliente.email,
                    'nota_numero': nota.numero
                })
            else:
                return Response(
                    {'error': 'No se pudo enviar el correo electrónico. Verifique la configuración del servidor de correo.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except ImportError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except Exception as e:
            logging.error(f"Error enviando PDF por email para nota {nota.numero}: {e}")
            return Response(
                {'error': 'Error interno al procesar la solicitud'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class NotaItemViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet solo lectura para items de notas de venta.
    
    Los items se crean y modifican únicamente a través de las notas de venta.
    
    Endpoints:
    - GET /api/v1/items/ - Listar items
    - GET /api/v1/items/{id}/ - Detalle item
    - GET /api/v1/items/mas_vendidos/ - Top productos vendidos
    """
    queryset = NotaItem.objects.select_related(
        'nota',
        'nota__cliente'
    ).filter(
        nota__estado='emitida'
    ).order_by('-id')
    serializer_class = NotaItemSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['nota', 'codigo']
    search_fields = ['descripcion', 'codigo']
    ordering_fields = ['id', 'precio_unitario', 'cantidad', 'total_linea']
    ordering = ['-nota__fecha']
    
    @action(detail=False, methods=['get'])
    def mas_vendidos(self, request):
        """
        Obtener los productos más vendidos
        
        GET /api/v1/items/mas_vendidos/?limit=10
        """
        limit = request.query_params.get('limit', 10)
        
        try:
            limit = int(limit)
        except ValueError:
            limit = 10
        
        items = NotaItem.objects.values('codigo', 'descripcion').annotate(
            cantidad_vendida=Sum('cantidad'),
            total_vendido=Sum('total_linea'),
            veces_vendido=Count('id')
        ).order_by('-cantidad_vendida')[:limit]
        
        return Response({
            'productos_mas_vendidos': list(items)
        })
