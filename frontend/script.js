// CONFIGURA AQUÍ la URL de tu API desplegada (Render / Railway / etc.)
const API_BASE_URL = 'https://tu-api.onrender.com';

// Estado del token JWT
let token = localStorage.getItem('jwt_token') || '';

// Referencias a elementos del DOM
const loginForm = document.getElementById('login-form');
const loginMsg = document.getElementById('login-msg');
const tokenDisplay = document.getElementById('token-display');
const tokenValue = document.getElementById('token-value');
const logoutBtn = document.getElementById('logout-btn');
const crudSection = document.getElementById('crud-section');
const authSection = document.getElementById('auth-section');

// -------- LOGIN --------
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;

    try {
        const res = await fetch(`${API_BASE_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        if (!res.ok) throw new Error('Credenciales inválidas');

        const data = await res.json();
        token = data.token;
        localStorage.setItem('jwt_token', token);
        tokenValue.textContent = token;

        loginMsg.innerHTML = '<div class="msg success">Sesión iniciada correctamente.</div>';
        loginForm.reset();

        tokenDisplay.style.display = 'block';
        crudSection.style.display = 'block';
        authSection.querySelector('h2').textContent = 'Sesión activa';
    } catch (err) {
        loginMsg.innerHTML = `<div class="msg error">${err.message}</div>`;
    }
});

// -------- LOGOUT --------
logoutBtn.addEventListener('click', () => {
    token = '';
    localStorage.removeItem('jwt_token');
    tokenDisplay.style.display = 'none';
    crudSection.style.display = 'none';
    authSection.querySelector('h2').textContent = 'Iniciar sesión';
    loginMsg.innerHTML = '<div class="msg success">Sesión cerrada.</div>';
});

// -------- HEADERS CON AUTH --------
function authHeaders() {
    return {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': 'Bearer ' + token } : {})
    };
}

// -------- LISTAR PELÍCULAS --------
document.getElementById('list-btn').addEventListener('click', async () => {
    try {
        const res = await fetch(`${API_BASE_URL}/movies`, {
            headers: authHeaders()
        });
        if (!res.ok) throw new Error('Error al listar películas');
        const movies = await res.json();
        renderMovies(movies, document.getElementById('movies-list'));
    } catch (err) {
        document.getElementById('movies-list').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});

function renderMovies(movies, container) {
    if (!movies || movies.length === 0) {
        container.innerHTML = '<p>No se encontraron películas.</p>';
        return;
    }
    container.innerHTML = movies.map(m => `
        <div class="movie-item">
            <div class="movie-info">
                <strong>${m.title}</strong><br>
                ${m.overview}<br>
                <small>ID: ${m.id} | Año: ${m.year} | Calificación: ${m.rating} | Categoría: ${m.category}</small>
            </div>
        </div>
    `).join('');
}

// -------- CREAR PELÍCULA --------
document.getElementById('create-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const movie = {
        title: document.getElementById('create-title').value,
        overview: document.getElementById('create-overview').value,
        year: parseInt(document.getElementById('create-year').value),
        rating: parseFloat(document.getElementById('create-rating').value),
        category: document.getElementById('create-category').value
    };

    try {
        const res = await fetch(`${API_BASE_URL}/movies`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(movie)
        });
        if (!res.ok) throw new Error('No se pudo crear la película');
        const data = await res.json();
        document.getElementById('create-msg').innerHTML =
            `<div class="msg success">${data.message}</div>`;
        document.getElementById('create-form').reset();
    } catch (err) {
        document.getElementById('create-msg').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});

// -------- CONSULTAR POR ID --------
document.getElementById('get-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('get-id').value;

    try {
        const res = await fetch(`${API_BASE_URL}/movies/${id}`, {
            headers: authHeaders()
        });
        if (!res.ok) throw new Error('Película no encontrada');
        const movie = await res.json();
        document.getElementById('get-result').innerHTML = `
            <div class="movie-item">
                <div class="movie-info">
                    <strong>${movie.title}</strong><br>
                    ${movie.overview}<br>
                    <small>ID: ${movie.id} | Año: ${movie.year} | Calificación: ${movie.rating} | Categoría: ${movie.category}</small>
                </div>
            </div>
        `;
    } catch (err) {
        document.getElementById('get-result').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});

// -------- FILTRAR POR CATEGORÍA --------
document.getElementById('category-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const category = document.getElementById('category-name').value;

    try {
        const res = await fetch(`${API_BASE_URL}/movies/?category=${encodeURIComponent(category)}`, {
            headers: authHeaders()
        });
        if (!res.ok) throw new Error('Error al filtrar');
        const movies = await res.json();
        renderMovies(movies, document.getElementById('category-result'));
    } catch (err) {
        document.getElementById('category-result').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});

// -------- ACTUALIZAR PELÍCULA --------
document.getElementById('update-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('update-id').value;
    const movie = {
        id: parseInt(id),
        title: document.getElementById('update-title').value,
        overview: document.getElementById('update-overview').value,
        year: parseInt(document.getElementById('update-year').value),
        rating: parseFloat(document.getElementById('update-rating').value),
        category: document.getElementById('update-category').value
    };

    try {
        const res = await fetch(`${API_BASE_URL}/movies/${id}`, {
            method: 'PUT',
            headers: authHeaders(),
            body: JSON.stringify(movie)
        });
        if (!res.ok) throw new Error('No se pudo actualizar');
        const data = await res.json();
        document.getElementById('update-msg').innerHTML =
            `<div class="msg success">${data.message}</div>`;
        document.getElementById('update-form').reset();
    } catch (err) {
        document.getElementById('update-msg').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});

// -------- ELIMINAR PELÍCULA --------
document.getElementById('delete-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('delete-id').value;

    if (!confirm('¿Estás seguro de eliminar esta película?')) return;

    try {
        const res = await fetch(`${API_BASE_URL}/movies/${id}`, {
            method: 'DELETE',
            headers: authHeaders()
        });
        if (!res.ok) throw new Error('No se pudo eliminar');
        const data = await res.json();
        document.getElementById('delete-msg').innerHTML =
            `<div class="msg success">${data.message}</div>`;
        document.getElementById('delete-form').reset();
    } catch (err) {
        document.getElementById('delete-msg').innerHTML =
            `<div class="msg error">${err.message}</div>`;
    }
});
