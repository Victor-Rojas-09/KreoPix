"""
Shared test configuration.

Ensures the project root is importable so tests can use the same
package layout as the application (core, services, ui, controllers).
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
