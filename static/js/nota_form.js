// Almacenar referencias a elementos globales
const elementos = {};
const searchCache = new Map();
const controllers = new Map();
const DEBUG = false; // Cambiar a true para activar logs

// Debug helper
const log = (...args) => DEBUG && console.log(...args);
const logError = (...args) => console.error(...args);

// Debounce helper
function debounce(func, wait) {
  let timeout;
  return function(...args) {
    const context = this;
    clearTimeout(timeout);
    timeout = setTimeout(() => func.apply(context, args), wait);
  };
}

// Función para buscar productos
function buscarProductos(query, datalistId, type, limit=10) {
    log('🔍 Buscando productos:', { query, datalistId, type, limit });
    
    if (query.length < 2) {
        const datalist = document.getElementById(datalistId);
        if (datalist) datalist.innerHTML = '';
        return;
    }
  
    const cacheKey = `${type}:${query}:${limit}`;
    if (searchCache.has(cacheKey)) {
        log('✅ Usando cache para:', cacheKey);
        renderProductsToDatalist(searchCache.get(cacheKey), datalistId, type);
        return;
    }

    if (controllers.has(datalistId)) {
        log('🛑 Cancelando petición anterior para:', datalistId);
        controllers.get(datalistId).abort();
    }
    
    const controller = new AbortController();
    controllers.set(datalistId, controller);

    const url = `/api/v1/productos/buscar/?q=${encodeURIComponent(query)}&limit=${limit}`;
    
    fetch(url, { signal: controller.signal })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            log('✅ Productos encontrados:', data.productos ? data.productos.length : 0);
            searchCache.set(cacheKey, data.productos);
            renderProductsToDatalist(data.productos, datalistId, type);
        })
        .catch(error => {
            if (error.name !== 'AbortError') {
                logError('Error al buscar productos:', error);
            }
        });
}

function renderProductsToDatalist(productos, datalistId, type) {
    const datalist = document.getElementById(datalistId);
    if (!datalist) {
        logError('Datalist no encontrado:', datalistId);
        return;
    }
    datalist.innerHTML = '';
    
    if (!productos || productos.length === 0) return;
    
    const frag = document.createDocumentFragment();
    productos.forEach((producto) => {
        const option = document.createElement('option');
        option.value = producto.nombre;
        option.textContent = `${producto.nombre} - ${producto.precio}`;
        option.dataset.producto = JSON.stringify(producto);
        frag.appendChild(option);
    });
    datalist.appendChild(frag);
}

// Función para autocompletar campos cuando se selecciona un producto
function autocompletarProducto(input, productoData, type) {
    const row = input.closest('tr');
    if (!row) return;
    
    const codigoInput = row.querySelector('.producto-codigo');
    const descripcionInput = row.querySelector('.producto-descripcion');
    const precioInput = row.querySelector('.producto-precio');

    if (codigoInput && descripcionInput && precioInput) {
        codigoInput.value = productoData.codigo;
        let descripcion = productoData.nombre;
        if (productoData.categoria === 'laptop') {
            let specs = [];
            if (productoData.almacenamiento) specs.push('Almacenamiento: ' + productoData.almacenamiento);
            if (productoData.ram) specs.push('RAM: ' + productoData.ram);
            if (specs.length) descripcion += ' ' + specs.join(', ');
        }
        descripcionInput.value = descripcion;
        precioInput.value = productoData.precio;
    }
}

// Configurar autocomplete para un input de producto
function configurarProductoInput(input) {
    // Evitar duplicar listeners
    if (input.dataset.configured === 'true') return;
    input.dataset.configured = 'true';
    
    const tipoInput = input.classList.contains('producto-codigo') ? 'codigo' : 'descripcion';
    const index = Array.from(document.querySelectorAll(`.producto-${tipoInput}`)).indexOf(input);
    const datalistId = `productos-${tipoInput}-${index + 1}`;
    
    // Crear o reutilizar datalist
    let datalist = document.getElementById(datalistId);
    if (!datalist) {
        datalist = document.createElement('datalist');
        datalist.id = datalistId;
        input.parentNode.appendChild(datalist);
    }
    input.setAttribute('list', datalistId);

    // Event listener para búsqueda con debounce
    const debouncedBuscar = debounce(function() {
        buscarProductos(this.value, datalistId, tipoInput, 10);
    }, 250);
    
    input.addEventListener('input', debouncedBuscar);

    // Event listener para autocompletar
    const autocompletar = function() {
        const datalist = document.getElementById(datalistId);
        if (!datalist) return;
        
        const selectedOption = Array.from(datalist.options).find(option => option.value === this.value);
        if (selectedOption && selectedOption.dataset.producto) {
            const productoData = JSON.parse(selectedOption.dataset.producto);
            autocompletarProducto(this, productoData, tipoInput);
        }
    };

    input.addEventListener('change', autocompletar);
    input.addEventListener('blur', autocompletar);
}

// Configurar autocomplete para productos
function configurarProductos() {
    document.querySelectorAll('.producto-codigo, .producto-descripcion').forEach(input => {
        configurarProductoInput(input);
    });
}

// Función para mostrar/ocultar botones de cliente
function mostrarBotonesCliente(mostrar) {
    if (elementos.clienteActions) {
        elementos.clienteActions.style.display = mostrar ? 'block' : 'none';
    }
}

// Función para mostrar mensaje
function mostrarMensajeCliente(tipo, mensaje, icono = '') {
    if (!elementos.clienteMensaje) return;
    elementos.clienteMensaje.className = `alert alert-${tipo} d-block`;
    elementos.clienteMensaje.innerHTML = `${icono} ${mensaje}`;
    if (tipo === 'success') {
        setTimeout(() => {
            elementos.clienteMensaje.classList.add('d-none');
        }, 5000);
    }
}

// Función para ocultar mensaje
function ocultarMensajeCliente() {
    if (elementos.clienteMensaje) {
        elementos.clienteMensaje.classList.add('d-none');
    }
}

// Función para limpiar campos del cliente
function limpiarCamposCliente() {
    const campos = ['cliente_nombres', 'cliente_apellidos', 'cliente_documento', 'cliente_email', 'cliente_telefono'];
    campos.forEach(name => {
        const el = document.querySelector(`input[name="${name}"]`);
        if (el) el.value = '';
    });
    const dir = document.querySelector('textarea[name="cliente_direccion"]');
    if (dir) dir.value = '';
    const idCliente = document.getElementById('id_cliente');
    if (idCliente) idCliente.value = '';
}

// Función para buscar cliente por documento
function buscarClientePorDocumento(documento) {
    log('🔍 Iniciando búsqueda de cliente:', documento);
    
    if (!documento.trim()) {
        mostrarMensajeCliente('warning', 'Por favor, ingrese un documento para buscar.', '<i class="fas fa-exclamation-triangle"></i>');
        return;
    }

    ocultarMensajeCliente();
    
    if (elementos.buscarClienteBtn) {
        elementos.buscarClienteBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Buscando...';
        elementos.buscarClienteBtn.disabled = true;
    }

    const url = `/api/v1/clientes/buscar_por_documento/?documento=${encodeURIComponent(documento)}`;

    fetch(url)
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            if (data.encontrado) {
                const cliente = data.cliente;
                document.querySelector('input[name="cliente_nombres"]').value = cliente.nombres;
                document.querySelector('input[name="cliente_apellidos"]').value = cliente.apellidos;
                document.querySelector('input[name="cliente_documento"]').value = cliente.documento;
                document.querySelector('input[name="cliente_email"]').value = cliente.email || '';
                document.querySelector('input[name="cliente_telefono"]').value = cliente.telefono || '';
                document.querySelector('textarea[name="cliente_direccion"]').value = cliente.direccion || '';
                document.getElementById('id_cliente').value = cliente.id;

                mostrarMensajeCliente('success',
                    `✓ Cliente encontrado: <strong>${cliente.nombres} ${cliente.apellidos}</strong>`,
                    '<i class="fas fa-check-circle"></i>');
                mostrarBotonesCliente(true);
            } else {
                mostrarMensajeCliente('info',
                    'Cliente no encontrado. Complete los datos para crear uno nuevo.',
                    '<i class="fas fa-info-circle"></i>');
                limpiarCamposCliente();
                mostrarBotonesCliente(true);
            }
        })
        .catch(error => {
            logError('Error al buscar cliente:', error);
            mostrarMensajeCliente('danger',
                `Error: ${error.message}`,
                '<i class="fas fa-exclamation-circle"></i>');
        })
        .finally(() => {
            if (elementos.buscarClienteBtn) {
                elementos.buscarClienteBtn.innerHTML = '<i class="fas fa-search"></i> Buscar';
                elementos.buscarClienteBtn.disabled = false;
            }
        });
}

// Configurar event listeners
function configurarEventListeners() {
    log('🔧 Configurando event listeners...');
    
    elementos.buscarClienteBtn = document.getElementById('buscar_cliente');
    elementos.buscarDocumentoInput = document.getElementById('buscar_documento');
    elementos.probarBusquedaBtn = document.getElementById('probar_busqueda');
    elementos.clienteMensaje = document.getElementById('cliente_mensaje');
    elementos.clienteActions = document.getElementById('cliente_actions');
    
    mostrarBotonesCliente(false);
    ocultarMensajeCliente();
    configurarProductos();

    // Event listener para botón buscar cliente
    if (elementos.buscarClienteBtn) {
        elementos.buscarClienteBtn.addEventListener('click', function(e) {
            e.preventDefault();
            buscarClientePorDocumento(elementos.buscarDocumentoInput.value.trim());
        });
    }
    
    // Event listener para Enter en campo documento
    if (elementos.buscarDocumentoInput) {
        elementos.buscarDocumentoInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                buscarClientePorDocumento(this.value.trim());
            }
        });
    }

    // Event listener para botón agregar item
    const btnAgregarItem = document.getElementById('agregar-item');
    if (btnAgregarItem) {
        btnAgregarItem.addEventListener('click', function(e) {
            e.preventDefault();
            agregarItem();
        });
    }

    // Event listeners para botones eliminar items
    document.querySelectorAll('.eliminar-item').forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            eliminarItem(this.closest('tr'));
        });
    });
}

// Función para validar el formulario antes de enviar
function validarFormulario() {
    log('📋 Validando formulario...');
    
    // Verificar que haya al menos un item válido
    const filas = document.querySelectorAll('table tbody tr');
    let itemsValidos = 0;
    
    for (let fila of filas) {
        const descripcion = fila.querySelector('.producto-descripcion')?.value?.trim();
        const precioInput = fila.querySelector('.producto-precio');
        const precio = precioInput ? parseFloat(precioInput.value) : 0;
        
        // Un item es válido si tiene descripción y precio > 0
        if (descripcion && precio > 0) {
            itemsValidos++;
        }
    }
    
    log(`📊 Items válidos encontrados: ${itemsValidos}`);
    
    if (itemsValidos === 0) {
        alert('⚠️ Debe agregar al menos un artículo a la nota.\n\nComplete:\n✓ Descripción del producto\n✓ Precio unitario (mayor a 0)');
        return false;
    }
    
    return true;
}

// Función para agregar un nuevo item dinámicamente
function agregarItem() {
    log('➕ Agregando nuevo item...');
    
    const tbody = document.getElementById('items-tbody');
    const formsetTotalForms = document.getElementById('id_form-TOTAL_FORMS');
    
    if (!tbody || !formsetTotalForms) {
        logError('No se encontró tbody o formset management form');
        return;
    }
    
    const currentIndex = parseInt(formsetTotalForms.value);
    const lastRow = tbody.querySelector('tr:last-child');
    
    if (!lastRow) {
        logError('No se encontró última fila para clonar');
        return;
    }
    
    // Clonar la fila
    const newRow = lastRow.cloneNode(true);
    newRow.setAttribute('data-form-index', currentIndex);
    
    // Limpiar los valores y actualizar índices
    const inputs = newRow.querySelectorAll('input, textarea, select');
    inputs.forEach(input => {
        if (input.name) {
            input.name = input.name.replace(/form-\d+-/, `form-${currentIndex}-`);
            input.id = input.id.replace(/id_form-\d+-/, `id_form-${currentIndex}-`);
        }
        
        if (input.type === 'checkbox') {
            input.checked = false;
        } else if (input.tagName !== 'BUTTON') {
            input.value = '';
            input.dataset.configured = ''; // Limpiar flag de configuración
        }
    });
    
    tbody.appendChild(newRow);
    formsetTotalForms.value = currentIndex + 1;
    
    // Configurar productos para los nuevos inputs
    configurarProductos();
    
    // Agregar event listener para eliminar
    const btnEliminar = newRow.querySelector('.eliminar-item');
    if (btnEliminar) {
        btnEliminar.addEventListener('click', function(e) {
            e.preventDefault();
            eliminarItem(newRow);
        });
    }
    
    log(`✅ Item agregado. Total: ${formsetTotalForms.value}`);
}

// Función para eliminar un item
function eliminarItem(row) {
    log('🗑️ Eliminando item...');
    
    const deleteCheckbox = row.querySelector('input[type="checkbox"][name*="DELETE"]');
    
    if (!deleteCheckbox) {
        // Item nuevo, eliminar directamente
        row.remove();
    } else {
        // Item guardado, marcar para eliminación
        deleteCheckbox.checked = true;
        row.style.opacity = '0.5';
        row.style.textDecoration = 'line-through';
    }
}

// Ejecutar cuando el DOM esté completamente cargado
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', configurarEventListeners);
} else {
    configurarEventListeners();
}
