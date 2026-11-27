import sys
from pathlib import Path

import yaml


def main():
    root = Path(__file__).resolve().parent.parent
    stack = yaml.safe_load((root / "docker-stack.yml").read_text(encoding="utf-8"))
    cloud = yaml.safe_load((root / "deploy/cloud-services.yml").read_text(encoding="utf-8"))

    for service in stack["services"].values():
        service.pop("ports", None)

    stack["services"].update(cloud["services"])
    stack["volumes"].update(cloud["volumes"])
    stack["networks"]["energy-network"]["attachable"] = True
    yaml.safe_dump(stack, sys.stdout, sort_keys=False)


if __name__ == "__main__":
    main()
