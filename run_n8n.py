import json
import subprocess
from pathlib import Path
from uuid import uuid4

from demo import workflow_demo

IMAGE = "docker.n8n.io/n8nio/n8n:3.4.4"
WORKFLOWS = Path(__file__).resolve().with_name("n8n")


def docker(*args):
    return subprocess.run(["docker", *args], check=True, text=True, encoding="utf-8",
                          capture_output=True, timeout=120).stdout


def main():
    file, = WORKFLOWS.glob("*.json")
    workflow = json.loads(file.read_text(encoding="utf-8"))
    volume = "automation-demo-" + uuid4().hex
    docker("volume", "create", volume)
    args = ("run", "--rm", "-v", f"{volume}:/home/node/.n8n",
            "-v", f"{WORKFLOWS}:/workflows:ro", IMAGE)
    try:
        version = docker(*args, "--version").strip().splitlines()[-1]
        docker(*args, "import:workflow", f"--input=/workflows/{file.name}")

        def execute():
            return docker(*args, "execute", f"--id={workflow['id']}", "--rawOutput")

        result = workflow_demo(execute)
        print(json.dumps({"version": version, "workflow": workflow["id"], "result": result}, indent=2))
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.stderr or exc.stdout) from None
    finally:
        docker("volume", "rm", volume)


if __name__ == "__main__":
    main()
