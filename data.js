// Общие помощники каталога: константы, форматирование цены, поиск по id.
//
// ПР 3: сам список автомобилей больше не хранится в этом файле — его отдаёт
// собственный сервер (GET /api/cars). Массив `cars` объявлен в script.js и
// заполняется в loadCarsFromServer(), функции ниже работают уже с ним.

const MIN_YEAR = 1980;
const MAX_YEAR = 2026;

// Форматирование цены в рублях: 2500000 -> "2 500 000 ₽".
function formatPrice(value) {
    return Math.round(value).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' ₽';
}

function findCarById(id) {
    return cars.find(function (car) {
        return car.id === Number(id);
    });
}
