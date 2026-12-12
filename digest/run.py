"""Entry point: python -m digest.run"""
from .core import run

if __name__ == "__main__":
    result = run()
    print(f"digest {result['date']} -> {result['path']}")
    for name, count in result["counts"].items():
        print(f"  {name}: {count} new")
    for err in result["errors"]:
        print(f"  ERROR {err}")
