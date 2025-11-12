
# Vision Tracker Gimbal — Raspberry Pi/Arduino (YOLOv8)

Автономная система видеонаблюдения, которая **распознаёт объект в кадре** (YOLOv8) и **удерживает его в центре**,
проворачивая камеру по двум осям через Arduino (PI‑регулирование). Проект пригоден как портфолио и
как прототип «умной фотоловушки».

## Ключевые возможности
- Детекция объекта в реальном времени (YOLOv8).
- Обмен координатами по UART (USB‑Serial) между Python и Arduino.
- Двухосевой подвес на 2×SG90, управление PI‑регулятором.
- Готовые скрипты для инференса и шаблон обучения на своём датасете.
- Папка `docs/` с описанием и расчётами (сокращённая версия ВКР).

## Архитектура (high‑level)
```
Webcam ──> Raspberry Pi/PC (Python, YOLOv8, OpenCV)
                │
                └──UART────> Arduino Nano (PI control) ──> 2×Servo (pan/tilt) ──> Камера держит цель в центре
```

## Быстрый старт
1) Установите Python 3.10+.
2) Создайте окружение и зависимости:
```bash
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
3) Подключите Arduino по USB (прошивка ниже) и веб‑камеру.
4) Запустите детектор и управление гимбалом:
```bash
python src/tracker_stream.py --model yolov8n.pt --device 0 --serial /dev/ttyUSB0
# Пример для Windows: --serial COM3
```

> По умолчанию скрипт нормирует координаты центра детекции в диапазон **[0..1]** и шлёт строки вида `TX:0.51;0.47\n`.
> На Arduino значения сравниваются с центром 0.5 и подаются в PI‑регулятор по каждой оси.

## Обучение на своём датасете (пример)
- Разметьте изображения (например, в CVAT) и подготовьте структуру YOLOv8: `images/` и `labels/` для `train/val`.
- Отредактируйте `training/config.yaml` под свой датасет (кол-во классов, пути).
- Запустите обучение:
```bash
python -m ultralytics cfg=training/config.yaml task=detect mode=train model=yolov8n.pt imgsz=640 epochs=50
# или: from ultralytics import YOLO; YOLO('yolov8n.pt').train(data='training/config.yaml', imgsz=640, epochs=50)
```
- Поместите полученную `best.pt` в `weights/` и укажите её в `--model` для `tracker_stream.py`.

## Параметры управления
- Нормированный центр кадра: **(0.5; 0.5)**.
- Сообщение от Python: `TX:<x_norm>;<y_norm>\n`.
- Arduino рассчитывает ошибку `e = 0.5 - value`, интегрирует её и изменяет углы сервоприводов.
- Коэффициенты PI можно калибровать через `Kp_*`, `Ki_*` в `arduino/firmware/firmware.ino`.

## Железо (минимум)
- 2× TowerPro SG90 (панорама/наклон)
- Arduino Nano (ATmega328P)
- Веб‑камера (например, 1920×1080)
- Raspberry Pi 5 / или обычный ноутбук (на этапе демонстрации)
- Блок питания/аккумулятор (см. расчёты в `docs/`)

## Структура репозитория
```
.
├── arduino/
│   └── firmware/firmware.ino
├── src/
│   └── tracker_stream.py
├── docs/
│   └── Система видеонаблюдения (сокр.).pdf
├── training/
│   └── config.yaml
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

## Лицензия
MIT — используйте проект свободно в портфолио и для прототипирования.
