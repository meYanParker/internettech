// ==========================================================
// ПР 3. Регистрация и вход, профиль пользователя, заявки.
//
// Работает поверх api.js. Формы проверяют данные у поля
// (как в ПР 2), а окончательную проверку выполняет сервер.
// ==========================================================

// ----------------------------------------------------------
// Общие помощники
// ----------------------------------------------------------

// Показ/сброс ошибки у поля формы.
//
// Раньше эти две функции жили только в script.js, а login.html и profile.html
// script.js не подключают — форма падала с ReferenceError и «молчала».
// Держим собственные версии: на страницах, где script.js есть, его одноимённые
// функции уже были объявлены раньше (script.js грузится до auth.js), поэтому
// повторное объявление через function — безопасное перекрытие.
function showFieldError(input, message) {
    if (!input) {
        return;
    }
    const errorNode = document.querySelector('[data-error-for="' + input.id + '"]');
    if (errorNode) {
        errorNode.textContent = message;
    }
    input.classList.toggle('input-invalid', Boolean(message));
    input.setAttribute('aria-invalid', message ? 'true' : 'false');
}

function clearFieldError(input) {
    showFieldError(input, '');
}

function showAuthMessage(node, text, isError) {
    if (!node) {
        return;
    }
    node.textContent = text;
    node.className = 'form-message ' + (isError ? 'form-message-error' : 'form-message-success');
}

// Обновляет шапку: ссылку «Вход» или «Профиль / Выйти».
function renderAuthNav() {
    const container = document.getElementById('auth-nav-slot');
    if (!container) {
        return;
    }

    container.hidden = false;

    const user = getStoredUser();
    container.innerHTML = '';

    if (user) {
        const profileLink = document.createElement('li');
        profileLink.innerHTML = '<a href="profile.html">' + user.username + '</a>';
        container.appendChild(profileLink);

        const logoutItem = document.createElement('li');
        const logoutButton = document.createElement('button');
        logoutButton.type = 'button';
        logoutButton.className = 'link-button';
        logoutButton.textContent = 'Выйти';
        logoutButton.addEventListener('click', function () {
            clearSession();
            window.location.href = 'index.html';
        });
        logoutItem.appendChild(logoutButton);
        container.appendChild(logoutItem);
    } else {
        const loginItem = document.createElement('li');
        loginItem.innerHTML = '<a href="login.html">Вход</a>';
        container.appendChild(loginItem);
    }
}

// ----------------------------------------------------------
// Страница входа и регистрации
// ----------------------------------------------------------

function switchAuthTab(tab) {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const loginTab = document.getElementById('tab-login');
    const registerTab = document.getElementById('tab-register');

    const isLogin = tab === 'login';
    if (loginForm) {
        loginForm.hidden = !isLogin;
    }
    if (registerForm) {
        registerForm.hidden = isLogin;
    }
    if (loginTab) {
        loginTab.classList.toggle('is-active', isLogin);
    }
    if (registerTab) {
        registerTab.classList.toggle('is-active', !isLogin);
    }
}

function validateLoginForm(form) {
    let isValid = true;

    const username = form.elements.username;
    if (username.value.trim().length < 1) {
        showFieldError(username, 'Введите логин или email');
        isValid = false;
    } else {
        clearFieldError(username);
    }

    const password = form.elements.password;
    if (password.value.length < 1) {
        showFieldError(password, 'Введите пароль');
        isValid = false;
    } else {
        clearFieldError(password);
    }

    return isValid;
}

function validateRegisterForm(form) {
    let isValid = true;
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    const username = form.elements.username;
    if (username.value.trim().length < 3) {
        showFieldError(username, 'Логин от 3 символов');
        isValid = false;
    } else {
        clearFieldError(username);
    }

    const email = form.elements.email;
    if (!emailPattern.test(email.value.trim())) {
        showFieldError(email, 'Введите корректный email');
        isValid = false;
    } else {
        clearFieldError(email);
    }

    const password = form.elements.password;
    if (password.value.length < 6) {
        showFieldError(password, 'Пароль не короче 6 символов');
        isValid = false;
    } else {
        clearFieldError(password);
    }

    return isValid;
}

function initLoginPage() {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    if (!loginForm || !registerForm) {
        return;
    }

    const statusNode = document.getElementById('auth-status');
    const loginTab = document.getElementById('tab-login');
    const registerTab = document.getElementById('tab-register');

    if (loginTab) {
        loginTab.addEventListener('click', function () { switchAuthTab('login'); });
    }
    if (registerTab) {
        registerTab.addEventListener('click', function () { switchAuthTab('register'); });
    }

    // Уже вошёл — сразу отправляем в профиль.
    if (getToken()) {
        window.location.href = 'profile.html';
        return;
    }

    loginForm.addEventListener('submit', function (event) {
        event.preventDefault();
        if (!validateLoginForm(loginForm)) {
            showAuthMessage(statusNode, 'Исправьте ошибки в форме.', true);
            return;
        }

        showAuthMessage(statusNode, 'Проверяем данные…', false);

        loginUser(loginForm.elements.username.value.trim(), loginForm.elements.password.value)
            .then(function (data) {
                saveSession(data.token, data.user);
                window.location.href = 'profile.html';
            })
            .catch(function (error) {
                showAuthMessage(statusNode, error.message, true);
            });
    });

    registerForm.addEventListener('submit', function (event) {
        event.preventDefault();
        if (!validateRegisterForm(registerForm)) {
            showAuthMessage(statusNode, 'Исправьте ошибки в форме.', true);
            return;
        }

        showAuthMessage(statusNode, 'Создаём аккаунт…', false);

        registerUser(
            registerForm.elements.username.value.trim(),
            registerForm.elements.email.value.trim(),
            registerForm.elements.password.value
        )
            .then(function (data) {
                saveSession(data.token, data.user);
                window.location.href = 'profile.html';
            })
            .catch(function (error) {
                showAuthMessage(statusNode, error.message, true);
            });
    });
}

// ----------------------------------------------------------
// Страница профиля: профиль + свои заявки
// ----------------------------------------------------------

function renderOrders(orders) {
    const container = document.getElementById('orders-list');
    if (!container) {
        return;
    }

    container.innerHTML = '';

    if (!orders || orders.length === 0) {
        const empty = document.createElement('p');
        empty.className = 'catalog-empty';
        empty.innerHTML = 'Заявок пока нет. Выберите машину в <a href="catalog.html">каталоге</a> и нажмите «Оставить заявку».';
        container.appendChild(empty);
        return;
    }

    const table = document.createElement('table');
    table.className = 'specs-table orders-table';
    table.innerHTML =
        '<thead><tr>' +
        '<th scope="col">Автомобиль</th>' +
        '<th scope="col">Цена</th>' +
        '<th scope="col">Комментарий</th>' +
        '<th scope="col">Статус</th>' +
        '<th scope="col">Дата</th>' +
        '</tr></thead>';

    const body = document.createElement('tbody');
    orders.forEach(function (order) {
        const row = document.createElement('tr');
        const car = order.car || {};
        row.innerHTML =
            '<td><a href="car.html?id=' + order.car_id + '">' +
            (car.brand || '') + ' ' + (car.model || '') + '</a></td>' +
            '<td>' + formatPrice(car.price || 0) + '</td>' +
            '<td>' + (order.comment || '—') + '</td>' +
            '<td>' + order.status + '</td>' +
            '<td>' + order.created_at + '</td>';
        body.appendChild(row);
    });

    table.appendChild(body);
    container.appendChild(table);
}

function initProfilePage() {
    const profileRoot = document.getElementById('profile-root');
    if (!profileRoot) {
        return;
    }

    if (!getToken()) {
        profileRoot.innerHTML =
            '<p class="catalog-empty">Чтобы открыть профиль, нужно войти. ' +
            '<a href="login.html">Войти или зарегистрироваться</a>.</p>';
        return;
    }

    fetchProfile()
        .then(function (user) {
            saveSession(getToken(), user);
            renderAuthNav();

            const nameNode = document.getElementById('profile-username');
            const emailNode = document.getElementById('profile-email');
            const dateNode = document.getElementById('profile-created');

            if (nameNode) {
                nameNode.textContent = user.username;
            }
            if (emailNode) {
                emailNode.textContent = user.email;
            }
            if (dateNode) {
                dateNode.textContent = user.created_at;
            }

            return fetchMyOrders();
        })
        .then(function (data) {
            renderOrders(data.orders);
        })
        .catch(function (error) {
            // Просроченный или чужой токен — чистим сессию и просим войти снова.
            if (error.status === 401) {
                clearSession();
            }
            profileRoot.innerHTML =
                '<p class="catalog-empty">' + error.message + '. ' +
                '<a href="login.html">Войти</a></p>';
        });
}

// ----------------------------------------------------------
// Заявка на автомобиль со страницы car.html
// ----------------------------------------------------------

function initOrderForm() {
    const form = document.getElementById('order-form');
    if (!form) {
        return;
    }

    const statusNode = document.getElementById('order-status');

    form.addEventListener('submit', function (event) {
        event.preventDefault();

        if (!getToken()) {
            showAuthMessage(statusNode, 'Сначала войдите в аккаунт.', true);
            return;
        }

        const carId = Number(form.elements.carId.value);

        createOrder(carId, form.elements.comment.value.trim())
            .then(function (order) {
                showAuthMessage(
                    statusNode,
                    'Заявка №' + order.id + ' принята. Она видна в профиле.',
                    false
                );
                form.elements.comment.value = '';
            })
            .catch(function (error) {
                showAuthMessage(statusNode, error.message, true);
            });
    });
}

// ----------------------------------------------------------
// Инициализация страниц авторизации
// ----------------------------------------------------------

document.addEventListener('DOMContentLoaded', function () {
    renderAuthNav();
    initLoginPage();
    initProfilePage();
    initOrderForm();
});
