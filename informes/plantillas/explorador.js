// @ts-check
/**
 * @typedef {{Título:string, Institución:string, País:string, URL:string, nivel:string,
 * temas_demanda:string[], Temas_Específicos:string, tipo:string, Tipo_Recurso:string,
 * usa_ia:boolean, pago_para_practicar:boolean, verificacion?:string, area:string,
 * plataforma?:string, horas?:number|null, herramientas?:string[], contenidos?:string[],
 * resultados_aprendizaje?:string[], descripcion?:string, certificado?:boolean|string,
 * acceso?:string, publico?:string, requisitos?:string, academia?:string, aliado?:string,
 * en_catalogo?:string, ruta?:string, enlace_a_portada?:boolean}} Recurso
 */

/** @param {unknown} valor */
function esc(valor) {
  return String(valor ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;')
    .replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
}

const areasCurso = [
  {id:0, nombre:'Fundamentos de IA', patron:/alfabet|instruccion|prompt/, ejemplo:'Escribe una instrucción para un asistente, compara dos respuestas y comprueba sus fuentes.'},
  {id:1, nombre:'IA en el trabajo', patron:/ia aplicada|ia de uso|aplicada al trabajo/, ejemplo:'Convierte notas de una reunión en un acta y verifica cada compromiso con el texto original.'},
  {id:2, nombre:'Análisis de datos', patron:/datos|hojas de calculo/, ejemplo:'Limpia una tabla de ventas, calcula los totales por sede y presenta los resultados en un gráfico.'},
  {id:3, nombre:'Programación y automatización', patron:/program|automatiz|sistemas/, ejemplo:'Automatiza la unión de archivos mensuales y comprueba que se conservaron todos los registros.'},
  {id:4, nombre:'Aprendizaje automático', patron:/machine|aprendizaje autom|modelado/, ejemplo:'Entrena un modelo de clasificación y evalúa sus errores con ejemplos que no vio durante el entrenamiento.'},
  {id:5, nombre:'Seguridad, privacidad y ética', patron:/ciber|segur|privac|etica/, ejemplo:'Revisa una tabla de clientes ficticios y decide qué datos excluir antes de usar un asistente.'},
  {id:6, nombre:'Habilidades para el trabajo', patron:/no usa ia|ninguna|sin ia/, ejemplo:'Prepara una propuesta de venta y practica cómo responder a una pregunta del cliente.'}
];
const formatosCurso = [
  {id:0, nombre:'Curso en línea', ejemplo:'Sigue una secuencia de lecciones. Revisa la duración y los requisitos antes de inscribirte.'},
  {id:1, nombre:'Ruta de aprendizaje', ejemplo:'Combina varios cursos o unidades para desarrollar una habilidad paso a paso.'},
  {id:2, nombre:'Módulos y actividades', ejemplo:'Practica con unidades guiadas y actividades del proveedor.'},
  {id:3, nombre:'Video', ejemplo:'Observa una demostración y repite el procedimiento a tu propio ritmo.'},
  {id:4, nombre:'Guía o material descargable', ejemplo:'Consulta los pasos y utiliza el material durante una tarea concreta.'},
  {id:5, nombre:'Libro web', ejemplo:'Profundiza en los conceptos consultando capítulos y ejemplos.'},
  {id:6, nombre:'Tutorial o ejercicios con código', ejemplo:'Ejecuta los ejemplos y modifica los datos de entrada para comprobar el resultado.'},
  {id:7, nombre:'Simulador', ejemplo:'Prueba varios escenarios y compara los resultados en un entorno de práctica.'},
  {id:8, nombre:'Otro', ejemplo:'Consulta el formato original en la ficha del proveedor.'}
];

/** @param {Recurso} r */
function areaCurso(r) {
  const area = normalizarTexto(r.area || '');
  // La protección de datos pertenece a seguridad aunque el nombre contenga «datos».
  if (areasCurso[6].patron.test(area)) return areasCurso[6];
  if (areasCurso[5].patron.test(area)) return areasCurso[5];
  return areasCurso.find(grupo => grupo.patron.test(area)) ||
    {id:8, nombre:'Sin área definida', ejemplo:'La descripción disponible no permite identificar una sola área temática.'};
}

/** @param {Recurso} r */
function formatoCurso(r) {
  if (/^ruta(?: |$)/.test(normalizarTexto(r.Tipo_Recurso || ''))) return formatosCurso[1];
  if (r.tipo === 'Ruta o módulo interactivo') return formatosCurso[2];
  return formatosCurso.find(formato => formato.nombre === r.tipo) || formatosCurso[8];
}

/** @param {Recurso} r */
function accesoCurso(r) {
  if (r.acceso === 'oyente') return 'Oyente · gratuidad por confirmar';
  if (r.acceso === 'convocatoria') return 'Convocatoria · revisar fechas';
  if (!r.acceso || r.acceso === 'sin dato') return 'Acceso por confirmar';
  return r.acceso === 'libre' ? 'Acceso libre' : r.acceso.charAt(0).toUpperCase() + r.acceso.slice(1);
}

/** @param {Recurso} r */
function certificadoCurso(r) {
  if (r.certificado === true) return 'Disponible';
  if (r.certificado === false || r.certificado === 'no') return 'Sin certificado registrado';
  return r.certificado || 'sin dato';
}

/** @param {number} id @param {string} vista */
function calcomania(id, vista) {
  return `<span class="pegatina ${vista}" aria-hidden="true" style="background-position:${(id%3)*50}% ${Math.floor(id/3)*50}%"></span>`;
}

/** @param {Recurso} r */
function franja(r) {
  if (!r.horas) return 'pendiente';
  if (r.horas <= 4) return 'corta';
  return r.horas <= 20 ? 'media' : 'larga';
}

/** @param {Recurso} r */
function esAtenea(r) {
  return (r.academia ?? 'no') !== 'no';
}

/** La hoja TIC de la matriz es la que curó Academia Atenea. @param {Recurso} r */
function esSeleccion(r) {
  return r.academia === 'selección TIC';
}

/** @param {Recurso} r */
function selloAcademia(r) {
  return esAtenea(r) ? `<span class="sello-academia"><i class="logo-academia" role="img" aria-label="Academia Atenea"></i>${esSeleccion(r) ? '<b>Selección TIC</b>' : ''}${r.ruta ? '<b>Ruta de Academia</b>' : ''}</span>` : '';
}

/** @param {Recurso} r */
function proveedorCurso(r) {
  return r.Institución + (r.aliado && r.aliado !== r.Institución ? ', con ' + r.aliado : '');
}

/** @param {string} texto */
function normalizarTexto(texto) {
  return texto.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
}

/** @param {Recurso} recurso @param {string} tema */
function coincideTema(recurso, tema) {
  const clave = normalizarTexto(tema);
  return recurso.temas_demanda.some(etiqueta => {
    const valor = normalizarTexto(etiqueta);
    return valor && (valor.includes(clave) || clave.includes(valor));
  });
}

/** @param {HTMLFormElement} formulario @param {string} seleccion */
function aplicarTipoRecurso(formulario, seleccion) {
  const formato = formulario.elements.namedItem('formato');
  const ia = formulario.elements.namedItem('ia');
  if (formato instanceof HTMLSelectElement && ia instanceof HTMLInputElement) {
    formato.value = seleccion === 'cursos' || seleccion === 'ia' ? formatosCurso[0].nombre : '';
    ia.checked = seleccion === 'ia' || seleccion === 'sin-pago';
  }
}

/**
 * @param {Recurso[]} recursos
 * @param {(titulo:string, elemento:HTMLElement)=>void} mostrar
 */
function prepararExplorador(recursos, mostrar) {
  const numero = new Intl.NumberFormat('es-CO').format;
  const formulario = document.querySelector('#filtros');
  if (!(formulario instanceof HTMLFormElement)) return;
  /** @param {string} id */
  function elemento(id) {
    const el = document.getElementById(id);
    if (!el) throw new Error('Falta el control ' + id);
    return el;
  }
  const etiquetaAtenea = elemento('solo-atenea');
  const etiquetaSeleccion = elemento('solo-seleccion');
  etiquetaAtenea.hidden = !recursos.some(esAtenea);
  etiquetaSeleccion.hidden = !recursos.some(esSeleccion);
  const atajos = elemento('atajos').querySelectorAll('button[data-seleccion]');
  const verSeleccion = elemento('ver-seleccion');
  const grupos = elemento('tipologias');
  const resumen = elemento('orientacion');
  const lista = elemento('resultados');
  const conteo = elemento('conteo');
  const siguientes = elemento('mostrar-mas');
  const formato = /** @type {HTMLSelectElement} */ (elemento('formato'));
  const orden = /** @type {HTMLSelectElement} */ (formulario.elements.namedItem('orden'));
  const indice = recursos.map((r, posicion) => {
    const area = areaCurso(r);
    const tipo = formatoCurso(r);
    const texto = normalizarTexto([r.Título, r.Institución, r.aliado, r.plataforma, r.País, r.Temas_Específicos,
      area.nombre, tipo.nombre, r.descripcion, r.publico, ...r.temas_demanda, ...(r.herramientas || []),
      ...(r.contenidos || []), ...(r.resultados_aprendizaje || [])].join(' '));
    return {r, posicion, texto, area, tipo};
  });

  /** @param {string} nombre @param {string[]} valores */
  const opciones = (nombre, valores) => {
    const selector = formulario.elements.namedItem(nombre);
    if (!(selector instanceof HTMLSelectElement)) return;
    for (const valor of [...new Set(valores.filter(Boolean))].sort((a,b) => a.localeCompare(b,'es'))) {
      selector.add(new Option(valor.charAt(0).toUpperCase() + valor.slice(1), valor));
    }
  };
  opciones('tema', recursos.flatMap(r => r.temas_demanda).filter(t => t !== 'ninguno'));
  opciones('formato', indice.map(item => item.tipo.nombre));
  opciones('nivel', recursos.map(r => r.nivel));
  opciones('acceso', recursos.map(accesoCurso));
  opciones('certificado', recursos.map(certificadoCurso));
  opciones('institucion', recursos.map(r => r.Institución));
  opciones('pais', recursos.map(r => r.País));
  opciones('herramienta', recursos.flatMap(r => r.herramientas || []));

  let vista = 'area';
  let areaActiva = '';
  const lote = 12;
  let cantidad = lote;
  const todos = {id:7, nombre:'Todas las áreas', ejemplo:''};

  /** @param {typeof indice} resultados */
  const pintarGrupos = resultados => {
    const porArea = vista === 'area';
    const elegido = porArea ? areaActiva : formato.value;
    const valores = porArea ? indice.map(i=>i.area) : indice.map(i=>i.tipo);
    const unicos = [...new Map(valores.map(g => [g.id, g])).values()].sort((a,b)=>a.id-b.id);
    grupos.classList.toggle('tres-columnas', unicos.length === 8);
    const primero = porArea ? todos : {id:8, nombre:'Todos los formatos', ejemplo:''};
    const anterior = document.activeElement;
    const foco = anterior instanceof HTMLElement && grupos.contains(anterior) ? anterior.dataset.grupo : null;
    grupos.innerHTML = [primero,...unicos].map(grupo => {
      const valor = grupo === primero ? '' : grupo.nombre;
      const total = valor ? resultados.filter(item => (porArea ? item.area : item.tipo).nombre === valor).length : resultados.length;
      return `<button type="button" class="color-${grupo.id}" data-grupo="${esc(valor)}" aria-pressed="${elegido === valor}">
        ${calcomania(grupo.id, vista)}<span><b>${esc(grupo.nombre)}</b><small>${numero(total)} ${total === 1 ? 'recurso' : 'recursos'}</small></span>
      </button>`;
    }).join('');
    if (foco != null) [...grupos.querySelectorAll('button')].find(b=>b.dataset.grupo===foco)?.focus({preventScroll:true});
  };

  /** @param {typeof indice} visibles */
  const pintarResumen = visibles => {
    const area = areasCurso.find(a=>a.nombre===areaActiva);
    const tipo = formatosCurso.find(t=>t.nombre===formato.value);
    const grupo = vista === 'area' ? area || tipo : tipo || area;
    const herramientas = new Map();
    for (const {r} of visibles) {
      for (const h of new Set(r.herramientas || [])) herramientas.set(h, (herramientas.get(h) || 0)+1);
    }
    const populares = [...herramientas].sort((a,b)=>b[1]-a[1]).slice(0,5);
    const conIA = visibles.filter(({r})=>r.usa_ia).length;
    const inicial = visibles.filter(({r})=>r.nivel==='inicial').length;
    const breves = visibles.filter(({r})=>franja(r)==='corta').length;
    const registrados = visibles.filter(({r})=>r.horas).length;
    resumen.innerHTML = `
      <div class="lectura-grupo">
        <div>
          <h3>${esc(grupo?.nombre || 'Explora la selección')}</h3>
          <p>${grupo ? (grupo===area ? '<b>Ejercicio sugerido.</b> ' : '') + esc(grupo.ejemplo) :
            'Elige un área para descubrir qué podrías practicar o filtra por una herramienta que quieras aprender.'}</p>
          ${populares.length ? `<div class="herramientas">${populares.map(([h,n]) =>
            `<button type="button" data-herramienta="${esc(h)}">${esc(h)} (${n})</button>`).join('')}</div>` : ''}
        </div>
        <dl><div><dt>Enseñan IA</dt><dd>${conIA}</dd></div>
          <div><dt>Nivel inicial</dt><dd>${inicial}</dd></div>
          <div title="${registrados} recursos informan la duración"><dt>Hasta 4 horas</dt><dd>${breves}</dd></div></dl>
      </div>
      <div class="activos"></div>`;
    const activos = resumen.querySelector('.activos');
    if (areaActiva) activos?.insertAdjacentHTML('beforeend',`<button type="button" data-quitar="area">${esc(areaActiva)} ×</button>`);
    for (const [campo, valor] of new FormData(formulario)) {
      if (!valor || campo === 'orden' || campo === 'buscar') continue;
      const control = formulario.elements.namedItem(campo);
      const etiqueta = control instanceof HTMLSelectElement
        ? control.selectedOptions[0].text
        : control instanceof HTMLInputElement ? control.labels?.[0]?.textContent?.trim() : null;
      activos?.insertAdjacentHTML('beforeend',`<button type="button" data-quitar="${esc(campo)}">${esc(etiqueta || valor)} ×</button>`);
    }
    if (new FormData(formulario).has('atenea')) {
      const convocatorias = visibles.filter(({r}) => r.acceso === 'convocatoria').length;
      const registro = visibles.filter(({r}) => r.acceso === 'registro gratuito').length;
      resumen.insertAdjacentHTML('beforeend', `<p class="propios">En esta selección de Atenea hay ${registro} registros con inscripción gratuita y ${convocatorias} por convocatoria. Revisa las fechas y los requisitos en la página de cada opción.</p>`);
    }
  };

  /** @param {typeof indice[number]} item */
  const tarjeta = ({r, posicion, area, tipo}) => {
    const horas = r.horas ? r.horas.toLocaleString('es-CO',{maximumFractionDigits:2})+' h' : 'Duración sin dato';
    const contenido = r.descripcion || r.Temas_Específicos || r.contenidos?.join(' · ');
    return `<article${esAtenea(r) ? ' class="de-academia"' : ''}>
      <div class="banda-ficha color-${vista === 'area' ? area.id : tipo.id}">${vista === 'area' ? calcomania(area.id,'area') : calcomania(tipo.id,'formato')}
        <div><b>${esc(area.nombre)}</b><small>${esc(tipo.nombre)}</small></div>
      </div>
      <div class="detalle-tarjeta">
        ${selloAcademia(r)}
        <div class="etiquetas"><small>${r.usa_ia ? 'Enseña IA' : 'Complementario'}</small><small>${esc(r.nivel)}</small><small>${horas}</small></div>
        <button type="button" data-ficha="${posicion}" aria-haspopup="dialog">${esc(r.Título)}</button>
        <p class="proveedor">${esc(proveedorCurso(r))}</p>
        ${contenido ? `<p class="resumen-ficha">${esc(contenido)}</p>` : ''}
        <div class="condiciones"><b>${esc(accesoCurso(r))}</b>
          <small>${r.pago_para_practicar ? 'Práctica con herramienta de pago' : 'Sin herramienta de pago identificada'}</small>
          ${esAtenea(r) && r.en_catalogo === 'no' ? '<small>No aparecía en el catálogo público de Academia al consultarlo</small>' : ''}
          ${r.enlace_a_portada ? '<small>Su enlace lleva a la portada del proveedor: vigencia por confirmar</small>' : ''}
          ${r.verificacion === 'catalogo' && !esAtenea(r) ? '<small>Datos de la ficha del catálogo</small>' : ''}
        </div>
      </div>
    </article>`;
  };

  const actualizar = () => {
    const filtros = new FormData(formulario);
    const palabras = normalizarTexto(String(filtros.get('buscar'))).split(/\s+/);
    const tema = String(filtros.get('tema') || '');
    const herramienta = String(filtros.get('herramienta') || '');
    /** @param {string} campo @param {string} valor */
    const coincide = (campo, valor) => !filtros.get(campo) || filtros.get(campo) === valor;
    const comunes = indice.filter(({r, texto}) =>
      palabras.every(palabra => texto.includes(palabra)) &&
      (!tema || coincideTema(r, tema)) &&
      (!herramienta || r.herramientas?.includes(herramienta)) &&
      coincide('nivel', r.nivel) && coincide('duracion',franja(r)) &&
      coincide('acceso',accesoCurso(r)) && coincide('certificado',certificadoCurso(r)) &&
      coincide('institucion',r.Institución) && coincide('pais',r.País) &&
      (!filtros.has('gratis') || !r.pago_para_practicar)
    );
    // Cada control muestra cuántos resultados devolvería al cambiar solo su selección.
    const propios = comunes.filter(item => esAtenea(item.r));
    const seleccion_ = propios.filter(item => esSeleccion(item.r));
    const base = filtros.has('seleccion') ? seleccion_ : filtros.has('atenea') ? propios : comunes;
    const porArea = areaActiva ? base.filter(item => item.area.nombre === areaActiva) : base;
    const soloIA = filtros.has('ia');
    const todosLosFormatos = soloIA ? porArea.filter(item => item.r.usa_ia) : porArea;
    /** @param {typeof indice[number]} item */
    const coincideTipo = item => coincide('formato', item.tipo.nombre) && (!soloIA || item.r.usa_ia);
    const visibles = porArea.filter(coincideTipo);
    /** @param {typeof indice} grupo */
    const total = grupo => grupo.filter(item => (!areaActiva || item.area.nombre === areaActiva) && coincideTipo(item)).length;
    etiquetaAtenea.querySelector('span')?.replaceChildren(`Academia Atenea (${total(propios)})`);
    etiquetaSeleccion.querySelector('span')?.replaceChildren(`Selección TIC de Academia (${total(seleccion_)})`);
    pintarGrupos(vista === 'area' ? base.filter(coincideTipo) : todosLosFormatos);
    const enLinea = porArea.filter(item => item.tipo.id === 0);
    const totales = new Map([
      ['todos', porArea.length], ['cursos', enLinea.length],
      ['ia', enLinea.filter(item => item.r.usa_ia).length]
    ]);
    const activo = formato.value === formatosCurso[0].nombre ? (soloIA ? 'ia' : 'cursos')
      : !formato.value && !soloIA ? 'todos' : '';
    for (const boton of atajos) {
      const clave = boton.getAttribute('data-seleccion') || '';
      boton.setAttribute('aria-pressed',String(clave === activo));
      boton.querySelector('strong')?.replaceChildren(numero(totales.get(clave) ?? 0));
    }
    const seleccion = [formato.value, soloIA ? 'Enseña IA' : ''].filter(Boolean).join(' · ');
    verSeleccion.textContent = visibles.length
      ? `${seleccion ? seleccion+' · ' : ''}Ver ${numero(visibles.length)} ${visibles.length===1?'resultado':'resultados'} ↓`
      : 'Sin coincidencias · Revisar filtros ↓';
    pintarResumen(visibles);
    if (orden.value==='titulo') visibles.sort((a,b)=>a.r.Título.localeCompare(b.r.Título,'es'));
    if (orden.value==='menos' || orden.value==='mas') {
      const signo = orden.value==='menos' ? 1 : -1;
      visibles.sort((a,b)=>(a.r.horas ? a.r.horas*signo : Infinity) - (b.r.horas ? b.r.horas*signo : Infinity));
    }
    const cursos = visibles.filter(item => item.tipo.id===0).length;
    conteo.textContent = visibles.length
      ? `Mostrando ${numero(Math.min(cantidad, visibles.length))} de ${numero(visibles.length)} resultados · Cursos en línea en esta selección (${numero(cursos)})`
      : 'Sin coincidencias. Cambia de grupo o limpia los filtros.';
    siguientes.hidden = visibles.length <= cantidad;
    lista.innerHTML = visibles.slice(0,cantidad).map(tarjeta).join('');
  };
  const filtrar = () => {
    cantidad = lote;
    actualizar();
  };
  const cambiarVista = (/** @type {string} */ modo) => {
    vista = modo;
    elemento('agrupar').querySelectorAll('button').forEach(btn => btn.setAttribute('aria-pressed',String(btn.dataset.vista===vista)));
  };
  for (const boton of atajos) {
    boton.addEventListener('click', () => {
      aplicarTipoRecurso(formulario, boton.getAttribute('data-seleccion') || '');
      filtrar();
    });
  }
  verSeleccion.addEventListener('click', () => {
    if (!lista.childElementCount) {
      elemento('filtros').querySelector('input[type=search]')?.scrollIntoView({block:'center'});
      return;
    }
    conteo.tabIndex = -1;
    conteo.focus({preventScroll:true});
    conteo.scrollIntoView({block:'start'});
  });
  formulario.addEventListener('input', filtrar);
  formulario.addEventListener('submit', evento => evento.preventDefault());
  formulario.addEventListener('reset', () => {
    areaActiva = '';
    cambiarVista('area');
    queueMicrotask(filtrar);
  });
  formulario.addEventListener('click', evento => {
    if (!(evento.target instanceof Element)) return;
    const boton = evento.target.closest('button');
    if (!boton) return;
    // Finalizar el restablecimiento nativo antes de recalcular los grupos.
    if (boton.type === 'reset') {
      evento.preventDefault();
      formulario.reset();
      return;
    }
    const {grupo, vista:modo, herramienta, quitar} = boton.dataset;
    if (modo) cambiarVista(modo);
    else if (grupo !== undefined) {
      if (vista==='area') areaActiva = grupo;
      else formato.value = grupo;
    } else if (quitar === 'area') areaActiva = '';
    else if (quitar || herramienta) {
      const selector = formulario.elements.namedItem(quitar || 'herramienta');
      if (selector instanceof HTMLSelectElement) selector.value = herramienta || '';
      if (selector instanceof HTMLInputElement) selector.checked = false;
    } else return;
    filtrar();
    if (grupo !== undefined || herramienta) resumen.scrollIntoView({block:'start'});
  });
  siguientes.addEventListener('click', () => {
    cantidad += lote;
    actualizar();
    lista.querySelectorAll('button')[cantidad-lote]?.focus({preventScroll:true});
  });
  elemento('metadatos').addEventListener('click', () => {
    const panel = document.createElement('article');
    panel.className = 'ficha-completa';
    const campos = [
      ['Nivel', recursos.filter(r=>r.nivel && r.nivel!=='sin dato').length],
      ['Duración', recursos.filter(r=>r.horas).length],
      ['Contenidos o temas', recursos.filter(r=>r.contenidos?.length || r.Temas_Específicos).length],
      ['Resultados de aprendizaje', recursos.filter(r=>r.resultados_aprendizaje?.length).length],
      ['Herramientas', recursos.filter(r=>r.herramientas?.length).length],
      ['Requisitos', recursos.filter(r=>r.requisitos).length]
    ];
    panel.innerHTML = `<h2>Qué sabemos de los ${recursos.length} recursos</h2>
      <p>Cada recurso se cuenta una vez en su área principal y una vez en su formato. Las áreas reúnen nombres equivalentes registrados durante la búsqueda. Las tareas laborales son etiquetas y pueden repetirse en varias áreas.</p>
      <p>Los cursos en línea son una parte del inventario. Las rutas, los módulos y los materiales también pueden enseñar IA. Cuando la descripción del formato empieza por «ruta», el registro aparece en rutas de aprendizaje. Las demás unidades interactivas se agrupan en módulos y actividades.</p>
      <h3>Recursos con información disponible</h3>
      <dl>${campos.map(([nombre,total])=>`<div><dt>${nombre}</dt><dd>${total} de ${recursos.length}</dd></div>`).join('')}</dl>
      <p>El nivel, el certificado, el acceso al contenido y el costo de las herramientas de práctica se registran por separado. Cuando falta la duración, el recurso queda fuera de los rangos horarios.</p>
      <p>Los registros sobre protección de datos se agrupan con seguridad y privacidad. Las habilidades de ventas y mercadeo sin IA se agrupan con habilidades para el trabajo. El indicador «Enseña IA» se toma de la clasificación de cada recurso.</p>
      <p>En ${recursos.filter(r=>r.verificacion==='catalogo').length} registros, la información proviene del listado del proveedor. Cada institución confirma las condiciones vigentes al inscribirse.</p>`;
    mostrar('Metadatos y criterios de agrupación',panel);
  });
  filtrar();
}
