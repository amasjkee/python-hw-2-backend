"""Interactive host-side CLI client for demonstrating the backend service."""
import json
from pathlib import Path
from typing import Any
import requests

BASE_URL = "http://localhost:8000"
DOWNLOAD_DIR = Path("downloaded_results")

class BackendClient:
    """Simple HTTP client interacting with the containerized FastAPI server."""
    def __init__(self, base_url: str = BASE_URL) -> None:
        """Initialize client state with target server URL."""
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self.tracked_run_ids: list[int] = []

    def _headers(self) -> dict[str, str]:
        """Return authorization headers if authenticated."""
        if not self.token:
            return {}
        return {"Authorization": f"Bearer {self.token}"}

    def login(self, username: str, password: str) -> bool:
        """Authenticate against the backend and store the received token."""
        resp = requests.post(
            f"{self.base_url}/auth/login",
            json={"username": username, "password": password},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            self.token = data["access_token"]
            print(f"Успешный вход! Токен действует до: {data['expires_at']}")
            return True
        print(f"Ошибка входа ({resp.status_code}): {resp.text}")
        return False

    def list_tasks(self) -> list[dict[str, Any]]:
        """Fetch and display available task types and their schemas."""
        resp = requests.get(
            f"{self.base_url}/tasks", headers=self._headers(), timeout=10
        )
        if resp.status_code != 200:
            print(f"Ошибка ({resp.status_code}): {resp.text}")
            return []
        tasks = resp.json()
        for task in tasks:
            print(f"\n--- {task['name']} ---")
            print(f"Описание: {task['description']}")
            print(
                "Параметры:",
                json.dumps(
                    task["input_schema"].get("properties", {}),
                    ensure_ascii=False,
                ),
            )
        return tasks

    def launch_task(self, task_type: str, params: dict[str, Any]) -> None:
        """Launch a task asynchronously and store its run ID."""
        resp = requests.post(
            f"{self.base_url}/runs",
            headers=self._headers(),
            json={"task_type": task_type, "params": params},
            timeout=10,
        )
        if resp.status_code == 202:
            data = resp.json()
            run_id = data["id"]
            self.tracked_run_ids.append(run_id)
            print(
                f"Задача '{task_type}' запущена! "
                f"run_id={run_id}, статус={data['status']}"
            )
        else:
            print(f"Ошибка запуска ({resp.status_code}): {resp.text}")

    def check_statuses(self) -> None:
        """Print current statuses for all tracked task runs."""
        if not self.tracked_run_ids:
            print("Нет запомненных запусков. Сначала запустите задачу.")
            return
        print("\nСтатусы запомненных задач:")
        for run_id in self.tracked_run_ids:
            resp = requests.get(
                f"{self.base_url}/runs/{run_id}",
                headers=self._headers(),
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                print(
                    f"  run_id={run_id} | {data['task_type']} | "
                    f"статус: {data['status']}"
                )
            else:
                print(f"  run_id={run_id} | ошибка: {resp.status_code}")

    def view_results(self) -> None:
        """Display results and download files for completed tracked runs."""
        if not self.tracked_run_ids:
            print("Нет запомненных запусков.")
            return
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        for run_id in self.tracked_run_ids:
            resp = requests.get(
                f"{self.base_url}/runs/{run_id}",
                headers=self._headers(),
                timeout=10,
            )
            if resp.status_code != 200:
                print(f"run_id={run_id}: ошибка получения ({resp.status_code})")
                continue
            data = resp.json()
            print(f"\n=== run_id={run_id} ({data['task_type']}) ===")
            print(f"Статус: {data['status']}")
            if data["status"] == "failed":
                print(f"Ошибка: {data['error_message']}")
                continue
            if data["status"] != "completed":
                print("Задача ещё выполняется.")
                continue

            print(
                "Результат (БД):",
                json.dumps(data["result"], ensure_ascii=False, indent=2),
            )
            if data.get("download_url"):
                file_resp = requests.get(
                    f"{self.base_url}{data['download_url']}",
                    headers=self._headers(),
                    timeout=10,
                )
                if file_resp.status_code == 200:
                    filename = Path(data["result_file_path"]).name
                    local_path = DOWNLOAD_DIR / filename
                    local_path.write_bytes(file_resp.content)
                    print(
                        f"Файл результата сохранён локально: "
                        f"{local_path.resolve()}"
                    )


def run_interactive_cli() -> None:
    """Run the interactive terminal menu for the backend demo."""
    client = BackendClient()
    print("Интерактивный клиент бэкенда задач")
    print("Тестовые пользователи: alice / alice123, bob / bob123")

    while True:
        print(
            "\nМеню:\n"
            "1. Войти (аутентификация)\n"
            "2. Посмотреть доступные типы задач\n"
            "3. Запустить задачу dummy_compute (тестовая)\n"
            "4. Запустить задачу monte_carlo_pi (долгая, 5+ сек)\n"
            "5. Проверить статусы запущенных задач\n"
            "6. Посмотреть и скачать результаты завершённых задач\n"
            "0. Выход"
        )
        choice = input("Выберите пункт: ").strip()

        if choice == "0":
            break
        if choice == "1":
            username = input("Логин [alice]: ").strip() or "alice"
            password = input("Пароль [alice123]: ").strip() or "alice123"
            client.login(username, password)
        elif choice == "2":
            client.list_tasks()
        elif choice == "3":
            raw = input("Сколько секунд считать? [6]: ").strip() or "6"
            client.launch_task("dummy_compute", {"duration_seconds": float(raw)})
        elif choice == "4":
            raw = input("Количество точек [25000000]: ").strip() or "25000000"
            client.launch_task("monte_carlo_pi", {"samples": int(raw), "seed": 42})
        elif choice == "5":
            client.check_statuses()
        elif choice == "6":
            client.view_results()
        else:
            print("Неизвестный пункт меню.")


if __name__ == "__main__":
    run_interactive_cli()
