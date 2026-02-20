// Almacenar referencias a elementos globales
const elementos = {};
const searchCache = new Map();
const controllers = new Map();
const DEBUG = true; // Cambiar a true para activar logs

// Debug helper
const log = (...args) => DEBUG && console.log(...args);
const logError = (...args) => console.error(...args);

// Debounce helper
function debounce(func, wait) {
    let timeout;
    return function (...args) {
        const context = this;
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(context, args), wait);
    };
}

// Función para buscar productos
function buscarProductos(query, datalistId, type, limit = 10) {
    log('Buscando productos:', { query, datalistId, type, limit });

    if (query.length < 2) {
        const datalist = document.getElementById(datalistId);
        if (datalist) datalist.innerHTML = '';
        return;
    }

    const cacheKey = `${type}:${query}:${limit}`;
    if (searchCache.has(cacheKey)) {
        log('Usando cache para:', cacheKey);
        renderProductsToDatalist(searchCache.get(cacheKey), datalistId, type);
        return;
    }

    if (controllers.has(datalistId)) {
        log('Cancelando petición anterior para:', datalistId);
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
            log('Productos encontrados:', data.productos ? data.productos.length : 0);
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
    const productoInput = row.querySelector('input[name*="producto"]');
    const categoriaInput = row.querySelector('input[name*="categoria"]');
    const almacenamientoInput = row.querySelector('input[name*="almacenamiento"]');
    const ramInput = row.querySelector('input[name*="ram"]');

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

        // Llenar campos ocultos
        if (productoInput) productoInput.value = productoData.id;
        if (categoriaInput) categoriaInput.value = productoData.categoria || '';
        if (almacenamientoInput) almacenamientoInput.value = productoData.almacenamiento || '';
        if (ramInput) ramInput.value = productoData.ram || '';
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
    const debouncedBuscar = debounce(function () {
        buscarProductos(this.value, datalistId, tipoInput, 10);
    }, 250);

    input.addEventListener('input', debouncedBuscar);

    // Event listener para autocompletar
    const autocompletar = function () {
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

// Función para cargar datos de cliente existente
function cargarClienteExistente(clienteId) {
    if (!clienteId) return;

    log('Cargando cliente existente:', clienteId);

    fetch(`/api/v1/clientes/${clienteId}/`)
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            log('Cliente cargado:', data);

            // Llenar campos con datos del cliente
            document.querySelector('input[name="cliente_nombres"]').value = data.nombres || '';
            document.querySelector('input[name="cliente_apellidos"]').value = data.apellidos || '';
            document.querySelector('input[name="cliente_documento"]').value = data.documento || '';
            document.querySelector('input[name="cliente_email"]').value = data.email || '';
            document.querySelector('input[name="cliente_telefono"]').value = data.telefono || '';
            document.querySelector('textarea[name="cliente_direccion"]').value = data.direccion || '';

            // Mostrar mensaje de cliente cargado
            mostrarMensajeCliente('info',
                `Cliente <strong>${data.nombres} ${data.apellidos}</strong> cargado. Puede editar los datos si es necesario.`,
                '<i data-lucide="user"></i>');

            // Los botones están visibles por defecto ahora
        })
        .catch(error => {
            logError('Error al cargar cliente:', error);
            mostrarMensajeCliente('danger',
                'Error al cargar datos del cliente.',
                '<i data-lucide="alert-circle"></i>');
        });
}

// Función para verificar si mostrar botones basado en campos llenos
function verificarMostrarBotonesCliente() {
    // Los botones están siempre visibles cuando los campos están desbloqueados
    mostrarBotonesCliente(true);
}

// Función para mostrar/ocultar los botones de acción del cliente (segura)
function mostrarBotonesCliente(mostrar) {
    try {
        const actions = document.getElementById('cliente_actions');
        if (!actions) return;
        if (mostrar) {
            actions.style.display = 'flex';
            actions.style.opacity = '1';
            actions.removeAttribute('aria-hidden');
        } else {
            actions.style.display = 'none';
            actions.style.opacity = '0';
            actions.setAttribute('aria-hidden', 'true');
        }
        log('mostrarBotonesCliente:', mostrar);
    } catch (err) {
        logError('Error en mostrarBotonesCliente:', err);
    }
}

// Función para bloquear/desbloquear campos del cliente
function bloquearCamposCliente(bloquear) {
    const campos = ['cliente_nombres', 'cliente_apellidos', 'cliente_documento', 'cliente_email', 'cliente_telefono'];
    campos.forEach(name => {
        const el = document.querySelector(`input[name="${name}"]`);
        if (el) {
            if (bloquear) {
                el.style.backgroundColor = '#f8f9fa';
                el.style.opacity = '0.7';
            } else {
                el.style.backgroundColor = '';
                el.style.opacity = '';
            }
        }
    });

    // Campo dirección
    const dir = document.querySelector('textarea[name="cliente_direccion"]');
    if (dir) {
        if (bloquear) {
            dir.style.backgroundColor = '#f8f9fa';
            dir.style.opacity = '0.7';
        } else {
            dir.style.backgroundColor = '';
            dir.style.opacity = '';
        }
    }
}

// Función para crear o actualizar cliente
function crearCliente() {
    log('Creando o actualizando cliente...');

    const clienteData = {
        nombres: document.querySelector('input[name="cliente_nombres"]').value.trim(),
        apellidos: document.querySelector('input[name="cliente_apellidos"]').value.trim(),
        documento: document.querySelector('input[name="cliente_documento"]').value.trim(),
        email: document.querySelector('input[name="cliente_email"]').value.trim(),
        telefono: document.querySelector('input[name="cliente_telefono"]').value.trim(),
        direccion: document.querySelector('textarea[name="cliente_direccion"]').value.trim()
    };

    log('Datos del cliente:', clienteData);

    // Validar campos requeridos
    if (!clienteData.nombres || !clienteData.apellidos || !clienteData.documento) {
        mostrarMensajeCliente('danger',
            'Los campos Nombres, Apellidos y Documento son obligatorios.',
            '<i data-lucide="alert-triangle"></i>');
        return;
    }

    // Mostrar loading
    const guardarBtn = document.getElementById('guardar_cliente');
    if (guardarBtn) {
        guardarBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Guardando...';
        guardarBtn.disabled = true;
        log('Botón deshabilitado');
    } else {
        logError('Botón guardar_cliente no encontrado');
    }

    const clienteId = document.getElementById('id_cliente').value;
    const url = clienteId ? `/api/v1/clientes/${clienteId}/` : '/api/v1/clientes/';
    const method = clienteId ? 'PUT' : 'POST';

    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        },
        body: JSON.stringify(clienteData)
    })
        .then(response => {
            log('Respuesta recibida:', response.status, response.statusText);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            log('Cliente guardado:', data);

            // Actualizar campo cliente oculto
            document.getElementById('id_cliente').value = data.id;

            // Mantener campos desbloqueados para futuras ediciones
            bloquearCamposCliente(false);

            // Mostrar mensaje de éxito
            const mensaje = clienteId ? 'Cliente actualizado con éxito.' : 'Cliente creado con éxito.';
            mostrarMensajeCliente('success', mensaje, '<i data-lucide="check-circle"></i>');

            // Los botones permanecen visibles para futuras ediciones

            // Limpiar campo de búsqueda
            if (elementos.buscarDocumentoInput) {
                elementos.buscarDocumentoInput.value = '';
            }
        })
        .catch(error => {
            logError('Error al guardar cliente:', error);
            mostrarMensajeCliente('danger',
                `Error al guardar cliente: ${error.message}`,
                '<i data-lucide="alert-circle"></i>');
        })
        .finally(() => {
            log('Ejecutando finally - restaurando botón');
            // Restaurar botón
            if (guardarBtn) {
                guardarBtn.innerHTML = '<i data-lucide="save"></i> Guardar';
                if (window.refreshLucideIcons) window.refreshLucideIcons();
                guardarBtn.disabled = false;
                log('Botón restaurado');
            } else {
                logError('No se pudo restaurar el botón - guardarBtn es null');
            }
        });
}

// Función para mostrar mensaje
function mostrarMensajeCliente(tipo, mensaje, icono = '') {
    if (!elementos.clienteMensaje) return;
    elementos.clienteMensaje.className = `alert alert-${tipo} d-block`;
    elementos.clienteMensaje.innerHTML = `${icono} ${mensaje}`;
    // Re-render Lucide icons for dynamically inserted content
    if (window.refreshLucideIcons) {
        window.refreshLucideIcons();
    }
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

    // Nota: Ya no bloqueamos automáticamente aquí, se hace en el contexto apropiado
}

// Función para buscar cliente por documento
function buscarClientePorDocumento(documento) {
    if (!documento.trim()) {
        mostrarMensajeCliente('warning', 'Por favor, ingrese un documento para buscar.', '<i data-lucide="alert-triangle"></i>');
        return;
    }

    ocultarMensajeCliente();

    if (elementos.buscarClienteBtn) {
        elementos.buscarClienteBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Buscando...';
        elementos.buscarClienteBtn.disabled = true;
    }

    const url = `/api/cliente/buscar/?documento=${encodeURIComponent(documento)}`;

    fetch(url)
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            if (data.encontrado) {
                const cliente = data;
                document.querySelector('input[name="cliente_nombres"]').value = cliente.nombres;
                document.querySelector('input[name="cliente_apellidos"]').value = cliente.apellidos;
                document.querySelector('input[name="cliente_documento"]').value = cliente.documento;
                document.querySelector('input[name="cliente_email"]').value = cliente.email || '';
                document.querySelector('input[name="cliente_telefono"]').value = cliente.telefono || '';
                document.querySelector('textarea[name="cliente_direccion"]').value = cliente.direccion || '';
                document.getElementById('id_cliente').value = cliente.id;

                // Permitir edición de campos incluso cuando se encuentra cliente
                bloquearCamposCliente(false);

                mostrarMensajeCliente('success',
                    `Cliente encontrado: <strong>${cliente.nombres} ${cliente.apellidos}</strong>. Puede editar los datos si es necesario.`,
                    '<i data-lucide="check-circle"></i>');
            } else {
                mostrarMensajeCliente('danger',
                    'Cliente no encontrado. Complete los datos para crear uno nuevo.',
                    '<i data-lucide="alert-triangle"></i>');
                limpiarCamposCliente();
                // Desbloquear campos para crear cliente nuevo
                bloquearCamposCliente(false);
                mostrarBotonesCliente(true);
            }
        })
        .catch(error => {
            mostrarMensajeCliente('danger',
                `Error: ${error.message}`,
                '<i data-lucide="alert-circle"></i>');
        })
        .finally(() => {
            if (elementos.buscarClienteBtn) {
                elementos.buscarClienteBtn.innerHTML = '<i data-lucide="search"></i> Buscar';
                if (window.refreshLucideIcons) window.refreshLucideIcons();
                elementos.buscarClienteBtn.disabled = false;
            }
        });
}

// Función para guardar un producto de la fila al catálogo
function guardarProductoRow(row) {
    const codigoInput = row.querySelector('.producto-codigo');
    const descripcionInput = row.querySelector('.producto-descripcion');
    const precioInput = row.querySelector('.producto-precio');
    const categoriaInput = row.querySelector('.item-categoria');
    const almacenamientoInput = row.querySelector('.item-almacenamiento');
    const ramInput = row.querySelector('.item-ram');
    const productoIdInput = row.querySelector('.item-producto-id');

    const codigo = codigoInput.value.trim();
    const nombre = descripcionInput.value.trim();
    const precio = parseFloat(precioInput.value) || 0;

    if (!nombre || precio <= 0) {
        alert('Debe ingresar al menos una descripción y un precio válido.');
        return;
    }

    const btn = row.querySelector('.agregar-catalogo');
    const originalHTML = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
    btn.disabled = true;

    // Determinar categoría por el código o descripción si no está establecida
    let categoria = (categoriaInput && categoriaInput.value) ? categoriaInput.value : 'otros';
    if (categoria === 'otros' || !categoria) {
        const lowerDesc = nombre.toLowerCase();
        if (lowerDesc.includes('laptop')) categoria = 'laptop';
        else if (lowerDesc.includes('camara') || lowerDesc.includes('cámara')) categoria = 'camaras';
        else if (lowerDesc.includes('mouse')) categoria = 'mouse';
        else if (lowerDesc.includes('teclado')) categoria = 'teclados';
        else if (lowerDesc.includes('monitor')) categoria = 'monitores';
    }

    const productData = {
        nombre: nombre,
        codigo: codigo || '', // El backend generará uno si está vacío
        precio: precio,
        categoria: categoria,
        almacenamiento: (almacenamientoInput && almacenamientoInput.value) ? almacenamientoInput.value : '',
        ram: (ramInput && ramInput.value) ? ramInput.value : '',
        activo: true,
        stock_actual: 0
    };

    fetch('/api/v1/productos/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        },
        body: JSON.stringify(productData)
    })
        .then(response => {
            if (!response.ok) return response.json().then(err => { throw err; });
            return response.json();
        })
        .then(data => {
            // Actualizar la fila con los datos devueltos
            if (productoIdInput) productoIdInput.value = data.id;
            if (codigoInput && data.codigo) codigoInput.value = data.codigo;

            btn.innerHTML = '<svg class="lucide lucide-sm" width="16" height="16" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><polyline points="20 6 9 17 4 12" stroke="white" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
            btn.style.background = 'linear-gradient(135deg, #17a2b8 0%, #138496 100%)';
            btn.title = 'Producto guardado en catálogo';

            // Notificación visual rápida
            const toast = document.createElement('div');
            toast.style = "position:fixed; bottom:20px; right:20px; background:#2ecc71; color:white; padding:10px 20px; border-radius:8px; z-index:10000; box-shadow:0 4px 12px rgba(0,0,0,0.15); font-weight:bold;";
            toast.innerHTML = `Producto "${data.nombre}" guardado en catálogo con código ${data.codigo}`;
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 4000);
        })
        .catch(error => {
            console.error('Error al guardar producto:', error);
            alert('Error al guardar producto: ' + (error.detail || JSON.stringify(error)));
            btn.innerHTML = originalHTML;
            btn.disabled = false;
        });
}


// Configurar event listeners
function configurarEventListeners() {
    elementos.buscarClienteBtn = document.getElementById('buscar_cliente');
    elementos.buscarDocumentoInput = document.getElementById('buscar_documento');
    elementos.clienteMensaje = document.getElementById('cliente_mensaje');

    // Los botones están siempre visibles ahora
    mostrarBotonesCliente(true);
    ocultarMensajeCliente();
    configurarProductos();

    // Inicialmente desbloquear campos del cliente para permitir edición directa
    bloquearCamposCliente(false);

    // Cargar cliente existente si hay uno seleccionado
    const clienteId = document.getElementById('id_cliente')?.value;
    if (clienteId) {
        cargarClienteExistente(clienteId);
    }

    // Event listener para botón buscar cliente
    if (elementos.buscarClienteBtn) {
        elementos.buscarClienteBtn.addEventListener('click', function (e) {
            e.preventDefault();
            const documento = elementos.buscarDocumentoInput.value.trim();
            buscarClientePorDocumento(documento);
        });
    }

    // Event listener para Enter en campo documento
    if (elementos.buscarDocumentoInput) {
        elementos.buscarDocumentoInput.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                buscarClientePorDocumento(this.value.trim());
            }
        });
    }

    // Event listener para agregar nuevo item
    const btnAgregarItem = document.getElementById('agregar-item');
    if (btnAgregarItem) {
        btnAgregarItem.addEventListener('click', function (e) {
            e.preventDefault();
            log('Agregar item clickeado');
            agregarItem();
        });
    } else {
        logError('Botón agregar-item no encontrado');
    }

    // Configurar listeners para acciones de cada fila
    configurarAccionesFilas();

    // Event listener para botón crear cliente nuevo
    const crearClienteBtn = document.getElementById('crear_cliente');
    if (crearClienteBtn) {
        crearClienteBtn.addEventListener('click', function (e) {
            e.preventDefault();
            limpiarCamposCliente();
            bloquearCamposCliente(false);
            mostrarMensajeCliente('info',
                'Complete los datos del nuevo cliente y haga clic en "Guardar".',
                '<i data-lucide="user-plus"></i>');
        });
    }

    // Event listener para botón guardar cliente
    const guardarClienteBtn = document.getElementById('guardar_cliente');
    if (guardarClienteBtn) {
        guardarClienteBtn.addEventListener('click', function (e) {
            e.preventDefault();
            crearCliente();
        });
    }

    // Event listener para botón cancelar cliente
    const cancelarClienteBtn = document.getElementById('cancelar_cliente');
    if (cancelarClienteBtn) {
        cancelarClienteBtn.addEventListener('click', function (e) {
            e.preventDefault();
            limpiarCamposCliente();
        });
    }
}

function configurarAccionesFilas() {
    document.querySelectorAll('#items-tbody tr').forEach(row => {
        // Eliminar item
        const btnEliminar = row.querySelector('.eliminar-item');
        if (btnEliminar && !btnEliminar.dataset.configured) {
            btnEliminar.dataset.configured = 'true';
            btnEliminar.addEventListener('click', () => eliminarItem(row));
        }

        // Agregar al catálogo
        const btnCatalogo = row.querySelector('.agregar-catalogo');
        if (btnCatalogo && !btnCatalogo.dataset.configured) {
            btnCatalogo.dataset.configured = 'true';
            btnCatalogo.addEventListener('click', () => guardarProductoRow(row));
        }
    });
}


// Función para validar el formulario antes de enviar
function validarFormulario() {
    log('Validando formulario...');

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

    log(`Items válidos encontrados: ${itemsValidos}`);

    if (itemsValidos === 0) {
        alert('Debe agregar al menos un artículo a la nota.\n\nComplete:\n- Descripción del producto\n- Precio unitario (mayor a 0)');
        return false;
    }

    return true;
}

// Función para agregar un nuevo item dinámicamente
function agregarItem() {
    log('Agregando nuevo item...');
    const tbody = document.getElementById('items-tbody');
    const formsetTotalForms = document.getElementById('id_form-TOTAL_FORMS');

    if (!tbody || !formsetTotalForms) return;

    const currentIndex = parseInt(formsetTotalForms.value);
    const firstRow = tbody.querySelector('tr');

    const newRow = firstRow.cloneNode(true);
    newRow.setAttribute('data-form-index', currentIndex);
    newRow.style.opacity = '1';
    newRow.style.textDecoration = 'none';

    // Limpiar los valores y actualizar índices
    newRow.querySelectorAll('input, textarea, select').forEach(input => {
        if (input.name) {
            input.name = input.name.replace(/form-\d+-/, `form-${currentIndex}-`);
            input.id = input.id.replace(/id_form-\d+-/, `id_form-${currentIndex}-`);
        }
        if (input.type === 'checkbox') input.checked = false;
        else input.value = '';
        delete input.dataset.configured;
    });

    // Encontrar y limpiar los botones en la nueva fila
    const btnCat = newRow.querySelector('.agregar-catalogo');
    if (btnCat) {
        delete btnCat.dataset.configured;
        btnCat.innerHTML = '<svg class="lucide lucide-sm" width="16" height="16" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z" stroke="white" stroke-width="1.5" fill="none"/><polyline points="17 21 17 13 7 13 7 21" stroke="white" stroke-width="1.5" fill="none"/></svg>';
        btnCat.style.background = 'linear-gradient(135deg, #2ecc71 0%, #27ae60 100%)';
        btnCat.disabled = false;
        btnCat.title = 'Guardar como producto nuevo en catálogo';
    }

    const btnDel = newRow.querySelector('.eliminar-item');
    if (btnDel) delete btnDel.dataset.configured;

    tbody.appendChild(newRow);
    formsetTotalForms.value = currentIndex + 1;

    configurarProductos();
    configurarAccionesFilas();
    if (window.refreshLucideIcons) window.refreshLucideIcons();
}

// Función para eliminar un item
function eliminarItem(row) {
    const deleteCheckbox = row.querySelector('input[type="checkbox"][name*="DELETE"]');
    if (!deleteCheckbox) {
        row.remove();
    } else {
        deleteCheckbox.checked = !deleteCheckbox.checked;
        if (deleteCheckbox.checked) {
            row.style.opacity = '0.4';
            row.style.textDecoration = 'line-through';
        } else {
            row.style.opacity = '1';
            row.style.textDecoration = 'none';
        }
    }
}


// Ejecutar cuando el DOM esté completamente cargado
if (document.readyState === 'loading') {
    log('DOM aún cargando, esperando DOMContentLoaded');
    document.addEventListener('DOMContentLoaded', configurarEventListeners);
} else {
    log('DOM ya cargado, ejecutando configurarEventListeners inmediatamente');
    configurarEventListeners();
}
