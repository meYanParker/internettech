// ==========================================================
// ПР 3. Обмен данными с собственным сервером (FastAPI).
//
// Страницы открываются тем же сервером, поэтому адрес API
// относительный: /api/... . Токен доступа хранится в localStorage
// и отправляется в заголовке Authorization: Bearer <token>.
// ==========================================================

const API_BASE = '/api';
const TOKEN_KEY = 'chetskiy-drom-token';
const USER_KEY = 'chetskiy-drom-user';

// ----------------------------------------------------------
// Токен и текущий пользователь
// ----------------------------------------------------------

function getToken() {
    return localStorage.getItem(TOKEN_KEY) || '';
}

function getStoredUser() {
    try {
        const raw = localStorage.getItem(USER_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch (error) {
        return null;
    }
}

function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
}

// ----------------------------------------------------------
// Обёртка над fetch
// ----------------------------------------------------------

// Разбирает ответ сервера: при ошибке достаёт понятный текст из detail.
async function readResponse(response) {
    let body = null;
    try {
        body = await response.json();
    } catch (error) {
        body = null;
    }

    if (!response.ok) {
        const detail = body && body.detail;
        let message = 'Ошибка сервера (' + response.status + ')';

        if (typeof detail === 'string') {
            message = detail;
        } else if (Array.isArray(detail) && detail.length > 0) {
            // FastAPI шлёт 422 списком ошибок валидации.
            message = detail.map(function (item) {
                return item.msg;
            }).join('; ');
        }

        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return body;
}

async function apiRequest(path, options) {
    const settings = options || {};
    const headers = Object.assign({}, settings.headers || {});
    const token = getToken();

    if (token) {
        headers.Authorization = 'Bearer ' + token;
    }
    if (settings.body !== undefined) {
        headers['Content-Type'] = 'application/json';
    }

    const response = await fetch(API_BASE + path, {
        method: settings.method || 'GET',
        headers: headers,
        body: settings.body !== undefined ? JSON.stringify(settings.body) : undefined
    });

    return readResponse(response);
}

// ----------------------------------------------------------
// Обработчики API
// ----------------------------------------------------------

function fetchCars() {
    return apiRequest('/cars');
}

function fetchCar(carId) {
    return apiRequest('/cars/' + carId);
}

function registerUser(username, email, password) {
    return apiRequest('/register', {
        method: 'POST',
        body: { username: username, email: email, password: password }
    });
}

function loginUser(username, password) {
    return apiRequest('/login', {
        method: 'POST',
        body: { username: username, password: password }
    });
}

function fetchProfile() {
    return apiRequest('/me');
}

function fetchMyOrders() {
    return apiRequest('/orders/my');
}

function createOrder(carId, comment) {
    return apiRequest('/orders', {
        method: 'POST',
        body: { car_id: carId, comment: comment || '' }
    });
}

// pravka: отмена своей открытой заявки
function cancelOrder(orderId) { // pravka
    return apiRequest('/orders/' + orderId + '/cancel', { method: 'POST' }); // pravka
} // pravka

// pravka: выход — сервер помечает текущий токен отозванным
function logoutUser() { // pravka
    return apiRequest('/logout', { method: 'POST' }); // pravka
} // pravka

// pravka: отправка сообщения из формы контактов на сервер
function sendContactMessage(name, phone, message) { // pravka
    return apiRequest('/contacts', { // pravka
        method: 'POST', // pravka
        body: { name: name, phone: phone, message: message } // pravka
    }); // pravka
} // pravka
