// @ts-check
/**
 * @typedef {{Título:string, Institución:string, URL:string, nivel:string,
 * temas_demanda:string[], Temas_Específicos:string, tipo:string,
 * usa_ia:boolean, pago_para_practicar:boolean, verificacion?:string}} Recurso
 */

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

/** @param {Recurso[]} recursos */
function prepararExplorador(recursos) {
  const formulario = document.querySelector('#filtros');
  const temas = document.querySelector('#filtro-tema');
  const formatos = document.querySelector('#formato');
  const niveles = document.querySelector('#filtro-nivel');
  const siguientes = document.querySelector('#mostrar-mas');
  const lista = document.querySelector('#resultados');
  const conteo = document.querySelector('#conteo');
  if (!(formulario instanceof HTMLFormElement && temas instanceof HTMLSelectElement &&
        niveles instanceof HTMLSelectElement && formatos instanceof HTMLSelectElement && siguientes instanceof HTMLButtonElement &&
        lista && conteo)) return;

  for (const tema of [...new Set(recursos.flatMap(r => r.temas_demanda))].sort()) {
    temas.add(new Option(tema.charAt(0).toUpperCase() + tema.slice(1), tema));
  }
  for (const formato of [...new Set(recursos.map(r => r.tipo))].sort()) {
    formatos.add(new Option(formato, formato));
  }
  for (const nivel of new Set(recursos.map(r => r.nivel))) {
    niveles.add(new Option(nivel.charAt(0).toUpperCase() + nivel.slice(1), nivel));
  }

  const indice = recursos.map((recurso, posicion) => ({
    recurso, posicion,
    texto: normalizarTexto([recurso.Título, recurso.Institución, recurso.Temas_Específicos,
                            ...recurso.temas_demanda].join(' '))
  }));
  let cantidad = 6;

  const actualizar = () => {
    const filtros = new FormData(formulario);
    const palabras = normalizarTexto(String(filtros.get('buscar'))).split(/\s+/);
    const visibles = indice.filter(({recurso, texto}) =>
      palabras.every(palabra => texto.includes(palabra)) &&
      (!temas.value || coincideTema(recurso, temas.value)) &&
      (!formatos.value || recurso.tipo === formatos.value) &&
      (!niveles.value || recurso.nivel === niveles.value) &&
      (!filtros.has('gratis') || !recurso.pago_para_practicar) &&
      (!filtros.has('ia') || recurso.usa_ia)
    );
    lista.replaceChildren();
    const cursos = visibles.filter(item => item.recurso.tipo === 'Curso en línea').length;
    conteo.textContent = visibles.length
      ? `Mostrando ${Math.min(cantidad, visibles.length)} de ${visibles.length} resultados · Cursos en línea en esta selección (${cursos})`
      : 'Sin coincidencias. Prueba otro tema o limpia los filtros.';
    siguientes.hidden = visibles.length <= cantidad;
    for (const {recurso, posicion} of visibles.slice(0, cantidad)) {
      const ficha = document.createElement('article');
      const enlace = document.createElement('button');
      const tipo = document.createElement('small');
      const institucion = document.createElement('p');
      const costo = document.createElement('span');
      enlace.textContent = recurso.Título;
      enlace.type = 'button';
      enlace.dataset.ficha = String(posicion);
      enlace.setAttribute('aria-haspopup', 'dialog');
      enlace.setAttribute('aria-label', 'Ver ficha de ' + recurso.Título);
      tipo.textContent = recurso.nivel + ' · ' + recurso.tipo;
      institucion.textContent = recurso.Institución;
      costo.textContent = recurso.pago_para_practicar
        ? 'Práctica con licencia de pago' : 'Práctica sin herramienta de pago';
      const contenido = document.createElement('p');
      contenido.textContent = recurso.Temas_Específicos;
      contenido.className = 'resumen-ficha';
      const etiqueta = document.createElement('small');
      etiqueta.textContent = recurso.usa_ia ? 'Enseña IA' : 'Formación complementaria';
      etiqueta.className = 'uso-ia';
      ficha.append(etiqueta, tipo, enlace, institucion, contenido, costo);
      if (recurso.verificacion === 'catalogo') {
        const procedencia = document.createElement('small');
        procedencia.textContent = 'Información tomada de la ficha del catálogo';
        ficha.append(procedencia);
      }
      lista.append(ficha);
    }
  }

  function filtrar() {
    cantidad = 6;
    actualizar();
  }
  formulario.addEventListener('input', filtrar);
  formulario.addEventListener('submit', evento => evento.preventDefault());
  formulario.addEventListener('reset', () => queueMicrotask(filtrar));
  siguientes.addEventListener('click', () => {
    cantidad += 6;
    actualizar();
    lista.querySelectorAll('button')[cantidad - 6]?.focus({preventScroll:true});
  });
  filtrar();
}
