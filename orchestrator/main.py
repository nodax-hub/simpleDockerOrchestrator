import asyncio
import subprocess
import sys
from typing import List


class DockerContainer:
    def __init__(self, name: str, image: str, args: List[str]):
        self.name = name
        self.image = image
        self.args = args

    def start(self) -> None:
        cmd = [
            "docker", "run", "-d",
            "--name", self.name,
            self.image,
            *self.args
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(
                f"Ошибка запуска контейнера {self.name}: {result.stderr.strip()}"
            )

    async def wait(self) -> None:
        proc = await asyncio.create_subprocess_exec(
            "docker", "wait", self.name,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        await proc.wait()

    def logs(self):
        result = subprocess.run(
            ["docker", "logs", self.name],
            capture_output=True,
            text=False
        )

        stdout = result.stdout.decode("utf-8", errors="replace").strip()
        stderr = result.stderr.decode("utf-8", errors="replace").strip()

        return stdout, stderr

    def remove(self) -> None:
        subprocess.run(
            ["docker", "rm", "-f", self.name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )


class DockerRunner:
    def __init__(self, image: str):
        self.image = image
        self.containers: List[DockerContainer] = []

    def add_container(self, name: str, args: List[str]) -> None:
        self.containers.append(
            DockerContainer(name=name, image=self.image, args=args)
        )

    async def _run_container(self, container: DockerContainer) -> None:
        print(f"▶ Запуск {container.name} с параметрами {container.args}")
        container.start()

        try:
            await container.wait()

            std_out, std_err = container.logs()
            print(f"\n===== Логи {container.name} =====")
            print('Вывод:', std_out)
            if std_err:
                print('Ошибки:', std_err)
            print("=================================\n")

        finally:
            container.remove()

    async def run_all(self) -> None:
        tasks = [
            self._run_container(container)
            for container in self.containers
        ]
        await asyncio.gather(*tasks)

    def cleanup(self) -> None:
        for container in self.containers:
            container.remove()


def check_image_exists(image_tag: str) -> None:
    result = subprocess.run(
        ["docker", "image", "inspect", image_tag],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    if result.returncode != 0:
        print(f'Error: image {image_tag} not found', file=sys.stderr)
        exit(result.returncode)


# ===== точка входа =====

def main() -> None:
    image_tag = "print-args"
    check_image_exists(image_tag)

    runner = DockerRunner(image=image_tag)

    runner.add_container("test_container_1", ["first", "param1", "param2"])
    runner.add_container("test_container_2", ["second", "123", "abc"])
    runner.add_container("test_container_3", ["third", "--mode=test"])

    try:
        asyncio.run(runner.run_all())
    except KeyboardInterrupt:
        print("\nПрервано пользователем (Ctrl+C)")
    finally:
        runner.cleanup()
        sys.exit(0)


if __name__ == "__main__":
    main()
