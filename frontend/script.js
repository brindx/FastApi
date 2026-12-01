const API_BASE_URL = window.location.origin;

let token = localStorage.getItem('jwt_token') || '';

const loginForm = document.getElementById('login-form');
const loginMsg = document.getElementById('login-msg');
const tokenDisplay = document.getElementById('token-display');
const tokenValue = document.getElementById('token-value');
const logoutBtn = document.getElementById('logout-btn');
const crudSection = document.getElementById('crud-section');
const authSection = document.getElementById('auth-section');

function authHeaders() {
    return {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {})
    };
}

function setMessage(container, message, type) {
    container.replaceChildren();
    const element = document.createElement('div');
    element.className = `msg ${type}`;
    element.textContent = message;
    container.append(element);
}

async function apiRequest(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers: {
            ...authHeaders(),
            ...(options.headers || {})
        }
    });
    const result = await response.json().catch(() => null);

    if (!response.ok) {
        const detail = result && result.detail;
        const message = Array.isArray(detail)
            ? detail.map((item) => item.msg).join('; ')
            : detail || `La solicitud falló (HTTP ${response.status}).`;
        throw new Error(message);
    }

    return result;
}

function renderMovies(movies, container) {
    container.replaceChildren();
    if (!movies || movies.length === 0) {
        const empty = document.createElement('p');
        empty.textContent = 'No se encontraron películas.';
        container.append(empty);
        return;
    }

    for (const movie of movies) {
        const item = document.createElement('article');
        item.className = 'movie-item';
        const info = document.createElement('div');
        info.className = 'movie-info';
        const title = document.createElement('strong');
        title.textContent = movie.title;
        const description = document.createElement('p');
        description.textContent = movie.overview;
        const metadata = document.createElement('small');
        metadata.textContent =
            `ID: ${movie.id} | Año: ${movie.year} | Calificación: ${movie.rating} | Categoría: ${movie.category}`;
        info.append(title, description, metadata);
        item.append(info);
        container.append(item);
    }
}

function showMovie(movie, container) {
    if (!movie || Array.isArray(movie)) {
        setMessage(container, 'No se encontró la película.', 'error');
        return;
    }
    renderMovies([movie], container);
}

async function loadMovies() {
    const container = document.getElementById('movies-list');
    try {
        const movies = await apiRequest('/movies');
        renderMovies(movies, container);
    } catch (error) {
        setMessage(container, error.message, 'error');
    }
}

function readMovieForm(prefix) {
    return {
        title: document.getElementById(`${prefix}-title`).value,
        overview: document.getElementById(`${prefix}-overview`).value,
        year: Number.parseInt(
            document.getElementById(`${prefix}-year`).value,
            10
        ),
        rating: Number.parseFloat(
            document.getElementById(`${prefix}-rating`).value
        ),
        category: document.getElementById(`${prefix}-category`).value
    };
}

function activateSession() {
    tokenValue.textContent = 'JWT activo (guardado en este navegador)';
    tokenDisplay.style.display = 'block';
    crudSection.style.display = 'block';
    authSection.querySelector('h2').textContent = 'Sesión activa';
    loginForm.style.display = 'none';
    loadMovies();
}

loginForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const credentials = {
        email: document.getElementById('login-email').value,
        password: document.getElementById('login-password').value
    };

    try {
        const data = await apiRequest('/login', {
            method: 'POST',
            body: JSON.stringify(credentials)
        });
        token = data.token;
        localStorage.setItem('jwt_token', token);
        loginForm.reset();
        loginMsg.replaceChildren();
        activateSession();
    } catch (error) {
        setMessage(loginMsg, error.message, 'error');
    }
});

logoutBtn.addEventListener('click', () => {
    token = '';
    localStorage.removeItem('jwt_token');
    tokenDisplay.style.display = 'none';
    crudSection.style.display = 'none';
    loginForm.style.display = '';
    authSection.querySelector('h2').textContent = 'Iniciar sesión';
    setMessage(loginMsg, 'Sesión cerrada.', 'success');
});

document.getElementById('list-btn').addEventListener('click', loadMovies);

document.getElementById('create-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const message = document.getElementById('create-msg');
    try {
        const result = await apiRequest('/movies', {
            method: 'POST',
            body: JSON.stringify(readMovieForm('create'))
        });
        setMessage(
            message,
            `${result.message}. ID asignado: ${result.movie.id}.`,
            'success'
        );
        form.reset();
        await loadMovies();
    } catch (error) {
        setMessage(message, error.message, 'error');
    }
});

document.getElementById('get-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const id = document.getElementById('get-id').value;
    const result = document.getElementById('get-result');
    try {
        showMovie(await apiRequest(`/movies/${id}`), result);
    } catch (error) {
        setMessage(result, error.message, 'error');
    }
});

document.getElementById('category-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const category = document.getElementById('category-name').value;
    const result = document.getElementById('category-result');
    try {
        const movies = await apiRequest(
            `/movies/?category=${encodeURIComponent(category)}`
        );
        renderMovies(movies, result);
    } catch (error) {
        setMessage(result, error.message, 'error');
    }
});

document.getElementById('update-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const id = document.getElementById('update-id').value;
    const message = document.getElementById('update-msg');
    try {
        const result = await apiRequest(`/movies/${id}`, {
            method: 'PUT',
            body: JSON.stringify(readMovieForm('update'))
        });
        setMessage(message, result.message, 'success');
        form.reset();
        await loadMovies();
    } catch (error) {
        setMessage(message, error.message, 'error');
    }
});

document.getElementById('delete-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const id = document.getElementById('delete-id').value;
    const message = document.getElementById('delete-msg');
    if (!window.confirm('¿Estás seguro de eliminar esta película?')) return;

    try {
        const result = await apiRequest(`/movies/${id}`, {
            method: 'DELETE'
        });
        setMessage(message, result.message, 'success');
        form.reset();
        await loadMovies();
    } catch (error) {
        setMessage(message, error.message, 'error');
    }
});

if (token) activateSession();
