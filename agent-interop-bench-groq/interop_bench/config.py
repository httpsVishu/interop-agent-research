"""Central settings. Every knob lives here or in .env so nothing is hidden in code."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()  # reads agent-interop-bench/.env into the environment

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
RESULTS_DIR = ROOT / "results"
TRANSCRIPTS_DIR = RESULTS_DIR / "transcripts"
WORKTREES_DIR = ROOT / ".worktrees"   # temporary checkouts, one per run

DOCKER_IMAGE = os.getenv("BENCH_IMAGE", "interop-bench")
# "none" blocks the internet inside the container. Use "bridge" only while
# debugging a build that needs to download dependencies.
DOCKER_NETWORK = os.getenv("BENCH_NETWORK", "none")

DEFAULT_MODEL = os.getenv("BENCH_MODEL", "gemini-3.8-flash")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MAX_STEPS = int(os.getenv("BENCH_MAX_STEPS", "20"))
SECONDS_BETWEEN_CALLS = float(os.getenv("BENCH_CALL_GAP", "13"))
TEMPERATURE = 0.3
TPM_BUDGET = int(os.getenv("BENCH_TPM_BUDGET", "6500"))
MAX_CONTEXT_CHARS = int(os.getenv("BENCH_MAX_CONTEXT_CHARS", "13000"))
KEEP_OUTPUTS = int(os.getenv("BENCH_KEEP_OUTPUTS", "3"))

CMD_TIMEOUT = 480
TEST_TIMEOUT = 1200    # seconds for build plus tests during scoring

# Files matching these are build output, not the agent's real change.
ARTIFACT_PATTERNS = ("/target/", "/build/", "__pycache__", ".pyc", ".class",
                     ".egg-info", ".pytest_cache", ".so", ".jar", ".whl")

GRADLE_VOLUME = os.getenv("BENCH_GRADLE_VOLUME", "pjrmi-gradle-cache")