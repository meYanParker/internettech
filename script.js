// пр 2

const COMPARE_KEY = 'chetskiy-drom-compare';
const MAX_COMPARE_ITEMS = 3; // pravka
const CBR_URL = 'https://www.cbr-xml-daily.ru/daily_json.js';

// ПР 3: каталог больше не берётся из data.js — его отдаёт собственный сервер.
// Массив заполняется в loadCarsFromServer(), после чего страницы перерисовываются.
let cars = [];

// Курс доллара ЦБ РФ. Пока не загружен — null, цены показываем только в рублях.
let usdRate = null;

// ==========================================================
// Утилиты
// ==========================================================

function formatNumber(value) {
    return Math.round(value).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
}

function getCompareIds() {
    try {
        const raw = localStorage.getItem(COMPARE_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed.map(Number) : [];
    } catch (error) {
        return [];
    }
}

function saveCompareIds(ids) {
    localStorage.setItem(COMPARE_KEY, JSON.stringify(ids));
    updateCompareCounter();
}

function isInCompare(id) {
    return getCompareIds().indexOf(Number(id)) !== -1;
}

function updateCompareCounter() {
    const counters = document.querySelectorAll('[data-compare-count]');
    const count = getCompareIds().length;
    counters.forEach(function (node) {
        node.textContent = String(count);
    });
}

// showFieldError/clearFieldError объявлены в auth.js — единственный источник
// истины для всех страниц. script.js всегда подключается после auth.js.


// ==========================================================
// Отрисовка карточек
// ==========================================================

function createCarCard(car) {
    const article = document.createElement('article');
    article.className = 'car-card';
    article.dataset.carId = String(car.id);

    const inCompare = isInCompare(car.id);
    let usdText = '';
    if (usdRate) {
        usdText = '<p class="price-usd">≈ $' + formatNumber(car.price / usdRate) + '</p>';
    }

    article.innerHTML =
        '<img src="' + car.image + '" alt="' + car.brand + ' ' + car.model + '">' +
        '<h3>' + car.brand + ' ' + car.model + '</h3>' +
        '<p class="car-meta">' + car.year + ' г. · ' + formatNumber(car.mileage) + ' км · ' + car.power + ' л.с.</p>' +
        '<p class="price">' + formatPrice(car.price) + '</p>' +
        usdText +
        '<div class="card-actions">' +
        '<a class="btn" href="car.html?id=' + car.id + '">Подробнее</a>' +
        '<button type="button" class="btn btn-outline btn-compare' + (inCompare ? ' is-active' : '') + '" data-compare-id="' + car.id + '">' +
        (inCompare ? 'В сравнении' : 'В сравнение') +
        '</button>' +
        '</div>';

    return article;
}

function renderCarCards(container, cars) {
    if (!container) {
        return;
    }

    container.innerHTML = '';

    if (cars.length === 0) {
        const empty = document.createElement('p');
        empty.className = 'catalog-empty';
        empty.textContent = 'По вашему запросу ничего не найдено. Попробуйте изменить фильтры.';
        container.appendChild(empty);
        return;
    }

    cars.forEach(function (car) {
        container.appendChild(createCarCard(car));
    });
}

// ----------------------------------------------------------
// Кнопка «В сравнение» (карточки на главной и в каталоге).
//
// Раньше обработчика клика не было вообще: кнопки рисовались с
// data-compare-id, но нажатие ничего не записывало в localStorage —
// поэтому на compare.html всегда было «пусто». Навешиваем один
// делегированный обработчик на document: он работает и для карточек,
// которые перерисовываются после каждой загрузки/фильтрации.
// ----------------------------------------------------------

function toggleCompare(id) {
    const carId = Number(id);
    if (!Number.isFinite(carId)) {
        return;
    }

    const ids = getCompareIds();
    const index = ids.indexOf(carId);

    if (index === -1) {
        // pravka: не больше MAX_COMPARE_ITEMS автомобилей в сравнении
        if (ids.length >= MAX_COMPARE_ITEMS) { // pravka
            alert('В сравнение можно добавить максимум 3 автомобиля.'); // pravka
            return; // pravka
        } // pravka
        ids.push(carId);
    } else {
        ids.splice(index, 1); // pravka
    }

    saveCompareIds(ids);
}

function refreshCompareButtons() {
    document.querySelectorAll('[data-compare-id]').forEach(function (button) {
        const id = button.dataset.compareId;
        if (!id) {
            return;
        }
        const active = isInCompare(id);

        if (button.classList.contains('btn-compare')) {
            // Кнопка в карточке каталога/главной.
            button.textContent = active ? 'В сравнении' : 'В сравнение';
        } else {
            // Кнопка на странице автомобиля.
            button.textContent = active ? 'Убрать из сравнения' : 'Добавить к сравнению';
        }
        button.classList.toggle('is-active', active);
    });
}

function initCompareButtons() {
    document.addEventListener('click', function (event) {
        const button = event.target.closest('[data-compare-id]');
        if (!button || !button.dataset.compareId) {
            return;
        }

        toggleCompare(button.dataset.compareId);
        refreshCompareButtons();

        // На странице сравнения — сразу обновляем таблицу.
        renderCompareTable();
    });
}

function renderPopularCars() {
    const container = document.getElementById('popular-cars');
    if (!container) {
        return;
    }
    // pravka: популярные модели берём по признаку is_popular, а не по первым 6
    const popularCars = cars.filter(function (car) { // pravka
        return Boolean(car.is_popular); // pravka
    }); // pravka
    if (popularCars.length === 0) { // pravka
        container.innerHTML = ''; // pravka
        const empty = document.createElement('p'); // pravka
        empty.className = 'catalog-empty'; // pravka
        empty.textContent = 'Популярные модели пока не отмечены.'; // pravka
        container.appendChild(empty); // pravka
        return; // pravka
    } // pravka
    renderCarCards(container, popularCars); // pravka
}

// ==========================================================
// Каталог: фильтрация и сортировка
// ==========================================================

function readNumber(input) {
    if (!input || input.value.trim() === '') {
        return null;
    }
    const value = Number(input.value);
    return Number.isFinite(value) ? value : null;
}

function readCatalogFilters(form) {
    return {
        brand: form.elements.brand.value.trim(),
        priceMin: readNumber(form.elements.priceMin),
        priceMax: readNumber(form.elements.priceMax),
        yearMin: readNumber(form.elements.yearMin),
        yearMax: readNumber(form.elements.yearMax),
        mileageMax: readNumber(form.elements.mileageMax)
    };
}

function filterCars(cars, filters) {
    // pravka: проверяем, что минимум не больше максимума — диапазон задан неверно
    if (filters.priceMin !== null && filters.priceMin !== undefined && // pravka
        filters.priceMax !== null && filters.priceMax !== undefined && // pravka
        filters.priceMin > filters.priceMax) { // pravka
        return null; // pravka
    } // pravka
    if (filters.yearMin !== null && filters.yearMin !== undefined && // pravka
        filters.yearMax !== null && filters.yearMax !== undefined && // pravka
        filters.yearMin > filters.yearMax) { // pravka
        return null; // pravka
    } // pravka
    return cars.filter(function (car) {
        if (filters.brand && car.brand.toLowerCase().indexOf(filters.brand.toLowerCase()) === -1) {
            return false;
        }
        if (filters.priceMin !== null && car.price < filters.priceMin) {
            return false;
        }
        if (filters.priceMax !== null && car.price > filters.priceMax) {
            return false;
        }
        if (filters.yearMin !== null && car.year < filters.yearMin) {
            return false;
        }
        if (filters.yearMax !== null && car.year > filters.yearMax) {
            return false;
        }
        if (filters.mileageMax !== null && car.mileage > filters.mileageMax) {
            return false;
        }
        return true;
    });
}

function sortCars(cars, sortKey) {
    const sorted = cars.slice();
    switch (sortKey) {
        case 'price-asc':
            sorted.sort(function (a, b) { return a.price - b.price; });
            break;
        case 'price-desc':
            sorted.sort(function (a, b) { return b.price - a.price; });
            break;
        case 'year-desc':
            sorted.sort(function (a, b) { return b.year - a.year; });
            break;
        case 'mileage-asc':
            sorted.sort(function (a, b) { return a.mileage - b.mileage; });
            break;
        default:
            break;
    }
    return sorted;
}

function renderCatalogGrid() {
    const form = document.getElementById('catalog-filter');
    const grid = document.getElementById('catalog-grid');
    const counter = document.getElementById('catalog-counter');

    if (!form || !grid) {
        return;
    }

    const sortSelect = document.getElementById('catalog-sort');
    const filteredCars = filterCars(cars, readCatalogFilters(form)); // pravka
    if (filteredCars === null) { // pravka
        // pravka: некорректный диапазон — не сортируем, а честно сообщаем об ошибке
        grid.innerHTML = '<p class="catalog-empty">Проверьте диапазон: минимум не может быть больше максимума.</p>'; // pravka
        if (counter) { // pravka
            counter.textContent = 'Найдено: 0 из ' + cars.length; // pravka
        } // pravka
        return; // pravka
    } // pravka
    const filtered = sortCars(filteredCars, sortSelect ? sortSelect.value : ''); // pravka
    renderCarCards(grid, filtered);

    if (counter) {
        counter.textContent = 'Найдено: ' + filtered.length + ' из ' + cars.length;
    }
}

function validateCatalogForm(form) {
    let isValid = true;

    const priceMin = readNumber(form.elements.priceMin);
    const priceMax = readNumber(form.elements.priceMax);
    const yearMin = readNumber(form.elements.yearMin);
    const yearMax = readNumber(form.elements.yearMax);
    const mileageMax = readNumber(form.elements.mileageMax);

    if (priceMin !== null && priceMax !== null && priceMin > priceMax) {
        showFieldError(form.elements.priceMax, 'Максимум должен быть больше минимума');
        isValid = false;
    } else {
        clearFieldError(form.elements.priceMax);
    }

    if (yearMin !== null && (yearMin < MIN_YEAR || yearMin > MAX_YEAR)) {
        showFieldError(form.elements.yearMin, 'Год от ' + MIN_YEAR + ' до ' + MAX_YEAR);
        isValid = false;
    } else {
        clearFieldError(form.elements.yearMin);
    }

    if (yearMax !== null && (yearMax < MIN_YEAR || yearMax > MAX_YEAR)) {
        showFieldError(form.elements.yearMax, 'Год от ' + MIN_YEAR + ' до ' + MAX_YEAR);
        isValid = false;
    } else if (yearMin !== null && yearMax !== null && yearMin > yearMax) {
        showFieldError(form.elements.yearMax, 'Год «до» не может быть меньше «от»');
        isValid = false;
    } else {
        clearFieldError(form.elements.yearMax);
    }

    if (mileageMax !== null && mileageMax < 0) {
        showFieldError(form.elements.mileageMax, 'Пробег не может быть отрицательным');
        isValid = false;
    } else {
        clearFieldError(form.elements.mileageMax);
    }

    return isValid;
}

function initCatalogPage() {
    const form = document.getElementById('catalog-filter');
    if (!form) {
        return;
    }

    const sortSelect = document.getElementById('catalog-sort');

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        if (validateCatalogForm(form)) {
            renderCatalogGrid();
        }
    });

    form.addEventListener('reset', function () {
        form.querySelectorAll('input').forEach(clearFieldError);
        window.setTimeout(renderCatalogGrid, 0);
    });

    if (sortSelect) {
        sortSelect.addEventListener('change', renderCatalogGrid);
    }

    renderCatalogGrid();
}

// ==========================================================
// Страница автомобиля
// ==========================================================

function fillCarPage(car) {
    const container = document.getElementById('car-details');

    document.title = 'Четкий Дром - ' + car.brand + ' ' + car.model;

    const image = container.querySelector('.car-image img');
    if (image) {
        image.src = car.image;
        image.alt = car.brand + ' ' + car.model;
    }

    const title = document.getElementById('car-title');
    if (title) {
        title.textContent = car.brand + ' ' + car.model;
    }

    const price = document.getElementById('car-price');
    if (price) {
        price.textContent = formatPrice(car.price);
    }

    const usdPrice = document.getElementById('car-price-usd');
    if (usdPrice) {
        usdPrice.textContent = usdRate
            ? '≈ $' + formatNumber(car.price / usdRate) + ' по курсу ЦБ'
            : '';
    }

    const description = document.getElementById('car-description');
    if (description) {
        description.textContent = car.description;
    }

    const specs = document.getElementById('car-specs');
    if (specs) {
        specs.innerHTML =
            '<tr><th scope="row">Год выпуска</th><td>' + car.year + '</td></tr>' +
            '<tr><th scope="row">Пробег</th><td>' + formatNumber(car.mileage) + ' км</td></tr>' +
            '<tr><th scope="row">Мощность</th><td>' + car.power + ' л.с.</td></tr>' +
            '<tr><th scope="row">Привод</th><td>' + car.drive + '</td></tr>' +
            '<tr><th scope="row">Коробка передач</th><td>' + car.transmission + '</td></tr>';
    }

    const compareButton = container.querySelector('[data-compare-id]');
    if (compareButton) {
        compareButton.dataset.compareId = String(car.id);
        compareButton.textContent = isInCompare(car.id) ? 'Убрать из сравнения' : 'Добавить к сравнению';
        compareButton.classList.toggle('is-active', isInCompare(car.id));
    }
}

// pravka: строгий разбор id из строки query-параметров. Возвращает число или null.
function carIdFromSearch(search) { // pravka
    const raw = new URLSearchParams(search).get('id'); // pravka
    if (raw === null) { // pravka
        return null; // pravka
    } // pravka
    const trimmed = raw.trim(); // pravka
    if (trimmed === '') { // pravka
        return null; // pravka
    } // pravka
    if (!/^\d+$/.test(trimmed)) { // pravka
        return null; // pravka
    } // pravka
    const num = Number(trimmed); // pravka
    if (!Number.isSafeInteger(num) || num <= 0) { // pravka
        return null; // pravka
    } // pravka
    return num; // pravka
} // pravka

// Id автомобиля из адресной строки (?id=N).
function getCarIdFromUrl() {
    return carIdFromSearch(window.location.search); // pravka
}

// Заполняет скрытое поле формы заявки текущим автомобилем.
function syncOrderForm(car) {
    const form = document.getElementById('order-form');
    if (form && form.elements.carId) {
        form.elements.carId.value = String(car.id);
    }
}

function initCarPage() {
    const container = document.getElementById('car-details');
    if (!container) {
        return;
    }

    // Каталог ещё не пришёл с сервера (cars пуст) — НЕЛЬЗЯ затирать разметку,
    // иначе форма заявки и кнопки исчезнут до загрузки данных. Просто ждём,
    // повторный вызов придёт из loadCarsFromServer().
    if (cars.length === 0) {
        return;
    }

    const carId = getCarIdFromUrl(); // pravka
    const car = carId ? findCarById(carId) : null; // pravka

    if (!car) {
        // Каталог загрузился, но id нет в адресе или такого id в нём нет.
        document.title = 'Четкий Дром - Автомобиль не найден'; // pravka
        container.innerHTML = '<p class="catalog-empty">Автомобиль не найден. <a href="catalog.html">Вернуться в каталог</a>.</p>'; // pravka
        const specsSection = document.querySelector('.specs'); // pravka
        if (specsSection) { // pravka
            specsSection.hidden = true; // pravka
        } // pravka
        return;
    }

    fillCarPage(car);
    syncOrderForm(car);
}

// Если каталог не загрузился, на странице авто нельзя оставлять вечное
// «Загрузка…» — иначе кажется, что информации о машине нет.
function showCarPageError(message) {
    const container = document.getElementById('car-details');
    if (!container) {
        return;
    }
    const title = document.getElementById('car-title');
    if (title) {
        title.textContent = 'Данные недоступны';
    }
    const description = document.getElementById('car-description');
    if (description) {
        description.innerHTML = message;
    }
}


// ==========================================================
// Страница сравнения
// ==========================================================

const COMPARE_ROWS = [
    { label: 'Цена', get: function (car) { return formatPrice(car.price); } },
    { label: 'Год выпуска', get: function (car) { return car.year; } },
    { label: 'Пробег', get: function (car) { return formatNumber(car.mileage) + ' км'; } },
    { label: 'Мощность', get: function (car) { return car.power + ' л.с.'; } },
    { label: 'Привод', get: function (car) { return car.drive; } },
    { label: 'Коробка передач', get: function (car) { return car.transmission; } }
];

function renderCompareTable() {
    const wrapper = document.getElementById('compare-wrapper');
    if (!wrapper) {
        return;
    }

    // Каталог ещё не загружен — ждём повторного вызова из loadCarsFromServer(),
    // иначе findCarById() не находит ни одной машины и таблица «пустая».
    if (cars.length === 0) {
        return;
    }

    const selectedCars = getCompareIds().map(findCarById).filter(Boolean);

    if (selectedCars.length === 0) {
        wrapper.innerHTML = '<p class="catalog-empty">Список сравнения пуст. Добавьте автомобили из <a href="catalog.html">каталога</a>.</p>';
        return;
    }

    const header = selectedCars.map(function (car) {
        return '<th scope="col">' + car.brand + ' ' + car.model + '</th>';
    }).join('');

    const body = COMPARE_ROWS.map(function (row) {
        const cells = selectedCars.map(function (car) {
            return '<td>' + row.get(car) + '</td>';
        }).join('');
        return '<tr><th scope="row">' + row.label + '</th>' + cells + '</tr>';
    }).join('');

    const actions = selectedCars.map(function (car) {
        return '<td><button type="button" class="btn btn-outline" data-remove-id="' + car.id + '">Убрать</button></td>';
    }).join('');

    wrapper.innerHTML =
        '<div class="table-wrapper"><table class="compare-table">' +
        '<thead><tr><th scope="col">Характеристика</th>' + header + '</tr></thead>' +
        '<tbody>' + body + '<tr><th scope="row">Действие</th>' + actions + '</tr></tbody>' +
        '</table></div>';
}

function initComparePage() {
    const wrapper = document.getElementById('compare-wrapper');
    if (!wrapper) {
        return;
    }

    wrapper.addEventListener('click', function (event) {
        const button = event.target.closest('[data-remove-id]');
        if (!button) {
            return;
        }
        const id = Number(button.dataset.removeId);
        saveCompareIds(getCompareIds().filter(function (item) {
            return item !== id;
        }));
        renderCompareTable();
    });

    renderCompareTable();
}


// ==========================================================
// Форма обратной связи
// ==========================================================

// Маска телефона: +7 (999) 000-00-00
function formatPhoneInput(input) {
    const digits = input.value.replace(/\D/g, '').slice(0, 11);
    let formatted = '';

    if (digits.length > 0) {
        formatted = '+7';
    }
    if (digits.length > 1) {
        formatted += ' (' + digits.slice(1, 4);
    }
    if (digits.length >= 5) {
        formatted += ') ' + digits.slice(4, 7);
    }
    if (digits.length >= 8) {
        formatted += '-' + digits.slice(7, 9);
    }
    if (digits.length >= 10) {
        formatted += '-' + digits.slice(9, 11);
    }

    input.value = formatted;
}

function validateContactForm(form) {
    let isValid = true;
    const phonePattern = /^\+7 \(\d{3}\) \d{3}-\d{2}-\d{2}$/;

    const name = form.elements.name;
    if (name.value.trim().length < 2) {
        showFieldError(name, 'Укажите имя (минимум 2 символа)');
        isValid = false;
    } else {
        clearFieldError(name);
    }

    const phone = form.elements.phone;
    if (!phonePattern.test(phone.value.trim())) {
        showFieldError(phone, 'Формат: +7 (999) 000-00-00');
        isValid = false;
    } else {
        clearFieldError(phone);
    }

    const message = form.elements.message;
    if (message.value.trim().length < 10) {
        showFieldError(message, 'Сообщение должно быть не короче 10 символов');
        isValid = false;
    } else {
        clearFieldError(message);
    }

    return isValid;
}

function initContactForm() {
    const form = document.getElementById('contact-form');
    if (!form) {
        return;
    }

    const statusNode = document.getElementById('contact-status');

    form.elements.phone.addEventListener('input', function () {
        formatPhoneInput(form.elements.phone);
    });

    form.addEventListener('submit', function (event) {
        event.preventDefault();

        if (!validateContactForm(form)) {
            if (statusNode) {
                statusNode.textContent = 'Исправьте ошибки в форме.';
                statusNode.className = 'form-message form-message-error';
            }
            return;
        }

        var nameValue = form.elements.name.value.trim(); // pravka
        var phoneValue = form.elements.phone.value.trim(); // pravka
        var messageValue = form.elements.message.value.trim(); // pravka

        if (statusNode) { // pravka
            statusNode.textContent = 'Отправляем сообщение…'; // pravka
            statusNode.className = 'form-message'; // pravka
        } // pravka

        // pravka: сообщение сохраняется на сервере, а не только «принимается» локально
        sendContactMessage(nameValue, phoneValue, messageValue) // pravka
            .then(function () { // pravka
                if (statusNode) { // pravka
                    statusNode.textContent = 'Спасибо, ' + nameValue + '! Сообщение отправлено, мы перезвоним.'; // pravka
                    statusNode.className = 'form-message form-message-success'; // pravka
                } // pravka
                form.reset(); // pravka
            }) // pravka
            .catch(function (error) { // pravka
                if (statusNode) { // pravka
                    statusNode.textContent = error.message; // pravka
                    statusNode.className = 'form-message form-message-error'; // pravka
                } // pravka
            }); // pravka
    });
}



// ==========================================================
// Внешние данные: курсы валют ЦБ РФ
// ==========================================================

function setCurrencyStatus(text, state) {
    const statusNode = document.getElementById('currency-status');
    if (!statusNode) {
        return;
    }
    statusNode.textContent = text;
    statusNode.className = 'currency-status' + (state ? ' currency-status-' + state : '');
}

function applyCurrencyRate(rate) {
    usdRate = rate;
    renderPopularCars();
    renderCatalogGrid();

    const carContainer = document.getElementById('car-details');
    if (carContainer) {
        const car = findCarById(getCarIdFromUrl());
        if (car) {
            fillCarPage(car);
        }
    }
}

function loadCurrencyRates() {
    const statusNode = document.getElementById('currency-status');
    if (!statusNode) {
        return;
    }

    setCurrencyStatus('Загружаем курсы валют…', 'loading');

    fetch(CBR_URL)
        .then(function (response) {
            if (!response.ok) {
                throw new Error('Сервер вернул статус ' + response.status);
            }
            return response.json();
        })
        .then(function (data) {
            const usd = data && data.Valute && data.Valute.USD;
            if (!usd || !usd.Value) {
                throw new Error('В ответе нет курса USD');
            }
            // Номинал может быть больше единицы, поэтому курс считаем на 1 валютную единицу.
            const rate = usd.Value / (usd.Nominal || 1);
            const date = data.Date ? data.Date.split('T')[0] : '';
            setCurrencyStatus('Курс ЦБ РФ: 1 $ = ' + rate.toFixed(2) + ' ₽' + (date ? ' на ' + date : ''), 'success');
            applyCurrencyRate(rate);
        })
        .catch(function (error) {
            usdRate = null;
            setCurrencyStatus('Курсы валют недоступны. Цены показаны в рублях.', 'error');
            console.warn('Не удалось загрузить курсы ЦБ:', error.message);
        });
}

// ==========================================================
// ПР 3: загрузка каталога с собственного сервера
// ==========================================================

// Показывает одну и ту же ошибку в контейнерах каталога/популярного.
function showCarsError(message) {
    const targets = ['popular-cars', 'catalog-grid'];
    targets.forEach(function (id) {
        const container = document.getElementById(id);
        if (container) {
            container.innerHTML = '<p class="catalog-empty">' + message + '</p>';
        }
    });

    const counter = document.getElementById('catalog-counter');
    if (counter) {
        counter.textContent = '';
    }
}

function loadCarsFromServer() {
    // Каталог нужен всем страницам: популярное, каталог, страница авто,
    // сравнение — данные везде одни и те же.
    const hasCarList = document.getElementById('popular-cars') ||
        document.getElementById('catalog-grid') ||
        document.getElementById('car-details') ||
        document.getElementById('compare-wrapper');
    if (!hasCarList) {
        return;
    }

    fetchCars()
        .then(function (data) {
            cars = Array.isArray(data) ? data : [];
            renderPopularCars();
            renderCatalogGrid();
            initCarPage();
            renderCompareTable();
            syncOrderForm({ id: getCarIdFromUrl() });
            // Кнопки «В сравнение» только что перерисованы — обновляем подписи.
            refreshCompareButtons();
        })
        .catch(function (error) {
            // Сервер недоступен (например, открыли файл напрямую или статику на GitHub Pages,
            // где нет /api): страница не ломается, но и не врёт про «нет информации».
            showCarsError('Не удалось загрузить каталог с сервера. Проверьте, что он запущен по инструкции из README.');
            showCarPageError(
                'Не удалось загрузить данные об автомобиле: сервер с каталогом недоступен. ' +
                'Запустите сервер по инструкции из README или откройте ' +
                '<a href="catalog.html">каталог</a> через него.'
            );
            console.warn('Не удалось загрузить каталог:', error.message);
        });
}

// ==========================================================
// Сворачивание шапки на мобилке при прокрутке вниз
// ==========================================================

function initCollapsibleHeader() {
    const header = document.querySelector('.site-header');
    if (!header) {
        return;
    }

    const MOBILE_QUERY = window.matchMedia('(max-width: 600px)');
    // Разные пороги на сворачивание и разворачивание (гистерезис).
    // Если порог один, шапка на медленной прокрутке дёргается туда-обратно
    // на каждом пикселе возле границы.
    const COLLAPSE_AFTER = 120;
    const EXPAND_BEFORE = 60;

    let isCollapsed = false;

    function updateHeader() {
        // На десктопе шапка всегда в полном виде.
        if (!MOBILE_QUERY.matches) {
            if (isCollapsed) {
                isCollapsed = false;
                header.classList.remove('site-header--collapsed');
            }
            return;
        }

        // Высота шапки в CSS постоянна, меню — оверлей, поэтому scrollY
        // от смены класса не «прыгает» и обратной связи не возникает.
        const offset = window.scrollY;

        if (!isCollapsed && offset > COLLAPSE_AFTER) {
            isCollapsed = true;
            header.classList.add('site-header--collapsed');
        } else if (isCollapsed && offset < EXPAND_BEFORE) {
            isCollapsed = false;
            header.classList.remove('site-header--collapsed');
        }
    }

    // Тяжёлую работу (чтение scrollY + DOM) делаем не чаще одного кадра.
    // rAF сам по себе сглаживает частоту вызовов и привязывает их к
    // отрисовке, поэтому заметных рывков при медленном свайпе нет.
    function onScroll() {
        window.requestAnimationFrame(updateHeader);
    }

    // passive: обработчик не отменяет прокрутку, поэтому браузер не тормозит.
    window.addEventListener('scroll', onScroll, { passive: true });
    // При повороте экрана / изменении ширины пересчитываем состояние.
    if (typeof MOBILE_QUERY.addEventListener === 'function') {
        MOBILE_QUERY.addEventListener('change', updateHeader);
    }
    updateHeader();
}

// ==========================================================
// Инициализация
// ==========================================================

document.addEventListener('DOMContentLoaded', function () {
    initCollapsibleHeader();
    updateCompareCounter();
    initCompareButtons();
    initCatalogPage();
    // initCarPage() и renderCompareTable() вызываются только после загрузки каталога
    // (см. loadCarsFromServer), иначе они затирали разметку/показывали «пусто».
    initComparePage();
    initContactForm();
    loadCarsFromServer();
    loadCurrencyRates();
});
