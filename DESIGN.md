---
name: "Forma"
description: "Дневник подбора с проверкой совпадений по тексту резюме."
colors:
  ink: "#101316"
  surface: "#171b20"
  line: "#30363d"
  text: "#f5f7fa"
  muted: "#a9b3bf"
  mint: "#52e4c4"
  blue: "#a9c8ff"
  amber: "#ffd595"
  alert: "#ffb3af"
  control: "#1c2127"
  selected: "#193431"
  on-mint: "#09221e"
  mint-hover: "#83f3db"
  hover: "#262d34"
  quote: "#c5ced8"
typography:
  headline:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "clamp(26px, 2.25vw, 34px)"
    fontWeight: 730
    lineHeight: 1.2
    letterSpacing: "-0.035em"
  title:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "25px"
    fontWeight: 730
    lineHeight: 1.28
    letterSpacing: "-0.025em"
  section:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "20px"
    fontWeight: 730
    lineHeight: 1.5
    letterSpacing: "-0.02em"
  term:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "17px"
    fontWeight: 730
    lineHeight: 1.5
  body:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "16px"
    fontWeight: 500
    lineHeight: 1.65
  label:
    fontFamily: "\"Manrope Variable\", sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1.55
rounded:
  highlight: "3px"
  control: "8px"
  compact: "12px"
  panel: "16px"
spacing:
  tight: "8px"
  row: "12px"
  form: "16px"
  section: "20px"
  panel: "24px"
components:
  button-primary:
    backgroundColor: "{colors.mint}"
    textColor: "{colors.on-mint}"
    rounded: "{rounded.control}"
    padding: "9px 20px"
  button-primary-hover:
    backgroundColor: "{colors.mint-hover}"
  button-default:
    backgroundColor: "{colors.control}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "9px 14px"
  button-default-hover:
    backgroundColor: "{colors.hover}"
  search:
    backgroundColor: "{colors.ink}"
    rounded: "{rounded.control}"
  navigation:
    textColor: "{colors.muted}"
  navigation-selected:
    textColor: "{colors.mint}"
  profile-selected:
    backgroundColor: "{colors.selected}"
    padding: "17px 24px"
  meter:
    height: "6px"
    rounded: "{rounded.highlight}"
  quote:
    textColor: "{colors.quote}"
    typography: "{typography.body}"
---

# Design System: Forma

## Overview

**Creative North Star: "Дневник подбора"**

Отклики читаются как записи в одном журнале. Инициалы связывают строку списка с открытым профилем. Проценты стоят у правого края, чтобы их было удобно сравнивать.

Под каждым требованием видна цитата или подсказка, что уточнить. При переходе в резюме подсветка помогает найти фрагмент на странице.

**Key Characteristics:**

- Общая рамка и тонкие разделители между записями.
- Цветные круглые инициалы и табличные цифры.
- Шкала из равных сегментов и выделение слов внутри цитаты.

## Colors

На тёмном фоне цвет показывает выбор и тип совпадения.

### Primary

Мятный акцент выделяет главную кнопку, активную вкладку, прямое упоминание и заполненные сегменты шкалы.

### Secondary

Голубой означает «По смыслу», янтарный отмечает «Уточнить» и звезду избранного. Коралловый текст сообщает об ошибке.

### Neutral

На чернильном фоне лежит графитовая панель. Имена светлые, цитаты чуть темнее, подписи и статус «Не найдено» серые.

## Typography

Manrope Variable с запасным sans-serif и табличными цифрами. Насыщенность отделяет заголовки от текста даже в плотном списке.

### Hierarchy

За названием страницы следуют имя, название блока и требование. Для цитат и исходного текста задан одинаковый интерлиньяж. При ширине до 640 px имя уменьшается до 20 px, заголовок блока до 17 px, цитата до 15 px.

## Layout

Контейнер шириной до 1536 px имеет боковые поля от 20 до 64 px. Список занимает 36% ширины, минимум 365 px. Он прокручивается независимо от профиля. При ширине до 1100 px список занимает 340 px, поля страницы составляют 22 px.

До 900 px профиль открывается вместо списка с кнопкой «К откликам». До 640 px поля уменьшаются до 14 px, выбор вакансии и загрузка занимают по строке, вкладки располагаются в два столбца.

## Elevation & Depth

Теней нет. Левый столбец чуть темнее профиля. Выбранная строка меняет фон, а под диалогом появляется полупрозрачное затемнение. Профиль появляется за 180 мс со сдвигом на 3 px. При запросе на уменьшение движения анимация и переходы отключены.

## Shapes

У общей панели и диалогов радиус 16 px, у рабочей области на телефоне 12 px. Строки списка прямоугольные. Инициалы вписаны в круг диаметром 44 px в списке и 60 px в профиле, на телефоне 39 и 44 px соответственно.

## Components

- **Кнопки.** Главная кнопка высотой от 46 px светлеет при наведении. Обычная кнопка и поля высотой от 42 px имеют тонкую границу. У недоступной кнопки непрозрачность 60%.
- **Поиск и навигация.** При фокусе рамка поиска становится мятной. У кнопок контур фокуса толщиной 2 px с отступом 2 px. Выбранный раздел и вкладку подчёркивает линия в цвет текста.
- **Отклик.** В строке слева стоят инициалы, посередине имя и специализация, справа процент. При выборе меняются фон строки и цвет процента.
- **Шкала.** На каждое требование приходится один сегмент. Число заполненных сегментов равно сумме прямых и смысловых совпадений. Рядом видны количество и процент.
- **Цитата.** При наведении текст светлеет и получает подчёркивание. Нажатие на любой участок цитаты открывает исходный текст с выделенным фрагментом.

## Do's and Don'ts

### Do:

- **Do** Сопровождайте цвет статуса значком и подписью.
- **Do** Сохраняйте переносы строк в исходном тексте резюме.

### Don't:

- **Don't** Не окрашивайте процент в зависимости от его величины. Мятный цвет в списке обозначает выбор.
- **Don't** Не заменяйте отсутствующую цитату вымышленным фрагментом. Покажите подсказку «Уточните у кандидата».
