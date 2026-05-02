"""Verify transformers/torch are not imported at module import time."""

from __future__ import annotations

import subprocess
import sys
import textwrap


def test_importing_package_does_not_load_transformers_or_torch() -> None:
    script = textwrap.dedent(
        """
        import sys
        import news_sentiment_scanner  # noqa: F401
        from news_sentiment_scanner.models import sentiment_engine  # noqa: F401
        from news_sentiment_scanner.models import finbert_model  # noqa: F401
        from news_sentiment_scanner.models import vader_model  # noqa: F401
        from news_sentiment_scanner.models import types  # noqa: F401

        offenders = [name for name in sys.modules if name == "transformers" or name.startswith("transformers.")]
        offenders += [name for name in sys.modules if name == "torch" or name.startswith("torch.")]
        if offenders:
            raise SystemExit("LOADED:" + ",".join(sorted(offenders)))
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
