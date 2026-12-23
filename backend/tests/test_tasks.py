import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app import main
from app.core.ai import decompose_task
from app.core.storage import TaskStore


class TestTaskManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = TaskStore(Path(self.tmp.name) / "tasks.db")
        self.patch = mock.patch("app.main.store", self.store)
        self.patch.start()
        self.client = TestClient(main.app)

    def tearDown(self):
        self.patch.stop()
        self.store.close()
        self.tmp.cleanup()

    def test_ai_decomposition_and_priority(self):
        ai = decompose_task(
            "Срочно исправить баг в API авторизации",
            "Падает login, критично для prod",
        )
        self.assertEqual(ai["suggested_priority"], "critical")
        self.assertGreater(len(ai["subtasks"]), 2)

        bullets = decompose_task("Сделать страницу", "- сделать макет\n- сверстать\n- проверить")
        self.assertEqual(len(bullets["subtasks"]), 3)

    def test_task_lifecycle(self):
        created = self.client.post(
            "/api/tasks",
            json={
                "title": "Добавить endpoint задач",
                "description": "Нужен FastAPI endpoint для списка задач",
                "auto_analyze": True,
            },
        ).json()
        self.assertEqual(created["priority"], "high")
        self.assertGreaterEqual(len(created["subtasks"]), 3)
        task_id = created["id"]

        tasks = self.client.get("/api/tasks").json()
        self.assertEqual(len(tasks), 1)

        sub_id = tasks[0]["subtasks"][0]["id"]
        self.assertEqual(self.client.patch(f"/api/subtasks/{sub_id}", json={"done": True}).status_code, 200)

        updated = self.client.patch(f"/api/tasks/{task_id}", json={"status": "done"}).json()
        self.assertEqual(updated["status"], "done")

        stats = self.client.get("/api/stats").json()
        self.assertEqual(stats["by_status"]["done"], 1)

        self.assertEqual(self.client.delete(f"/api/tasks/{task_id}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/tasks/{task_id}").status_code, 405)


if __name__ == "__main__":
    unittest.main()
