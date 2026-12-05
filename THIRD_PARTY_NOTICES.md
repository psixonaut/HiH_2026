# Сторонние компоненты и модели

«Архитектор процессов» — самостоятельный учебный проект. Материалы и синтетические примеры организатора находятся в [`case_files/`](case_files/). Интерфейс не использует банковские логотипы или фирменные материалы. Названия инструментов в рекомендациях служат примерами из каталога проекта.

## Поставляется в репозитории

- **Golos Text** © 2019 The Golos Text Project Authors, SIL Open Font License 1.1. Латинский и кириллический WOFF2 используются локально. [Исходный шрифт](https://github.com/google/fonts/tree/main/ofl/golostext) · [Текст лицензии и атрибуция](src/app/static/fonts/golos-text-OFL.txt)
- Цветовая и типографическая отправная точка интерфейса — публичный [описательный референс Glyphy](https://getdesign.md/design-md/glyphy). Графика, разметка и тексты интерфейса разработаны для этого проекта.

## Устанавливается отдельно

Точные версии прямых Python-зависимостей указаны в [`requirements.txt`](requirements.txt). Установленные пакеты и их зависимости поставляются со своими условиями.

- **MIT.** [FastAPI](https://pypi.org/project/fastapi/0.121.3/), [jsonschema](https://pypi.org/project/jsonschema/4.25.1/), [Pydantic](https://pypi.org/project/pydantic/2.12.4/), [PyYAML](https://pypi.org/project/PyYAML/6.0.3/) и [pytest](https://pypi.org/project/pytest/8.4.2/) для тестов.
- **BSD-3-Clause.** [HTTPX](https://pypi.org/project/httpx/0.28.1/) и [Uvicorn](https://pypi.org/project/uvicorn/0.38.0/).
- **Playwright для Python**, Apache 2.0. Отдельная зависимость для сценария снимков. [Лицензия](https://github.com/microsoft/playwright-python/blob/main/LICENSE)
- **LM Studio** используется для необязательного локального запуска моделей и устанавливается отдельно. [Условия использования LM Studio](https://lmstudio.ai/app-terms)

## Веса моделей

Веса загружаются отдельно. Список соответствует предложенным ролям и кандидатам из [`config/models.yaml`](config/models.yaml). Для сторонней сборки GGUF проверяйте лицензию и уведомления именно её издателя.

- **Qwen3.5-4B** (Alibaba), Apache 2.0. [Лицензия](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE)
- **LFM3-1.7B** (Liquid AI), LFM Open License v1.0. [Лицензия GGUF](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/blob/main/LICENSE)
- **Gemma 4** (Google), Apache 2.0. [12B IT](https://huggingface.co/google/gemma-4-12B-it) · [E4B IT](https://huggingface.co/google/gemma-4-E4B-it)
- **Ministral 3 8B Instruct** (Mistral AI), Apache 2.0. [Карточка модели и лицензия](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512)
- **GigaChat 3.1 Lightning** (Sber), MIT. [Карточка GGUF и лицензия](https://huggingface.co/ai-sage/GigaChat3.1-10B-A1.8B-GGUF)
- **Phi-4 Mini Instruct** (Microsoft), MIT. [Карточка модели и лицензия](https://huggingface.co/microsoft/Phi-4-mini-instruct)

**d1-2B** упомянута в конфигурации как идея для будущего эксперимента. Конкретный артефакт модели для проекта не выбран.
