document.addEventListener('DOMContentLoaded', function () {
    const formulario = document.getElementById('form-consulta');
    if (!formulario) {
        return;
    }

    const reglas = {
        nombre: {
            requerido: true,
            minimo: 2,
            mensajeRequerido: 'Ingresa tu nombre.',
            mensajeMinimo: 'El nombre debe tener al menos 2 caracteres.'
        },
        email: {
            requerido: true,
            email: true,
            mensajeRequerido: 'Ingresa tu correo electronico.',
            mensajeEmail: 'Ingresa un correo electronico valido.'
        },
        categoria: {
            requerido: true,
            mensajeRequerido: 'Selecciona una categoria.'
        },
        mensaje: {
            requerido: true,
            minimo: 10,
            maximo: 2000,
            mensajeRequerido: 'Escribe tu mensaje.',
            mensajeMinimo: 'El mensaje debe tener al menos 10 caracteres.',
            mensajeMaximo: 'El mensaje no puede superar los 2000 caracteres.'
        }
    };

    const emailValido = function (valor) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(valor);
    };

    const obtenerError = function (nombre) {
        return document.getElementById('error-id_' + nombre);
    };

    const marcarCampo = function (campo, invalido) {
        campo.setAttribute('aria-invalid', invalido ? 'true' : 'false');
        const contenedor = campo.closest('.campo');
        if (contenedor) {
            contenedor.classList.toggle('campo-invalido', invalido);
        }
    };

    const mostrarError = function (campo, texto) {
        const error = obtenerError(campo.name);
        if (error) {
            error.textContent = texto;
            error.classList.add('alerta', 'alerta-error', 'alerta-compacta');
        }
        marcarCampo(campo, true);
    };

    const limpiarError = function (campo) {
        const error = obtenerError(campo.name);
        if (error) {
            error.textContent = '';
        }
        marcarCampo(campo, false);
    };

    const validarCampo = function (campo) {
        const regla = reglas[campo.name];
        if (!regla) {
            return true;
        }

        const valor = campo.value.trim();

        if (regla.requerido && !valor) {
            mostrarError(campo, regla.mensajeRequerido);
            return false;
        }

        if (regla.email && valor && !emailValido(valor)) {
            mostrarError(campo, regla.mensajeEmail);
            return false;
        }

        if (regla.minimo && valor.length < regla.minimo) {
            mostrarError(campo, regla.mensajeMinimo);
            return false;
        }

        if (regla.maximo && valor.length > regla.maximo) {
            mostrarError(campo, regla.mensajeMaximo);
            return false;
        }

        limpiarError(campo);
        return true;
    };

    const campos = Object.keys(reglas)
        .map(function (nombre) {
            return formulario.elements[nombre];
        })
        .filter(function (campo) {
            return campo !== undefined && campo !== null;
        });

    campos.forEach(function (campo) {
        campo.addEventListener('blur', function () {
            validarCampo(campo);
        });
        campo.addEventListener('input', function () {
            if (obtenerError(campo.name) && obtenerError(campo.name).textContent) {
                validarCampo(campo);
            }
        });
        campo.addEventListener('change', function () {
            validarCampo(campo);
        });
    });

    formulario.addEventListener('submit', function (event) {
        let primerInvalido = null;

        campos.forEach(function (campo) {
            const valido = validarCampo(campo);
            if (!valido && primerInvalido === null) {
                primerInvalido = campo;
            }
        });

        if (primerInvalido) {
            event.preventDefault();
            primerInvalido.focus();
        }
    });
});
