"""The one scoring rule. A run counts as resolved only if the hidden tests pass."""
from . import config


def score(sb):
    """Reset test files, apply the real tests, build, run. Returns (passed, output tail)."""
    sb.reset_test_files()
    if not sb.apply_patch(sb.task.test_patch):
        return False, "test_patch did not apply"
    if sb.task.setup_cmd:
        code, out = sb.exec(sb.task.setup_cmd, timeout=config.TEST_TIMEOUT)
        if code != 0:
            return False, "setup failed\n" + out[-2000:]
    code, out = sb.exec(sb.task.test_cmd, timeout=config.TEST_TIMEOUT)
    return code == 0, out[-2000:]