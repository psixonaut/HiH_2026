# HiH_2026

## Запуск

Нужен Python 3.11 или новее. В активном виртуальном окружении установите
зависимости и запустите сервер из корня репозитория.

```sh
pip install -r requirements.txt
uvicorn src.app.main:app --reload
```

Документация API доступна по адресу [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Тесты

```sh
python -m pytest -q
```
